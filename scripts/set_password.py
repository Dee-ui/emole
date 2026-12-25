"""set_password.py: create a sign-in, or change its password or role (team mode, and local
mode when EMOLE_LOCAL_LOGIN is on).

    python scripts/set_password.py

It asks for a username, a display name, a role (admin or user) and a password (typed
twice, hidden). It saves the username with a bcrypt HASH of the password in
secrets/users.json, which is git-ignored. The password itself is never written anywhere.
Run it again with the same username to change the password or the role.

    python scripts/set_password.py --remove USERNAME

takes a person's sign-in away (Step 4 group 2). Their saved chats stay in data/app.sqlite
until you delete that file; with the sign-in gone, nobody can open them in the app.
How a team uses all this: docs/TEAM_SETUP.md.

Why a command and not a web page: creating accounts needs someone at the server's own
keyboard, so there is no sign-up page anyone on the network could attack (decision E-135).
"""
import argparse
import getpass
import json

from emole import config
from web.auth import ROLES, hash_password


def save(users: dict) -> None:
    config.USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    config.USERS_FILE.write_text(json.dumps(users, indent=2), encoding="utf-8")


def remove(users: dict, username: str) -> int:
    if username not in users:
        print(f"There is no sign-in called '{username}'.")
        return 1
    admins = [n for n, u in users.items() if u.get("role") == "admin"]
    if admins == [username]:
        print(f"'{username}' is the only admin. Make another admin first, so someone can still "
              "manage sign-ins.")
        return 1
    del users[username]
    save(users)
    print(f"Removed the sign-in '{username}'. Restart the website if it is running.")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Create, change or remove a sign-in for Emolé.")
    parser.add_argument("--remove", metavar="USERNAME", help="take this person's sign-in away")
    args = parser.parse_args()
    users = json.loads(config.USERS_FILE.read_text(encoding="utf-8")) if config.USERS_FILE.exists() else {}
    if args.remove:
        return remove(users, args.remove.strip())
    if users:
        listed = ", ".join(f"{name} ({u.get('role', 'user')})" for name, u in users.items())
        print("Existing sign-ins:", listed)
    username = input("Username: ").strip()
    while not username or len(username) > 100 or " " in username:
        username = input("  Please type a username (no spaces): ").strip()
    old = users.get(username, {})
    display = input(f"Display name [{old.get('display_name', username.title())}]: ").strip() \
        or old.get("display_name", username.title())
    default_role = old.get("role") or ("admin" if not users else "user")
    role = input(f"Role, admin or user [{default_role}]: ").strip().lower() or default_role
    while role not in ROLES:
        role = input("  Please type admin or user: ").strip().lower()
    while True:
        pw = getpass.getpass("Password (at least 10 characters, typing is hidden): ")
        if len(pw) < 10:
            print("  Too short. Use at least 10 characters.")
            continue
        if len(pw.encode("utf-8")) > 72:
            print("  Too long. Use at most 72 characters.")
            continue
        if getpass.getpass("Type it again: ") != pw:
            print("  The two passwords did not match. Try again.")
            continue
        break
    users[username] = {"display_name": display, "role": role, "password_hash": hash_password(pw)}
    save(users)
    print(f"\nSaved sign-in '{username}' ({role}) to {config.USERS_FILE}")
    print("Restart the website if it is running.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
