"""The pacer keeps long runs inside free-tier limits (Step 3, E-98). A pretend clock is
used, so these tests take no real time."""
from emole import config
from emole.evaluation.pacing import Pacer, limits_for


class Clock:
    def __init__(self):
        self.now = 1_000_000.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def test_limits_come_from_config():
    assert limits_for("groq:openai/gpt-oss-120b").tpm == 8000
    assert limits_for("gemini:gemini-3.5-flash-lite").rpd == 500
    assert limits_for("ollama:qwen2.5:7b-instruct").tpm is None


def test_waits_when_the_minute_is_full():
    clock = Clock()
    p = Pacer("groq:openai/gpt-oss-120b", clock=clock, sleep=clock.sleep)
    p.record(2, 5600)                       # one question used 5,600 of 8,000 tokens
    waited = p.wait_for_minute()            # another 5,600 would pass 90% of 8,000
    assert 59 <= waited <= 62
    assert p.wait_for_minute() == 0         # the old question has left the window


def test_no_wait_without_limits():
    clock = Clock()
    p = Pacer("ollama:qwen2.5:7b-instruct", clock=clock, sleep=clock.sleep)
    for _ in range(50):
        p.record(2, 6000)
    assert p.wait_for_minute() == 0 and p.daily_room() == (True, None)


def test_stops_before_the_daily_limit_and_says_when():
    clock = Clock()
    p = Pacer("groq:openai/gpt-oss-120b", clock=clock, sleep=clock.sleep)
    start = clock.now
    for _ in range(34):                     # 34 x 5,600 = 190,400 tokens in a day
        p.record(2, 5600)
        clock.now += 70
    ok, resume_at = p.daily_room()          # one more would pass 97% of 200,000
    assert not ok and start + 86400 <= resume_at <= start + 86400 + 400
    clock.now = resume_at
    assert p.daily_room()[0]


def test_the_ledger_is_shared_between_runs(tmp_path):
    clock = Clock()
    ledger = tmp_path / "usage.jsonl"
    Pacer("groq:x", ledger, clock=clock).record(3, 6000)
    again = Pacer("groq:x", ledger, clock=clock)
    assert again.used(60) == (3, 6000) and again.guess() == (3, 6000)


def test_first_guess_before_any_question():
    assert Pacer("gemini:y").guess() == (3, config.EVAL_FIRST_GUESS_TOKENS)
