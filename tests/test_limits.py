"""The public demo's limiter (Step 4, decisions E-124 to E-127), on a fake clock: no test
ever waits for real time."""
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

from web.limits import Limiter, duration

PACIFIC = ZoneInfo("America/Los_Angeles")


class Clock:
    def __init__(self, when: datetime):
        self.t = when.timestamp()

    def __call__(self):
        return self.t


def make(clock, daily=10, ip=30, site=450, flood=10):
    return Limiter(daily, ip, site, flood, "America/Los_Angeles", "test-secret", clock=clock)


def noon(day=24, month=12, year=2026):
    return Clock(datetime(year, month, day, 12, 0, tzinfo=PACIFIC))


def use(limiter, clock, visitor="v1", ip="198.51.100.4", n=1, step=7.0):
    """n questions, a few seconds apart (so the flood limit stays out of the way)."""
    results = []
    for _ in range(n):
        results.append(limiter.reserve(visitor, ip))
        clock.t += step
    return results


def test_the_eleventh_question_of_the_day_is_refused():
    clock = noon()
    lim = make(clock)
    assert all(slot for slot, _ in use(lim, clock, n=10))
    slot, refusal = lim.reserve("v1", "198.51.100.4")
    assert slot is None and refusal["kind"] == "limit_visitor"
    assert "Your 10 questions for today are used" in refusal["message"] and refusal["resets_in_seconds"] > 0
    assert lim.status("v1", "198.51.100.4")["remaining"] == 0


def test_a_question_given_back_is_not_used():
    clock = noon()
    lim = make(clock)
    slot, _ = lim.reserve("v1", "198.51.100.4")
    lim.release(slot)                                  # a greeting, a busy reply or a too-long one
    assert lim.status("v1", "198.51.100.4")["remaining"] == 10
    assert lim.site_used() == 0


def test_two_requests_at_nine_of_ten_let_exactly_one_through():
    clock = noon()
    lim = make(clock)
    use(lim, clock, n=9)
    barrier, got = threading.Barrier(2), []

    def go():
        barrier.wait()
        got.append(lim.reserve("v1", "198.51.100.4")[0])
    threads = [threading.Thread(target=go) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sum(s is not None for s in got) == 1


def test_clearing_the_cookie_does_not_reset_the_ip_ceiling():
    clock = noon()
    lim = make(clock)
    for n in range(3):                                 # three "new visitors" on one connection, 10 each
        assert all(slot for slot, _ in use(lim, clock, visitor=f"cleared-{n}", n=10))
    slot, refusal = lim.reserve("cleared-again", "198.51.100.4")
    assert slot is None and refusal["kind"] == "limit_ip"
    assert lim.ip_daily_limit > lim.daily_limit       # looser than one visitor's limit
    assert lim.reserve("someone-else", "198.51.100.99")[0] is not None   # other connections are fine


def test_the_site_cap_says_the_demo_is_full():
    clock = noon()
    lim = make(clock, site=3)
    for n in range(3):
        assert use(lim, clock, visitor=f"v{n}", ip=f"198.51.100.{n}")[0][0]
    slot, refusal = lim.reserve("v9", "198.51.100.9")
    assert slot is None and refusal["kind"] == "demo_full" and "The demo is full today" in refusal["message"]


def test_the_day_ends_at_midnight_pacific_on_ordinary_and_clock_change_days():
    for day, hours in (((2026, 12, 24), 24), ((2026, 3, 8), 23), ((2026, 11, 1), 25)):
        clock = Clock(datetime(*day, 0, 0, 1, tzinfo=PACIFIC))
        lim = make(clock)
        assert lim.resets_in_seconds() == hours * 3600 - 1, day
    clock = Clock(datetime(2026, 12, 24, 23, 50, 0, tzinfo=PACIFIC))
    lim = make(clock)
    use(lim, clock, n=10)
    assert lim.reserve("v1", "198.51.100.4")[0] is None
    clock.t = datetime(2026, 12, 25, 0, 0, 30, tzinfo=PACIFIC).timestamp()
    assert lim.status("v1", "198.51.100.4")["remaining"] == 10
    assert lim.reserve("v1", "198.51.100.4")[0] is not None


def test_the_flood_limit_counts_refused_requests_too():
    clock = noon()
    lim = make(clock)
    for _ in range(10):
        assert lim.reserve("v1", "198.51.100.4")[0] is not None
    slot, refusal = lim.reserve("v1", "198.51.100.4")              # the 11th within a minute
    assert slot is None and refusal["kind"] == "slow_down" and refusal["retry_after_seconds"] >= 1
    clock.t += 30
    assert all(lim.reserve("v1", "198.51.100.4")[0] is None for _ in range(5))   # 5 more, refused
    clock.t += 32                                  # the first 11 are now over a minute old
    ok = [lim.reserve("v2", "198.51.100.4")[0] is not None for _ in range(6)]
    assert ok == [True] * 5 + [False]              # the 5 refused requests still count


def test_the_raw_ip_is_never_kept():
    clock = noon()
    lim = make(clock)
    use(lim, clock, n=3, ip="203.0.113.77")
    state = repr((lim._visitors, lim._ips, lim._recent))
    assert "203.0.113.77" not in state
    first = lim.ip_key("203.0.113.77")
    clock.t += 24 * 3600
    assert lim.ip_key("203.0.113.77") != first     # the salt changes every day


def test_durations_read_plainly():
    assert duration(5 * 3600 + 12 * 60) == "5 h 12 m"
    assert duration(400) == "7 m" and duration(5) == "1 m"
