"""SQLite 저장소.

항상 저장: 가상 예시 상대, 약속(임의 세션 번호 + 상대 번호 + UTC 시각 + 채팅/화상).
사용자가 동의하고 '프로필 저장'을 누를 때만 저장: 닉네임, PIN 해시, 프로필.
방에서 대화할 때만 저장: 채팅 글과 표시 이름, 언어, AI 도움 동의 여부, 화상 연결에 필요한 정보.
두 사람이 모두 AI 도움에 동의했을 때만 저장: 화상에서 한 말의 글자 기록, 번역과 복습 내용.
저장하지 않는 것: 이메일 주소, PIN 원문, 화상의 영상과 소리.

[생성형 AI 사용 공개] 코드와 가상 예시 인물은 생성형 AI(Anthropic Claude)로 만들었다.
"""
import hashlib
import hmac
import json
import secrets
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

SLOT = timedelta(minutes=30)
KEEP_DAYS = 180  # 이 기간 동안 쓰지 않은 프로필은 지운다
MAX_FAILS, LOCK_SECONDS = 5, 15 * 60
MODES = ["chat", "video"]
CHAT_HOURS = 24  # 약속이 끝나고 이만큼 지난 대화는 지운다
SEAT_SECONDS = 60  # 손님이 이만큼 접속하지 않으면 자리를 비운 것으로 본다
MAX_MESSAGES, MAX_TEXT, MAX_SIGNAL = 600, 500, 60_000
SCHEMA = 4  # 표 구조를 바꾸면 올린다. 앱이 init()을 다시 실행한다.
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
        if "room" not in [r["name"] for r in con.execute("PRAGMA table_info(appointments)")]:
            con.execute("ALTER TABLE appointments ADD COLUMN room TEXT")
            con.execute("ALTER TABLE appointments ADD COLUMN guest TEXT")
            con.execute("ALTER TABLE appointments ADD COLUMN guest_seen REAL NOT NULL DEFAULT 0")
            for r in con.execute("SELECT id FROM appointments").fetchall():
                con.execute("UPDATE appointments SET room=? WHERE id=?", (secrets.token_hex(16), r["id"]))
        con.execute("CREATE UNIQUE INDEX IF NOT EXISTS rooms ON appointments (room)")
        con.execute(
            "CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, appt INTEGER NOT NULL,"
            " role TEXT NOT NULL, name TEXT NOT NULL, text TEXT, at REAL NOT NULL)"
        )
        if "ai" not in [r["name"] for r in con.execute("PRAGMA table_info(messages)")]:
            con.execute("ALTER TABLE messages ADD COLUMN spoken INTEGER NOT NULL DEFAULT 0")
            con.execute("ALTER TABLE messages ADD COLUMN ai TEXT")
        con.execute("CREATE TABLE IF NOT EXISTS members (appt INTEGER, role TEXT, lang TEXT NOT NULL, ai INTEGER NOT NULL, PRIMARY KEY (appt, role))")
        con.execute("CREATE TABLE IF NOT EXISTS reviews (appt INTEGER, role TEXT, last INTEGER NOT NULL, lang TEXT NOT NULL, data TEXT NOT NULL, PRIMARY KEY (appt, role))")
        con.execute("CREATE TABLE IF NOT EXISTS ai_usage (day TEXT PRIMARY KEY, n INTEGER NOT NULL)")
        con.execute("CREATE TABLE IF NOT EXISTS signals (appt INTEGER, role TEXT, data TEXT NOT NULL, PRIMARY KEY (appt, role))")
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
            "INSERT INTO appointments (sid, partner_id, start_utc, mode, room) VALUES (?,?,?,?,?)",
            (sid, partner_id, start_utc.isoformat(), mode, secrets.token_hex(16)),
        )
    return True


def appointments(sid):
    with closing(_connect()) as con:
        rows = con.execute("SELECT * FROM appointments WHERE sid=? ORDER BY start_utc", (sid,)).fetchall()
    return [{**dict(r), "start": datetime.fromisoformat(r["start_utc"])} for r in rows]


def cancel_appointment(sid, appt_id):
    with closing(_connect()) as con, con:
        con.execute("DELETE FROM appointments WHERE id=? AND sid=?", (appt_id, sid))
        _sweep(con)


# ---------- 채팅방과 화상방 ----------
ROOM_TABLES = ("messages", "signals", "members", "reviews")


def _sweep(con):
    """지워진 약속의 대화, 복습, 연결 정보를 함께 지운다."""
    for table in ROOM_TABLES:
        con.execute(f"DELETE FROM {table} WHERE appt NOT IN (SELECT id FROM appointments)")


def upcoming(sid):
    """아직 끝나지 않은 내 약속. 초대받아 들어간 방도 포함한다."""
    limit = (datetime.now(timezone.utc) - SLOT).isoformat()
    with closing(_connect()) as con:
        rows = con.execute("SELECT * FROM appointments WHERE (sid=? OR guest=?) AND start_utc > ? ORDER BY start_utc", (sid, sid, limit)).fetchall()
    return [{**dict(r), "start": datetime.fromisoformat(r["start_utc"])} for r in rows]


