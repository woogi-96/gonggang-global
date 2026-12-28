"""SQLite 저장소.

항상 저장: 가상 예시 상대, 약속(임의 세션 번호 + 상대 번호 + UTC 시각 + 채팅/화상).
사용자가 동의하고 '프로필 저장'을 누를 때만 저장: 닉네임, PIN 해시, 프로필.
저장하지 않는 것: 이메일 주소, PIN 원문.

[생성형 AI 사용 공개] 코드와 가상 예시 인물은 생성형 AI(Anthropic Claude)로 만들었다.
"""
import hashlib
import hmac
import json
import secrets
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path

SLOT = timedelta(minutes=30)
KEEP_DAYS = 180  # 이 기간 동안 쓰지 않은 프로필은 지운다
MAX_FAILS, LOCK_SECONDS = 5, 15 * 60
MODES = ["chat", "video"]
SCHEMA = 2  # 표 구조를 바꾸면 올린다. 앱이 init()을 다시 실행한다.
DB_PATH = Path(__file__).with_name("gonggang.db")

# 모두 가상 인물·가상 대학. 시간은 상대방 현지 시각이고 요일은 0=월요일이다.
# id, 이름, 대학 기호, 국가, 시간대, 관심사, 수준, 요일, 시작, 끝, 아바타 모양
PARTNERS = [
    ("yuki", "Yuki", "A", "jp", "Asia/Tokyo", ["kpop", "data", "travel"], "advanced", [1], "14:00", "14:30", 0),
    ("linh", "Linh", "B", "vn", "Asia/Ho_Chi_Minh", ["kpop", "cooking", "travel"], "intermediate", [3], "12:00", "12:30", 1),
    ("yuen", "Yu-en", "C", "tw", "Asia/Taipei", ["data", "movie", "book"], "beginner", [1], "13:00", "13:30", 2),
    ("haruto", "Haruto", "D", "jp", "Asia/Tokyo", ["game", "sports", "movie"], "intermediate", [0, 2], "16:00", "18:00", 3),
    ("minh", "Minh", "E", "vn", "Asia/Ho_Chi_Minh", ["game", "data", "sports"], "beginner", [2, 4], "09:00", "11:00", 4),
    ("chiawei", "Chia-wei", "F", "tw", "Asia/Taipei", ["cooking", "travel", "movie"], "advanced", [4, 5], "10:00", "12:00", 5),
    ("ploy", "Ploy", "G", "th", "Asia/Bangkok", ["cooking", "book", "movie"], "intermediate", [1, 6], "12:00", "13:30", 6),
    ("aoi", "Aoi", "H", "jp", "Asia/Tokyo", ["book", "kpop", "cooking"], "beginner", [5, 6], "11:00", "13:00", 7),
]
FIELDS = ["id", "name", "uni", "country", "tz", "interests", "level", "days", "start", "end", "avatar"]


def _connect():
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    return con


def init():
    with closing(_connect()) as con, con:
        con.execute(
            "CREATE TABLE IF NOT EXISTS partners (id TEXT PRIMARY KEY, name TEXT, uni TEXT, country TEXT, tz TEXT,"
            " interests TEXT, level TEXT, days TEXT, start TEXT, \"end\" TEXT, avatar INTEGER)"
        )
        con.execute(
            "CREATE TABLE IF NOT EXISTS appointments (id INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT NOT NULL,"
            " partner_id TEXT NOT NULL, start_utc TEXT NOT NULL, UNIQUE (sid, start_utc))"
        )
        if "mode" not in [r["name"] for r in con.execute("PRAGMA table_info(appointments)")]:
            con.execute("ALTER TABLE appointments ADD COLUMN mode TEXT NOT NULL DEFAULT 'chat'")
        con.execute(
            "CREATE TABLE IF NOT EXISTS profiles (nick TEXT PRIMARY KEY, salt BLOB NOT NULL, pin BLOB NOT NULL, sid TEXT NOT NULL UNIQUE,"
            " data TEXT NOT NULL, fails INTEGER NOT NULL DEFAULT 0, locked_until REAL NOT NULL DEFAULT 0, used REAL NOT NULL)"
        )
        con.executemany(
            "INSERT OR REPLACE INTO partners VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            [tuple(json.dumps(v) if isinstance(v, list) else v for v in p) for p in PARTNERS],
        )


