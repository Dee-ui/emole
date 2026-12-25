"""store.py: saved chats for local and team modes, in a small SQLite file (data/app.sqlite).

Public mode saves nothing here: the visitor's browser keeps the chat (decision E-15).

This is a separate file from the DuckDB data on purpose:
  - the country data stays read-only (nothing the website does can change it)
  - chats can be backed up, cleared or moved on their own
Tables:
  chats     one row per conversation (who owns it, its title, when it was used)
  messages  one row per message, with what is needed to show it again: the sentence, the
            code-written notes, the chart, the CSV behind it and the SQL
"""
import json
import sqlite3
import time
import uuid
from contextlib import contextmanager

from emole import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS chats (
    id          TEXT PRIMARY KEY,
    username    TEXT NOT NULL,
    title       TEXT NOT NULL,
    created_at  REAL NOT NULL,
    updated_at  REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
    id          TEXT PRIMARY KEY,
    chat_id     TEXT NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
    role        TEXT NOT NULL,          -- 'user' or 'assistant'
    body        TEXT NOT NULL,          -- the message as the page shows it (JSON)
    resolved    TEXT,                   -- the full question answered (for follow-ups)
    kind        TEXT,
    created_at  REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_chats_user ON chats(username, updated_at);
CREATE INDEX IF NOT EXISTS ix_messages_chat ON messages(chat_id, created_at);
"""
NEW_CHAT_TITLE = "New chat"
HISTORY_KINDS = ("text", "chart", "no_data")      # answers a follow-up may build on


@contextmanager
def db():
    con = sqlite3.connect(config.APP_DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")       # deleting a chat deletes its messages
    try:
        yield con
        con.commit()
    finally:
        con.close()


def init() -> None:
    config.APP_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with db() as con:
        con.executescript(SCHEMA)


# ---------------------------------------------------------------------------
# CHATS
# ---------------------------------------------------------------------------
def list_chats(username: str) -> list:
    with db() as con:
        rows = con.execute("SELECT id, title, updated_at FROM chats WHERE username = ? "
                           "ORDER BY updated_at DESC", [username]).fetchall()
    return [dict(r) for r in rows]


def create_chat(username: str, title: str = NEW_CHAT_TITLE) -> dict:
    now = time.time()
    chat = {"id": uuid.uuid4().hex, "title": title[:80] or NEW_CHAT_TITLE, "updated_at": now}
    with db() as con:
        con.execute("INSERT INTO chats VALUES (?, ?, ?, ?, ?)",
                    [chat["id"], username, chat["title"], now, now])
    return chat


def get_chat(username: str, chat_id: str):
    """The chat only if it belongs to this user, otherwise None."""
    with db() as con:
        row = con.execute("SELECT id, title, updated_at FROM chats WHERE id = ? AND username = ?",
                          [chat_id, username]).fetchone()
    return dict(row) if row else None


def rename_chat(username: str, chat_id: str, title: str) -> bool:
    title = " ".join(title.split())[:80]
    if not title:
        return False
    with db() as con:
        cur = con.execute("UPDATE chats SET title = ? WHERE id = ? AND username = ?",
                          [title, chat_id, username])
    return cur.rowcount == 1


def delete_chat(username: str, chat_id: str) -> bool:
    with db() as con:
        cur = con.execute("DELETE FROM chats WHERE id = ? AND username = ?", [chat_id, username])
    return cur.rowcount == 1


def title_from_question(question: str) -> str:
    """The first question becomes the chat's title (shortened)."""
    words = question.strip().rstrip("?").split()
    return (" ".join(words[:8]) + ("..." if len(words) > 8 else "")) or NEW_CHAT_TITLE


# ---------------------------------------------------------------------------
# MESSAGES
# ---------------------------------------------------------------------------
def add_message(chat_id: str, role: str, body: dict, resolved: str = None, kind: str = None) -> dict:
    msg_id = uuid.uuid4().hex
    now = time.time()
    with db() as con:
        con.execute("INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?, ?)",
                    [msg_id, chat_id, role, json.dumps(body), resolved, kind, now])
        con.execute("UPDATE chats SET updated_at = ? WHERE id = ?", [now, chat_id])
    return {"id": msg_id, "role": role, **body}


def list_messages(chat_id: str) -> list:
    with db() as con:
        rows = con.execute("SELECT id, role, body FROM messages WHERE chat_id = ? ORDER BY created_at",
                           [chat_id]).fetchall()
    return [{"id": r["id"], "role": r["role"], **json.loads(r["body"])} for r in rows]


def question_history(chat_id: str, limit: int = None) -> list:
    """The last few questions answered in this chat, oldest first, as full questions
    (a rewritten follow-up is kept in 'resolved'). The engine cleans them again."""
    limit = limit or config.MAX_HISTORY_TURNS
    history, last_user = [], None
    with db() as con:
        rows = con.execute("SELECT role, body, resolved, kind FROM messages WHERE chat_id = ? "
                           "ORDER BY created_at", [chat_id]).fetchall()
    for r in rows:
        if r["role"] == "user":
            last_user = json.loads(r["body"]).get("text")
        elif r["kind"] in HISTORY_KINDS and last_user:
            history.append(r["resolved"] or last_user)
    return history[-limit:]
