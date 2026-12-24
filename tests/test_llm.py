"""The provider chain: fall back on busy providers, rest them, and never print a key.
Close-out additions: gpt-oss handling (only the final answer, empty replies, the token
parameter, reasoning effort) and failed calls in the [speed] line."""
import httpx
import openai
import pytest

from emole import config
from emole.pipeline import llm


class Fake:
    def __init__(self, replies):
        self.replies, self.calls = list(replies), 0

    def __call__(self, link, messages, temperature, max_tokens, stop):
        self.calls += 1
        r = self.replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return r, {"prompt_tokens": 100, "reply_tokens": 5}


@pytest.fixture
def two_fakes(monkeypatch):
    first, second = Fake([]), Fake([])
    for name, fake in (("first", first), ("second", second)):
        monkeypatch.setitem(config.PROVIDERS, name, {"kind": name})
        monkeypatch.setitem(llm.SENDERS, name, fake)
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["first:a", "second:b"])
    llm.reset_cooldowns()
    yield first, second
    llm.reset_cooldowns()


def test_busy_first_provider_falls_back_and_rests(two_fakes):
    first, second = two_fakes
    first.replies = [llm.ProviderError("too many requests (429)")]
    second.replies = ["SELECT 1", "SELECT 2"]
    mark = llm.mark()
    assert llm.chat([{"role": "user", "content": "hi"}]) == "SELECT 1"
    call = llm.calls_since(mark)[-1]
    assert call["provider"] == "second" and call["skipped"] == ["first:a"]
    assert llm.chat([{"role": "user", "content": "hi"}]) == "SELECT 2"   # first is resting now
    assert first.calls == 1 and "resting" in llm.describe_chain()


def test_a_resting_provider_is_still_tried_last(two_fakes):
    first, second = two_fakes
    first.replies = [llm.ProviderError("Ollama is not running"), "SELECT 9"]
    second.replies = [llm.ProviderError("429"), llm.ProviderError("429")]
    with pytest.raises(llm.AllProvidersBusy):
        llm.chat([{"role": "user", "content": "hi"}])
    # both are resting now; the next question still tries them, and the first one is back
    assert llm.chat([{"role": "user", "content": "hi"}]) == "SELECT 9"


def test_all_providers_busy(two_fakes):
    first, second = two_fakes
    first.replies = [llm.ProviderError("429")]
    second.replies = [llm.ProviderError("timeout")]
    with pytest.raises(llm.AllProvidersBusy) as err:
        llm.chat([{"role": "user", "content": "hi"}])
    assert len(err.value.attempts) == 2


def test_mode_default_chains(monkeypatch):
    monkeypatch.setattr(config, "PROVIDER_CHAIN", [])
    monkeypatch.setattr(config, "EMOLE_MODE", "local")
    assert [lk.provider for lk in llm.chain()] == ["ollama"]
    monkeypatch.setattr(config, "EMOLE_MODE", "public")
    assert [lk.provider for lk in llm.chain()] == ["gemini", "groq", "gemini"]       # E-107
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["nonsense"])
    with pytest.raises(ValueError):
        llm.chain()


def test_missing_key_is_named_never_printed(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["groq:some-model"])
    llm.reset_cooldowns()
    assert "KEY MISSING" in llm.describe_chain()
    with pytest.raises(llm.AllProvidersBusy, match="GROQ_API_KEY is not set"):
        llm.chat([{"role": "user", "content": "hi"}])
    pretend = "pretend-value-" + "123456"
    monkeypatch.setenv("GROQ_API_KEY", pretend)
    llm.reset_cooldowns()
    assert pretend not in llm.describe_chain() and "(key set)" in llm.describe_chain()


class FakeOpenAI:
    """Stands in for openai.OpenAI; records the request and raises or answers."""
    last = {}

    def __init__(self, **kwargs):
        self.chat = self
        self.completions = self
        FakeOpenAI.client = kwargs

    def create(self, **kwargs):
        FakeOpenAI.last = kwargs
        if FakeOpenAI.error:
            raise FakeOpenAI.error
        msg = type("M", (), {"content": FakeOpenAI.content,
                             "reasoning": "The user wants a number. I will think it over..."})
        details = type("D", (), {"reasoning_tokens": FakeOpenAI.thinking})
        usage = type("U", (), {"prompt_tokens": 50, "completion_tokens": 3 + FakeOpenAI.thinking,
                               "completion_tokens_details": details})
        choice = type("C", (), {"message": msg, "finish_reason": FakeOpenAI.finish})
        return type("R", (), {"choices": [choice], "usage": usage})


def _status_error(cls, code):
    resp = httpx.Response(code, request=httpx.Request("POST", "https://example.invalid"))
    return cls("refused", response=resp, body=None)


@pytest.fixture
def fake_openai(monkeypatch):
    monkeypatch.setattr(openai, "OpenAI", FakeOpenAI)
    monkeypatch.setenv("GEMINI_API_KEY", "pretend-value-for-tests")
    monkeypatch.setattr(llm, "_clients", {})
    monkeypatch.setenv("GROQ_API_KEY", "pretend-value-for-tests")
    monkeypatch.setattr(config, "REASONING_EFFORT", {})
    llm.reset_cooldowns()
    FakeOpenAI.error, FakeOpenAI.content, FakeOpenAI.finish, FakeOpenAI.thinking = None, "SELECT 1", "stop", 0
    yield FakeOpenAI
    llm.reset_cooldowns()


