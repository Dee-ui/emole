"""pacing.py: keep long runs inside each free tier's limits (Step 3, decision E-98).

A full evaluation asks 77 questions, and most of them need a model call or two of about
5,000 tokens. Free tiers allow only so much per minute and per day:

  Groq gpt-oss-120b   30 requests and 8,000 tokens a minute; 1,000 requests and 200,000
                      tokens a day (owner's console, 29 Nov 2026; checker, 4 Dec 2026)
  Gemini Flash-Lite   15 requests and 250,000 tokens a minute; 500 requests a day
                      (owner's AI Studio, 29 Nov 2026)

So before each question the pacer:
  1. guesses what the question will use (the median of the last questions on that model,
     or a first guess from config.EVAL_FIRST_GUESS_TOKENS);
  2. if the last 24 hours plus the guess would pass 97% of a daily limit, it stops the run
     and says when to carry on (progress is saved, nothing is lost);
  3. otherwise it waits, if needed, until the last 60 seconds plus the guess fit inside 90%
     of the per-minute limits.

Usage is kept in a small ledger file per model (logs/eval/usage_<model>.jsonl), shared by
every run of that model, so two runs on the same day add up correctly. The day is counted
as the last 24 hours, which is safe for both providers (Gemini resets at midnight Pacific
time, so it may allow a little more than the pacer assumes, never less).
"""
import json
import statistics
import time
from dataclasses import dataclass

from emole import config

MINUTE, DAY = 60.0, 86400.0
MINUTE_SHARE, DAY_SHARE = 0.90, 0.97


@dataclass
class Limits:
    rpm: int = None
    rpd: int = None
    tpm: int = None
    tpd: int = None


def limits_for(name: str) -> Limits:
    """name: 'provider:model'. Unknown models of a known provider get the provider's entry."""
    table = config.RATE_LIMITS
    entry = table.get(name) or table.get(name.split(":", 1)[0]) or {}
    return Limits(**entry)


def safe_name(name: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "-." else "_" for ch in name)


class Pacer:
    def __init__(self, name: str, ledger=None, clock=time.time, sleep=time.sleep):
        self.name, self.limits = name, limits_for(name)
        self.clock, self.sleep = clock, sleep
        self.ledger = ledger
        self.entries = []                       # (time, requests, tokens), one per question
        if ledger is not None and ledger.exists():
            for line in ledger.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    e = json.loads(line)
                    self.entries.append((e["t"], e["requests"], e["tokens"]))

    # -- bookkeeping -------------------------------------------------------
    def record(self, requests: int, tokens: int) -> None:
        entry = (self.clock(), int(requests), int(tokens))
        self.entries.append(entry)
        if self.ledger is not None:
            self.ledger.parent.mkdir(parents=True, exist_ok=True)
            with self.ledger.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"t": entry[0], "requests": entry[1], "tokens": entry[2]}) + "\n")

    def used(self, window: float) -> tuple:
        since = self.clock() - window
        recent = [e for e in self.entries if e[0] > since]
        return sum(e[1] for e in recent), sum(e[2] for e in recent)

    def guess(self) -> tuple:
        """(requests, tokens) the next question will probably use."""
        recent = [e for e in self.entries if e[2] > 0][-20:]
        if recent:
            return (max(e[1] for e in recent), int(statistics.median(e[2] for e in recent)))
        return 3, config.EVAL_FIRST_GUESS_TOKENS

    # -- the two questions the runner asks ---------------------------------
    def daily_room(self) -> tuple:
        """(True, None) when today's limits have room for one more question, else
        (False, the time when enough of the last 24 hours will have passed)."""
        lim = self.limits
        if not (lim.rpd or lim.tpd):
            return True, None
        need_r, need_t = self.guess()
        used_r, used_t = self.used(DAY)
        over_r = lim.rpd and used_r + need_r > lim.rpd * DAY_SHARE
        over_t = lim.tpd and used_t + need_t > lim.tpd * DAY_SHARE
        if not (over_r or over_t):
            return True, None
        return False, self._time_when_free(DAY, lim.rpd * DAY_SHARE if over_r else None,
                                           lim.tpd * DAY_SHARE if over_t else None, need_r, need_t)

    def wait_for_minute(self) -> float:
        """Sleep until one more question fits inside the per-minute limits. Returns seconds waited."""
        lim = self.limits
        if not (lim.rpm or lim.tpm):
            return 0.0
        need_r, need_t = self.guess()
        waited = 0.0
        for _ in range(100):
            free_at = self._time_when_free(MINUTE, lim.rpm * MINUTE_SHARE if lim.rpm else None,
                                           lim.tpm * MINUTE_SHARE if lim.tpm else None, need_r, need_t)
            if free_at <= self.clock():
                return waited
            pause = max(1.0, free_at - self.clock())
            self.sleep(pause)
            waited += pause
        return waited

    def _time_when_free(self, window, cap_r, cap_t, need_r, need_t) -> float:
        """The moment enough old entries leave the window for the next question to fit.
        A question bigger than a whole window's allowance may still go when the window is empty."""
        now = self.clock()
        recent = sorted(e for e in self.entries if e[0] > now - window)
        used_r, used_t = sum(e[1] for e in recent), sum(e[2] for e in recent)

        def fits(r, t):
            return ((cap_r is None or r + need_r <= cap_r or r == 0)
                    and (cap_t is None or t + need_t <= cap_t or t == 0))
        if fits(used_r, used_t):
            return now
        for t, r, tok in recent:                 # oldest first; each leaves at t + window
            used_r, used_t = used_r - r, used_t - tok
            if fits(used_r, used_t):
                return t + window + 1.0
        return now + window
