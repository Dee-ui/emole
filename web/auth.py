"""auth.py: sign-in for team mode (and local mode when EMOLE_LOCAL_LOGIN is on).

Passwords are never stored. Only a bcrypt hash is kept: a scrambled fingerprint of the
password that cannot be turned back into it. At sign-in the typed password is hashed and
the two fingerprints are compared. After MAX_LOGIN_FAILURES wrong tries for one name from
one address, that pair waits LOCKOUT_SECONDS before it may try again.

Users live in secrets/users.json (git-ignored), written only by scripts/set_password.py:
  {"amina": {"display_name": "Amina", "role": "admin", "password_hash": "$2b$12$..."}}
Roles: "admin" or "user" (decision E-135). Accounts are created on the server's own command
line, never through a web form, so there is no sign-up page to attack.
"""
import json
import os
import secrets
import threading
import time

import bcrypt

from emole import config

ROLES = ("admin", "user")
_failures = {}                      # (username, address key) -> [count, time of last failure]
_lock = threading.Lock()
_DUMMY_HASH = bcrypt.hashpw(b"not-a-real-user", bcrypt.gensalt(rounds=12)).decode("ascii")


class NoUsers(RuntimeError):
    pass


def load_users() -> dict:
    if not config.USERS_FILE.exists():
        raise NoUsers(f"No users file at {config.USERS_FILE}. Create a sign-in first: "
                      "python scripts/set_password.py")
    return json.loads(config.USERS_FILE.read_text(encoding="utf-8"))


def session_secret() -> str:
    """The key that signs the cookie, so nobody can forge one. SESSION_SECRET in .env (or in
    Render's secret settings) wins; otherwise a key is made once and kept in secrets/."""
    value = os.environ.get("SESSION_SECRET", "").strip()
    if value:
        return value
    path = config.SESSION_KEY_FILE
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(secrets.token_hex(32), encoding="ascii")
    return path.read_text(encoding="ascii").strip()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("ascii")


def locked_for(username: str, address: str) -> int:
    """Seconds left on a lock-out, or 0 if this name may try again from this address."""
    key = (username.lower(), address)
    with _lock:
        entry = _failures.get(key)
        if not entry or entry[0] < config.MAX_LOGIN_FAILURES:
            return 0
        left = int(config.LOCKOUT_SECONDS - (time.time() - entry[1]))
        if left <= 0:
            _failures.pop(key, None)
            return 0
        return left


def check_login(username: str, password: str, address: str):
    """The user's record (display_name, role) if the password is right, otherwise None."""
    user = load_users().get(username)
    # bcrypt always runs, even for unknown names, so the time taken gives nothing away
    stored = user["password_hash"] if user else _DUMMY_HASH
    try:
        ok = bcrypt.checkpw(password.encode("utf-8"), stored.encode("ascii")) and user is not None
    except ValueError:              # bcrypt refuses passwords longer than 72 bytes
        ok = False
    key = (username.lower(), address)
    with _lock:
        if ok:
            _failures.pop(key, None)
        else:
            count = _failures.get(key, [0, 0])[0]
            _failures[key] = [count + 1, time.time()]
    if not ok:
        return None
    return {"display_name": user.get("display_name", username), "role": user.get("role", "user")}
