"""limits.py: the public demo's daily limits (Context 6.3, decisions E-124 to E-127).

Why: the public demo runs on free model quotas that every visitor shares, together with
the owner's own test runs. These limits keep one visitor, one network or one flood from
using it all up. docs/LIMITS.md has the quotas and the arithmetic behind the numbers.

The rules, in plain words:
  - one visitor may ask DAILY_LIMIT questions a day (10). A visitor is a random id kept in
    the signed session cookie.
  - one IP may ask IP_DAILY_LIMIT a day (30). It is looser, because offices, campuses and
    mobile networks put many people behind one address. It stops someone clearing their
    cookies for 10 more. The IP is never stored: only a hash made with a salt that
    changes every day, so yesterday's hashes cannot be tied to anyone.
  - the whole site may answer SITE_DAILY_CAP questions a day (450).
  - nobody may send more than FLOOD_PER_MINUTE requests a minute to the ask route (10),
    counted per visitor and per IP, refused requests included.
  - "a day" is the calendar day in LIMIT_TZ (Pacific time, the clock Gemini resets on).

Only a real model answer uses a question. A slot is reserved BEFORE the engine runs, under
a lock, so two quick clicks at 9 of 10 cannot both get through; it is given back when the
reply turns out not to count (busy, too long, or answered by code with no model call).

Counters live in memory in one process: a restart, or Render's free plan going to sleep,
resets them. The providers' own limits stay the real backstop.
"""
import hashlib
import hmac
import ipaddress
import threading
import time
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

FLOOD_WINDOW_SECONDS = 60


@dataclass
class Slot:
    """One reserved question, to keep or to give back."""
    day: str
    visitor: str
    ip_key: str