def enter_room(token, sid, now=None):
    """(역할, 약속) - 역할은 'host', 'guest', 'full', None. 손님은 동시에 한 명만 받는다."""
    now = now or time.time()
    with closing(_connect()) as con, con:
        r = con.execute("SELECT * FROM appointments WHERE room=?", (token,)).fetchone()
        if not r:
            return None, None
        appt = {**dict(r), "start": datetime.fromisoformat(r["start_utc"])}
        if sid == r["sid"]:
            return "host", appt
        # 초대 링크를 나중에 다시 열어도 들어올 수 있게, 자리를 비운 손님의 자리는 넘겨준다.
        if r["guest"] != sid or now - r["guest_seen"] > 10:
            con.execute(
                "UPDATE appointments SET guest=?, guest_seen=? WHERE id=? AND (guest IS NULL OR guest=? OR guest_seen < ?)",
                (sid, now, r["id"], sid, now - SEAT_SECONDS),
            )
        guest = con.execute("SELECT guest FROM appointments WHERE id=?", (r["id"],)).fetchone()["guest"]
        return ("guest" if guest == sid else "full"), appt


def reset_room(sid, appt_id):
    """초대 링크를 새로 만든다. 이전 링크와 대화는 사라진다."""
    token = secrets.token_hex(16)
    with closing(_connect()) as con, con:
        if not con.execute("UPDATE appointments SET room=?, guest=NULL WHERE id=? AND sid=?", (token, appt_id, sid)).rowcount:
            return None
        for table in ROOM_TABLES:
            con.execute(f"DELETE FROM {table} WHERE appt=?", (appt_id,))
    return token


def add_message(appt_id, role, name, text, now=None, spoken=False):
    """글 번호를 돌려준다. text가 None이면 '들어왔어요' 알림이다. 방이 가득 차면 None."""
    now = now or time.time()
    limit = datetime.fromtimestamp(now, timezone.utc) - SLOT - timedelta(hours=CHAT_HOURS)
    with closing(_connect()) as con, con:
        con.execute(
            "DELETE FROM messages WHERE at < ? AND appt IN (SELECT id FROM appointments WHERE start_utc < ?)",
            (now - CHAT_HOURS * 3600, limit.isoformat()),
        )
        con.execute("DELETE FROM reviews WHERE appt NOT IN (SELECT appt FROM messages)")
        if con.execute("SELECT COUNT(*) FROM messages WHERE appt=?", (appt_id,)).fetchone()[0] >= MAX_MESSAGES:
            return None
        return con.execute(
            "INSERT INTO messages (appt, role, name, text, at, spoken) VALUES (?,?,?,?,?,?)",
            (appt_id, role, name[:20], text and text[:MAX_TEXT], now, int(spoken)),
        ).lastrowid


def messages(appt_id):
    with closing(_connect()) as con:
        rows = con.execute("SELECT * FROM messages WHERE appt=? ORDER BY id", (appt_id,)).fetchall()
    return [{**dict(r), "ai": json.loads(r["ai"]) if r["ai"] else None} for r in rows]


def set_ai(msg_id, data):
    with closing(_connect()) as con, con:
        con.execute("UPDATE messages SET ai=? WHERE id=?", (json.dumps(data), msg_id))


def set_member(appt_id, role, lang, ai):
    with closing(_connect()) as con, con:
        con.execute("INSERT OR REPLACE INTO members VALUES (?,?,?,?)", (appt_id, role, lang, int(ai)))


def members(appt_id):
    """{역할: {"lang", "ai"}} - ai는 AI 도움에 동의했는지."""
    with closing(_connect()) as con:
        return {r["role"]: {"lang": r["lang"], "ai": bool(r["ai"])} for r in con.execute("SELECT * FROM members WHERE appt=?", (appt_id,))}


def put_review(appt_id, role, last, lang, data):
    with closing(_connect()) as con, con:
        con.execute("INSERT OR REPLACE INTO reviews VALUES (?,?,?,?,?)", (appt_id, role, last, lang, json.dumps(data)))


def get_review(appt_id, role):
    with closing(_connect()) as con:
        r = con.execute("SELECT * FROM reviews WHERE appt=? AND role=?", (appt_id, role)).fetchone()
    return {"last": r["last"], "lang": r["lang"], "data": json.loads(r["data"])} if r else None


def count_ai(limit, now=None):
    """오늘(UTC) AI 호출을 하나 센다. 한도를 넘으면 세지 않고 False."""
    day = datetime.fromtimestamp(now or time.time(), timezone.utc).date().isoformat()
    with closing(_connect()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        con.execute("DELETE FROM ai_usage WHERE day < ?", (day,))
        con.execute("INSERT OR IGNORE INTO ai_usage VALUES (?, 0)", (day,))
        return con.execute("UPDATE ai_usage SET n=n+1 WHERE day=? AND n<?", (day, limit)).rowcount > 0


def put_signal(appt_id, role, data):
    text = json.dumps(data)
    if len(text) <= MAX_SIGNAL:
        with closing(_connect()) as con, con:
            con.execute("INSERT OR REPLACE INTO signals VALUES (?,?,?)", (appt_id, role, text))


def get_signal(appt_id, role):
    with closing(_connect()) as con:
        r = con.execute("SELECT data FROM signals WHERE appt=? AND role=?", (appt_id, role)).fetchone()
    return json.loads(r["data"]) if r else None


# ---------- 프로필과 PIN ----------
def _hash(pin, salt):
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), salt, 300_000)


def _key(nick):
    return nick.strip().casefold()


def _purge(con, now):
    old = [(r["sid"],) for r in con.execute("SELECT sid FROM profiles WHERE used < ?", (now - KEEP_DAYS * 86400,))]
    con.executemany("DELETE FROM appointments WHERE sid=?", old)
    con.executemany("DELETE FROM profiles WHERE sid=?", old)
    _sweep(con)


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
        _sweep(con)
