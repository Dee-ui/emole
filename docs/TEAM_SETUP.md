# Emolé for a team: setting it up, and joining

Team mode runs Emolé on **one computer** in your office (the "host"). Everyone else on the
same network opens it in their browser and signs in. Each person sees only their own chats.
Nothing goes to the internet: the model runs on the host, with Ollama.

- **Part A** is for the person who sets it up and looks after it (the admin).
- **Part B** is for everyone else: how to join.
- **Part C** is what to check when something does not work.

---

## Part A. For the admin: set it up once

### A1. Install Emolé on the host computer

Follow [Run it](../README.md#run-it) in the README on the computer that will host it, and
check that it works for you alone first (`python -m web.app`, then open
http://127.0.0.1:8000). Install the Ollama app too, and pull the model
(`ollama pull qwen2.5:7b-instruct`).

*Why:* if it works on the host by itself, any later problem is about the network, which
is much easier to find.

**Choose the host with care.** It must stay switched on and awake while people use Emolé
(set its sleep setting to "never" while plugged in). The model needs a reasonable computer:
16 GB of memory is comfortable. Ollama answers one question at a time, so when several
people ask at once, they wait their turn; for a large team, use a stronger computer.

### A2. Settings in `.env`

Open `.env` on the host and set:

```
EMOLE_MODE=team
EMOLE_WEB_HOST=0.0.0.0
SESSION_SECRET=<a long random value>
```

Make the random value with this command and paste what it prints:

```
python -c "import secrets; print(secrets.token_hex(32))"
```

*Why:*
- `EMOLE_MODE=team` turns on sign-in, with a short lock-out after 5 wrong passwords.
- `EMOLE_WEB_HOST=0.0.0.0` lets other computers on the network reach the host. The
  default, `127.0.0.1`, means "this computer only".
- `SESSION_SECRET` signs everyone's sign-in cookie. Keep it secret, like a password. If you
  ever change it, everyone is signed out and simply signs in again.

### A3. Create a sign-in for each person

```
python scripts/set_password.py
```

It asks for a username, a display name, a role and a password (typed twice, hidden).
The first sign-in you make is an **admin**; the others default to **user**.

| Role | What it can do |
|---|---|
| admin | everything a user can; meant for whoever looks after the sign-ins (the server also lets an admin, and only an admin, list the users at `/api/admin/users`) |
| user | ask questions and keep their own chats |

Make your own sign-in first, then one for each teammate. Give each person their username
and first password **face to face or by phone**, not in a group chat or an email thread.

Other things the same command does:
- **Change someone's password or role:** run it again with the same username.
- **Take a sign-in away** (someone leaves the team):
  `python scripts/set_password.py --remove USERNAME`. It refuses to remove the last admin.

Restart Emolé after any change to the sign-ins.

*Why a command and not a web page:* creating accounts needs someone at the host's own
keyboard, so there is no sign-up page that anyone on the network could misuse.

### A4. Let the other computers in (the firewall)

The first time you start Emolé with `EMOLE_WEB_HOST=0.0.0.0`, Windows shows a "Windows
Defender Firewall" window for Python. Tick **Private networks** only, and click **Allow
access**. Leave "Public networks" unticked.

If the window never appeared, or you clicked the wrong button, open PowerShell **as
administrator** and run:

```
New-NetFirewallRule -DisplayName "Emole 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Private
```

Also check that Windows treats your office network as **Private**: Settings, Network and
internet, your Wi-Fi or Ethernet connection, Network profile type: Private.

*Why:* the firewall blocks incoming connections by default. "Private" means networks you
trust, like the office; "Public" means places like a café, where nobody should reach your
computer.

### A5. Start it, and find the address to share

```
python -m web.app
```

The start message shows two addresses:

```
Emolé (team mode) is ready.
  On this computer:            http://127.0.0.1:8000
  From others on your network: http://192.168.1.20:8000
```

The second one (with your computer's own numbers) is the address your teammates open. If
it is missing, find the address with `ipconfig` (Windows: the "IPv4 Address" line of your
Wi-Fi or Ethernet adapter), `ipconfig getifaddr en0` (Mac) or `hostname -I` (Linux).

The address can change when the computer reconnects to the network. If your office router
allows it, ask whoever manages it to give the host a **fixed address** (a "DHCP
reservation"), so the link you share keeps working.

### A6. Keep it safe

- **Only on a network you trust.** On a plain office network the site uses `http`, not
  `https`, so a password crosses the network unencrypted. That is fine on a trusted office
  network, but never run team mode on public Wi-Fi, and never open port 8000 to the internet
  on your router.
- **Reaching it from outside the office** needs proper protection: a company VPN, or a
  reverse proxy with an `https` certificate in front of Emolé (then set
  `EMOLE_COOKIE_SECURE=true`). Ask your IT team before doing this.
- **The saved chats live on the host** in `data/app.sqlite`, and the sign-ins in
  `secrets/users.json` (passwords are stored only as bcrypt hashes, never as text). Anyone
  who can open those files on the host can read the chats, so keep the host's own Windows
  account protected with a password.
- **Back up** `secrets/` and `data/app.sqlite` if the chats matter to your team. Never
  commit them to Git (they are ignored on purpose).

---

## Part B. For a teammate: how to join

1. **Get three things from your admin:** the address (for example
   `http://192.168.1.20:8000`), your username, and your first password.
2. **Be on the office network** (the same Wi-Fi or cable as the host, or the company VPN).
3. **Open the address** in Chrome or Edge. You will see the sign-in page.
4. **Sign in.** After 5 wrong passwords the sign-in is locked for a minute; wait, then try
   again carefully.
5. **Ask away.** Your chats are saved and only you see them in the app. Click
   **Start fresh** for a new chat; use the pencil and bin icons to rename or delete one.
   Ask "What data do you have?" to see everything she knows.
6. **Bookmark the address** so you can come back.

**Forgot your password?** Ask your admin to set a new one (Part A3). There is no
"forgot password" email, because nothing in team mode talks to the internet.

---

## Part C. When something does not work

| What you see | What to check |
|---|---|
| The page does not load at all | Is the host switched on and awake, with Emolé running? Are you on the same network? Is the address typed exactly, including `http://` and `:8000`? |
| It loads on the host but not on other computers | `EMOLE_WEB_HOST=0.0.0.0` in `.env` (then restart); the firewall rule (A4); the network profile is Private |
| "No sign-in has been set up yet" | Run `python scripts/set_password.py` on the host, then restart Emolé |
| "Wrong username or password" | Usernames are exact (no spaces, same letters); ask the admin to reset the password |
| "Too many wrong tries" | Wait one minute, then try again |
| Answers are very slow | Ollama answers one question at a time; the first answer after the host starts also loads the model. Make sure the Ollama app is running on the host |
| The address stopped working | The host's address changed (A5): ask your admin for the new one |