class Limiter:
    def __init__(self, daily_limit: int, ip_daily_limit: int, site_cap: int, flood_per_minute: int,
                 tz: str, secret: str, clock=time.time):
        self.daily_limit, self.ip_daily_limit = daily_limit, ip_daily_limit
        self.site_cap, self.flood_per_minute = site_cap, flood_per_minute
        self.tz, self.clock = ZoneInfo(tz), clock
        self._secret = secret.encode("utf-8")
        self._lock = threading.Lock()
        self._day = None
        self._visitors, self._ips, self._site = {}, {}, 0
        self._recent = {}                    # ("v" or "i", key) -> request times in the last minute

    # ------------------------------------------------------------------ the clock
    def day(self, now: float = None) -> str:
        now = self.clock() if now is None else now
        return datetime.fromtimestamp(now, self.tz).date().isoformat()

    def resets_in_seconds(self, now: float = None) -> int:
        """Seconds until the next midnight in LIMIT_TZ. Built from the local date, so the
        days when the clocks change (23 or 25 hours long) come out right."""
        now = self.clock() if now is None else now
        today = datetime.fromtimestamp(now, self.tz).date()
        tomorrow = today + timedelta(days=1)
        midnight = datetime(tomorrow.year, tomorrow.month, tomorrow.day, tzinfo=self.tz)
        return max(1, int(round(midnight.timestamp() - now)))

    def _roll(self, now: float) -> str:
        day = self.day(now)
        if day != self._day:
            self._day = day
            self._visitors, self._ips, self._site = {}, {}, 0
            self._recent = {k: q for k, q in self._recent.items() if q and now - q[-1] < FLOOD_WINDOW_SECONDS}
        return day

    # ------------------------------------------------------------------ the IP, hashed
    def ip_key(self, ip: str, now: float = None) -> str:
        """A short hash of the IP, salted with a secret that changes every day. The raw IP
        is never kept anywhere."""
        try:
            address = ipaddress.ip_address((ip or "").strip())
            if address.version == 6 and address.ipv4_mapped is None:
                # One home or phone holds a whole /64 block of IPv6 addresses and can change
                # within it at will, so the block is what counts (Step 5, E-177).
                ip = str(ipaddress.ip_network((address, 64), strict=False))
        except ValueError:
            pass
        salt = hmac.new(self._secret, self.day(now).encode("ascii"), hashlib.sha256).digest()
        return hmac.new(salt, (ip or "?").encode("utf-8"), hashlib.sha256).hexdigest()[:20]

    # ------------------------------------------------------------------ what the page shows
    def _remaining(self, visitor: str, ip_key: str) -> int:
        left = min(self.daily_limit - self._visitors.get(visitor, 0),
                   self.ip_daily_limit - self._ips.get(ip_key, 0))
        return max(0, left)

    def status(self, visitor: str, ip: str) -> dict:
        """The counter for the top bar: always the server's numbers."""
        with self._lock:
            now = self.clock()
            self._roll(now)
            return {"remaining": self._remaining(visitor, self.ip_key(ip, now)), "limit": self.daily_limit,
                    "resets_in_seconds": self.resets_in_seconds(now)}

    # ------------------------------------------------------------------ reserve and give back
    def reserve(self, visitor: str, ip: str):
        """(Slot, None) when the question may go ahead, or (None, refusal) when it may not.
        A refusal is {'kind', 'message', 'resets_in_seconds' or 'retry_after_seconds'}."""
        with self._lock:
            now = self.clock()
            day = self._roll(now)
            ipk = self.ip_key(ip, now)
            resets = self.resets_in_seconds(now)
            # 1. Flood: every request counts, refused ones included.
            wait = 0
            for key in (("v", visitor), ("i", ipk)):
                q = self._recent.setdefault(key, deque())
                while q and now - q[0] >= FLOOD_WINDOW_SECONDS:
                    q.popleft()
                q.append(now)
                if len(q) > self.flood_per_minute:
                    wait = max(wait, FLOOD_WINDOW_SECONDS - (now - q[0]))
            if len(self._recent) > 20000:                       # forget quiet keys now and then
                self._recent = {k: q for k, q in self._recent.items()
                                if q and now - q[-1] < FLOOD_WINDOW_SECONDS}
            if wait:
                return None, {"kind": "slow_down", "retry_after_seconds": max(1, int(wait + 0.999)),
                              "message": "That's a lot of questions in one minute. Please wait a few "
                                         "seconds, then ask again."}
            # 2. The daily limits, the most specific first.
            if self._visitors.get(visitor, 0) >= self.daily_limit:
                return None, {"kind": "limit_visitor", "resets_in_seconds": resets,
                              "message": f"Your {self.daily_limit} questions for today are used. "
                                         f"They come back in {duration(resets)}."}
            if self._ips.get(ipk, 0) >= self.ip_daily_limit:
                return None, {"kind": "limit_ip", "resets_in_seconds": resets,
                              "message": f"This internet connection has used its {self.ip_daily_limit} "
                                         "questions for today (several people can share one connection). "
                                         f"They come back in {duration(resets)}."}
            if self._site >= self.site_cap:
                return None, {"kind": "demo_full", "resets_in_seconds": resets,
                              "message": "The demo is full today. Emolé uses free models, and today's "
                                         f"free quota is used up. It comes back in {duration(resets)}."}
            self._visitors[visitor] = self._visitors.get(visitor, 0) + 1
            self._ips[ipk] = self._ips.get(ipk, 0) + 1
            self._site += 1
            return Slot(day, visitor, ipk), None

    def release(self, slot: Slot) -> None:
        """Give a reserved question back (the reply did not use a model)."""
        with self._lock:
            if slot is None or slot.day != self._day:
                return                                         # a new day started: nothing to give back
            for counts, key in ((self._visitors, slot.visitor), (self._ips, slot.ip_key)):
                counts[key] = max(0, counts.get(key, 0) - 1)
            self._site = max(0, self._site - 1)

    def site_used(self) -> int:
        with self._lock:
            self._roll(self.clock())
            return self._site


def duration(seconds: int) -> str:
    """5 h 12 m, or 7 m, for the messages and the counter."""
    minutes = max(1, int(seconds + 59) // 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours} h {minutes} m" if hours else f"{minutes} m"