def test_gemini_request_shape(fake_openai, monkeypatch):
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["gemini:gemini-3.5-flash-lite"])
    assert llm.chat([{"role": "user", "content": "q"}], temperature=0.0, max_tokens=400) == "SELECT 1"
    sent = fake_openai.last
    assert "temperature" not in sent                       # Gemini 3 guidance: leave it at default
    assert sent["max_tokens"] == config.HOSTED_MIN_TOKENS  # room for thinking before the SQL
    assert fake_openai.client["max_retries"] == 0          # the chain decides, not the client


@pytest.mark.parametrize("cls,code,kind", [(openai.RateLimitError, 429, "busy"),
                                           (openai.AuthenticationError, 401, "broken"),
                                           (openai.NotFoundError, 404, "broken"),
                                           (openai.InternalServerError, 503, "busy")])
def test_http_errors_become_busy_or_broken(fake_openai, cls, code, kind):
    fake_openai.error = _status_error(cls, code)
    link = llm.Link("gemini", "gemini-3.5-flash-lite")
    with pytest.raises(llm.ProviderError) as err:
        llm._send_openai(link, [{"role": "user", "content": "q"}], 0.0, 10, None)
    assert err.value.kind == kind


# ---------------------------------------------------------------------------
# Step 2 close-out: gpt-oss-120b on Groq, and failed calls
# ---------------------------------------------------------------------------
def test_groq_request_shape(fake_openai, monkeypatch):
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["groq:openai/gpt-oss-120b"])
    assert llm.chat([{"role": "user", "content": "q"}], temperature=0.0, max_tokens=400) == "SELECT 1"
    sent = fake_openai.last
    assert sent["max_completion_tokens"] == config.HOSTED_MIN_TOKENS and "max_tokens" not in sent
    assert sent["temperature"] == 0.0
    assert "reasoning_effort" not in sent                   # nothing sent unless it is set


def test_reasoning_effort_is_sent_only_for_the_named_model(fake_openai, monkeypatch):
    monkeypatch.setattr(config, "REASONING_EFFORT", {"groq:openai/gpt-oss-120b": "low"})
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["groq:openai/gpt-oss-120b"])
    llm.chat([{"role": "user", "content": "q"}], max_tokens=10)
    assert fake_openai.last["reasoning_effort"] == "low"
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["gemini:gemini-3.5-flash-lite"])
    llm.chat([{"role": "user", "content": "q"}], max_tokens=10)
    assert "reasoning_effort" not in fake_openai.last


def test_reading_the_effort_setting():
    assert config._read_efforts("groq:openai/gpt-oss-120b=LOW, gemini:gemini-3.5-flash-lite = minimal,") == {
        "groq:openai/gpt-oss-120b": "low", "gemini:gemini-3.5-flash-lite": "minimal"}
    assert config._read_efforts("") == {}


def test_only_the_final_answer_is_used(fake_openai, monkeypatch):
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["groq:openai/gpt-oss-120b"])
    fake_openai.thinking = 120
    mark = llm.mark()
    assert llm.chat([{"role": "user", "content": "q"}], max_tokens=10) == "SELECT 1"   # never .reasoning
    call = llm.calls_since(mark)[-1]
    assert call["reply_tokens"] == 123 and call["thinking_tokens"] == 120
    assert "thinking 120" in llm.summary([call], 1.0)
    fake_openai.content = "<think>Maybe SUM, maybe not.</think>\nSELECT 2"    # the "raw" style
    assert llm.chat([{"role": "user", "content": "q"}], max_tokens=10) == "SELECT 2"


def test_thinking_that_uses_the_whole_cap_moves_on_without_resting(fake_openai, two_fakes, monkeypatch):
    first, second = two_fakes
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["groq:openai/gpt-oss-120b", "second:b"])
    fake_openai.content, fake_openai.finish, fake_openai.thinking = None, "length", 2045
    second.replies = ["SELECT 7"]
    mark = llm.mark()
    assert llm.chat([{"role": "user", "content": "q"}], max_tokens=400) == "SELECT 7"
    failed, ok = llm.calls_since(mark)
    assert "whole output cap (2,048 tokens) thinking" in failed["failed"]
    assert ok["provider"] == "second" and "resting" not in llm.describe_chain()   # no rest: kind 'skip'


def test_empty_reply_is_a_skip_not_a_rest(fake_openai):
    fake_openai.content = "   "
    with pytest.raises(llm.ProviderError) as err:
        llm._send_openai(llm.Link("groq", "openai/gpt-oss-120b"), [{"role": "user", "content": "q"}],
                         0.0, 10, None)
    assert err.value.kind == "skip" and str(err.value) == "empty reply"


def test_a_failed_call_shows_in_the_speed_line(two_fakes):
    first, second = two_fakes
    first.replies = [llm.ProviderError("no answer within 30s or no connection")]
    second.replies = ["What was Kenya's GDP growth in 2020?"]
    mark = llm.mark()
    llm.chat([{"role": "user", "content": "hi"}], role="follow-up")
    calls = llm.calls_since(mark)
    line = llm.summary(calls, 31.5)
    assert "follow-up first:a FAILED after" in line and "(no answer within 30s or no connection)" in line
    assert "follow-up second:b" in line
    assert llm.last_provider(calls) == "second:b"          # a failed call never counts as the answer