def partners():
    with closing(_connect()) as con:
        rows = [dict(r) for r in con.execute("SELECT * FROM partners")]
    for r in rows:
        r["interests"], r["days"] = json.loads(r["interests"]), json.loads(r["days"])
    order = [p[0] for p in PARTNERS]
    return sorted((r for r in rows if r["id"] in order), key=lambda r: order.index(r["id"]))


def add_appointment(sid, partner_id, start_utc, mode="chat"):
    """이미 있는 약속과 조금이라도 겹치면 False. 확인과 저장을 한 트랜잭션에서 처리한다."""
    with closing(_connect()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        booked = con.execute("SELECT start_utc FROM appointments WHERE sid=?", (sid,)).fetchall()
        if any(abs(datetime.fromisoformat(r["start_utc"]) - start_utc) < SLOT for r in booked):
            return False
        con.execute(
            "INSERT INTO appointments (sid, partner_id, start_utc, mode) VALUES (?,?,?,?)",
            (sid, partner_id, start_utc.isoformat(), mode),
        )
    return True


def appointments(sid):
    with closing(_connect()) as con:
        rows = con.execute("SELECT * FROM appointments WHERE sid=? ORDER BY start_utc", (sid,)).fetchall()
    return [{**dict(r), "start": datetime.fromisoformat(r["start_utc"])} for r in rows]


def cancel_appointment(sid, appt_id):
    with closing(_connect()) as con, con:
        con.execute("DELETE FROM appointments WHERE id=? AND sid=?", (appt_id, sid))


# ---------- 프로필과 PIN ----------
def _hash(pin, salt):
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), salt, 300_000)


def _key(nick):
    return nick.strip().casefold()


def _purge(con, now):
    old = [(r["sid"],) for r in con.execute("SELECT sid FROM profiles WHERE used < ?", (now - KEEP_DAYS * 86400,))]
    con.executemany("DELETE FROM appointments WHERE sid=?", old)
    con.executemany("DELETE FROM profiles WHERE sid=?", old)


def create_profile(nick, pin, sid, data, now=None):
    """새 프로필을 만들고 약속 목록 번호(sid)를 돌려준다. 닉네임이 이미 있으면 None."""
    now, salt = now or time.time(), secrets.token_bytes(16)
    digest = _hash(pin, salt)
    with closing(_connect()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        _purge(con, now)
        if con.execute("SELECT 1 FROM profiles WHERE nick=?", (_key(nick),)).fetchone():
            return None
        if con.execute("SELECT 1 FROM profiles WHERE sid=?", (sid,)).fetchone():
            sid = secrets.token_hex(16)  # 다른 프로필의 약속 목록과 섞이지 않게 한다
        con.execute(
            "INSERT INTO profiles (nick, salt, pin, sid, data, used) VALUES (?,?,?,?,?,?)",
            (_key(nick), salt, digest, sid, json.dumps(data), now),
        )
    return sid


def login(nick, pin, now=None):
    """(결과, 프로필) - 결과는 'ok', 'wrong', 'locked'. 없는 닉네임도 'wrong'으로 답한다."""
    now = now or time.time()
    with closing(_connect()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        _purge(con, now)
        r = con.execute("SELECT * FROM profiles WHERE nick=?", (_key(nick),)).fetchone()
        if not r:
            return "wrong", None
        if now < r["locked_until"]:
            return "locked", None
        if hmac.compare_digest(_hash(pin, r["salt"]), r["pin"]):
            con.execute("UPDATE profiles SET fails=0, locked_until=0, used=? WHERE nick=?", (now, r["nick"]))
            return "ok", {"sid": r["sid"], "data": json.loads(r["data"])}
        fails = r["fails"] + 1
        locked = fails >= MAX_FAILS
        con.execute(
            "UPDATE profiles SET fails=?, locked_until=? WHERE nick=?",
            (0 if locked else fails, now + LOCK_SECONDS if locked else 0, r["nick"]),
        )
        return ("locked" if locked else "wrong"), None


def update_profile(nick, data):
    with closing(_connect()) as con, con:
        return con.execute("UPDATE profiles SET data=?, used=? WHERE nick=?", (json.dumps(data), time.time(), _key(nick))).rowcount > 0


def delete_profile(nick):
    """프로필과 그 약속을 함께 지운다."""
    with closing(_connect()) as con, con:
        con.execute("DELETE FROM appointments WHERE sid=(SELECT sid FROM profiles WHERE nick=?)", (_key(nick),))
        con.execute("DELETE FROM profiles WHERE nick=?", (_key(nick),))
