"""저장소. Secrets에 [database]가 있으면 Supabase(Postgres), 없으면 이 폴더의 SQLite 파일을 쓴다.

항상 저장: 가상 예시 상대, 약속(임의 세션 번호 + 상대 번호 + UTC 시각 + 채팅/화상).
사용자가 동의하고 '프로필 저장'을 누를 때만 저장: 닉네임, PIN 해시, 프로필.
방에서 대화할 때만 저장: 채팅 글과 표시 이름, 언어, AI 도움 동의 여부, 화상 연결에 필요한 정보.
두 사람이 모두 AI 도움에 동의했을 때만 저장: 화상에서 한 말의 글자 기록, 번역과 복습 내용.
학생 매칭에 참여할 때만 저장: 학교 메일의 도메인, 메일 주소를 되돌릴 수 없게 바꾼 값(중복 참여·차단·신고 확인용), 신청 기록.
저장하지 않는 것: 이메일 주소, PIN 원문, 화상의 영상과 소리.

[생성형 AI 사용 공개] 코드와 가상 예시 인물은 생성형 AI(Anthropic Claude)로 만들었다.
"""
import hashlib
import hmac
import json
import secrets
import sqlite3
import threading
import time
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

from matching import ZONES

SLOT = timedelta(minutes=30)
KEEP_DAYS = 180  # 이 기간 동안 쓰지 않은 프로필은 지운다
MAX_FAILS, LOCK_SECONDS = 5, 15 * 60
MODES = ["chat", "video"]
CHAT_HOURS = 24  # 약속이 끝나고 이만큼 지난 대화는 지운다
SEAT_SECONDS = 60  # 손님이 이만큼 접속하지 않으면 자리를 비운 것으로 본다
MAX_MESSAGES, MAX_TEXT, MAX_SIGNAL = 600, 500, 60_000
SCHEMA = 5  # 표 구조를 바꾸면 올린다. 앱이 init()을 다시 실행한다.
MAX_PENDING = 5  # 답을 기다리는 신청은 한 사람이 이만큼만 보낼 수 있다
HIDE_REPORTS = 3  # 서로 다른 학생 이만큼이 신고하면 매칭에서 뺀다
REASONS = ["rude", "fake", "spam", "other"]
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


class _Local(sqlite3.Connection):
    def insert(self, sql, args):
        return self.execute(sql, args).lastrowid

    def columns(self, table):
        return [r["name"] for r in self.execute(f"PRAGMA table_info({table})")]


_remote, _remote_key, _remote_lock = None, None, threading.Lock()


def use(url=None, password=None, schema="gonggang"):
    """어디에 저장할지 정한다. 같은 설정으로 다시 부르면 아무 일도 하지 않는다. 저장소를 구분하는 값을 돌려준다."""
    global _remote, _remote_key
    key = (url, password, schema) if url else None
    with _remote_lock:
        if key != _remote_key:
            import pg

            old, _remote = _remote, pg.Store(url, password, schema) if key else None
            _remote_key = key
            if old:
                old.pool.close(timeout=1)
    return hashlib.sha256(repr(key or str(DB_PATH)).encode()).hexdigest()


def remote():
    return _remote


def ping():
    """원격 저장소가 답하는지 본다. 답이 없으면 오류를 낸다."""
    if _remote:
        with _remote.pool.connection(timeout=5) as raw:
            raw.execute("SELECT 1")


def _connect():
    if _remote:
        import pg

        return pg.Session(_remote)
    con = sqlite3.connect(DB_PATH, timeout=10, factory=_Local)
    con.row_factory = sqlite3.Row
    return con


def _put(con, table, keys, **cols):
    """같은 열쇠의 줄이 있으면 바꾸고 없으면 넣는다."""
    names = [f'"{c}"' for c in cols]
    con.execute(
        f"INSERT INTO {table} ({', '.join(names)}) VALUES ({', '.join('?' * len(names))}) ON CONFLICT ({keys})"
        f" DO UPDATE SET {', '.join(f'{n}=excluded.{n}' for n in names)}", tuple(cols.values()),
    )


def init():
    with closing(_connect()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        if _remote:
            _remote.prepare(con)
        con.execute(
            "CREATE TABLE IF NOT EXISTS partners (id TEXT PRIMARY KEY, name TEXT, uni TEXT, country TEXT, tz TEXT,"
            " interests TEXT, level TEXT, days TEXT, start TEXT, \"end\" TEXT, avatar INTEGER)"
        )
        con.execute(
            "CREATE TABLE IF NOT EXISTS appointments (id INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT NOT NULL,"
            " partner_id TEXT NOT NULL, start_utc TEXT NOT NULL, UNIQUE (sid, start_utc))"
        )
        if "mode" not in con.columns("appointments"):
            con.execute("ALTER TABLE appointments ADD COLUMN mode TEXT NOT NULL DEFAULT 'chat'")
        if "room" not in con.columns("appointments"):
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
        if "ai" not in con.columns("messages"):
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
        if "pub" not in con.columns("profiles"):
            # sid는 본인 확인에 쓰므로 남에게 보이지 않는다. 다른 학생에게는 pub만 쓴다.
            for col in ("pub TEXT", "mail TEXT", "domain TEXT", "listed INTEGER NOT NULL DEFAULT 0"):
                con.execute(f"ALTER TABLE profiles ADD COLUMN {col}")
            for r in con.execute("SELECT nick FROM profiles").fetchall():
                con.execute("UPDATE profiles SET pub=? WHERE nick=?", (secrets.token_hex(8), r["nick"]))
        if "peer" not in con.columns("appointments"):
            con.execute("ALTER TABLE appointments ADD COLUMN peer TEXT")
        con.execute(
            "CREATE TABLE IF NOT EXISTS requests (id INTEGER PRIMARY KEY AUTOINCREMENT, sender TEXT NOT NULL, receiver TEXT NOT NULL,"
            " start_utc TEXT NOT NULL, mode TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', closed_by TEXT, appt INTEGER)"
        )
        con.execute("CREATE TABLE IF NOT EXISTS blocks (owner TEXT, target TEXT, at REAL NOT NULL, PRIMARY KEY (owner, target))")
        con.execute("CREATE TABLE IF NOT EXISTS reports (owner TEXT, target TEXT, reason TEXT NOT NULL, at REAL NOT NULL, PRIMARY KEY (owner, target))")
        con.execute("CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v BLOB NOT NULL)")
        con.execute("INSERT INTO meta VALUES ('mail_key', ?) ON CONFLICT DO NOTHING", (secrets.token_bytes(32),))
        for p in PARTNERS:
            _put(con, "partners", "id", **{k: json.dumps(v) if isinstance(v, list) else v for k, v in zip(FIELDS, p)})
        if _remote:
            _remote.protect(con)


def partners():
    with closing(_connect()) as con:
        rows = [dict(r) for r in con.execute("SELECT * FROM partners")]
    for r in rows:
        r["interests"], r["days"] = json.loads(r["interests"]), json.loads(r["days"])
    order = [p[0] for p in PARTNERS]
    return sorted((r for r in rows if r["id"] in order), key=lambda r: order.index(r["id"]))


def _busy(con, sid):
    return [datetime.fromisoformat(r["start_utc"]) for r in con.execute("SELECT start_utc FROM appointments WHERE sid=? OR peer=?", (sid, sid))]


def _clash(con, sid, start):
    return any(abs(b - start) < SLOT for b in _busy(con, sid))


def add_appointment(sid, partner_id, start_utc, mode="chat"):
    """이미 있는 약속과 조금이라도 겹치면 False. 확인과 저장을 한 트랜잭션에서 처리한다."""
    with closing(_connect()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        if _clash(con, sid, start_utc):
            return False
        con.execute(
            "INSERT INTO appointments (sid, partner_id, start_utc, mode, room) VALUES (?,?,?,?,?)",
            (sid, partner_id, start_utc.isoformat(), mode, secrets.token_hex(16)),
        )
    return True


def appointments(sid):
    with closing(_connect()) as con:
        rows = con.execute("SELECT * FROM appointments WHERE sid=? OR peer=? ORDER BY start_utc", (sid, sid)).fetchall()
    return [{**dict(r), "start": datetime.fromisoformat(r["start_utc"])} for r in rows]


def cancel_appointment(sid, appt_id):
    with closing(_connect()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        if con.execute("DELETE FROM appointments WHERE id=? AND (sid=? OR peer=?)", (appt_id, sid, sid)).rowcount:
            con.execute("UPDATE requests SET status='cancelled', closed_by=? WHERE appt=?", (sid, appt_id))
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
        rows = con.execute("SELECT * FROM appointments WHERE (sid=? OR guest=? OR peer=?) AND start_utc > ? ORDER BY start_utc", (sid, sid, sid, limit)).fetchall()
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
        if r["peer"]:  # 매칭으로 잡은 약속에는 정해진 두 사람만 들어온다
            return ("guest" if sid == r["peer"] else "full"), appt
        # 초대 링크를 나중에 다시 열어도 들어올 수 있게, 자리를 비운 손님의 자리는 넘겨준다.
        if r["guest"] != sid or now - r["guest_seen"] > 10:
            con.execute(
                "UPDATE appointments SET guest=?, guest_seen=? WHERE id=? AND (guest IS NULL OR guest=? OR guest_seen < ?)",
                (sid, now, r["id"], sid, now - SEAT_SECONDS),
            )
        seat = con.execute("SELECT guest FROM appointments WHERE id=?", (r["id"],)).fetchone()
        if not seat:  # 읽는 사이에 상대가 약속을 취소했다
            return None, None
        return ("guest" if seat["guest"] == sid else "full"), appt


def reset_room(sid, appt_id):
    """초대 링크를 새로 만든다. 이전 링크와 대화는 사라진다."""
    token = secrets.token_hex(16)
    with closing(_connect()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        if not con.execute("UPDATE appointments SET room=?, guest=NULL WHERE id=? AND sid=? AND peer IS NULL", (token, appt_id, sid)).rowcount:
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
        return con.insert(
            "INSERT INTO messages (appt, role, name, text, at, spoken) VALUES (?,?,?,?,?,?)",
            (appt_id, role, name[:20], text and text[:MAX_TEXT], now, int(spoken)),
        )


def messages(appt_id):
    with closing(_connect()) as con:
        rows = con.execute("SELECT * FROM messages WHERE appt=? ORDER BY id", (appt_id,)).fetchall()
    return [{**dict(r), "ai": json.loads(r["ai"]) if r["ai"] else None} for r in rows]


def set_ai(msg_id, data):
    with closing(_connect()) as con, con:
        con.execute("UPDATE messages SET ai=? WHERE id=?", (json.dumps(data), msg_id))


def set_member(appt_id, role, lang, ai):
    with closing(_connect()) as con, con:
        _put(con, "members", "appt, role", appt=appt_id, role=role, lang=lang, ai=int(ai))


def members(appt_id):
    """{역할: {"lang", "ai"}} - ai는 AI 도움에 동의했는지."""
    with closing(_connect()) as con:
        return {r["role"]: {"lang": r["lang"], "ai": bool(r["ai"])} for r in con.execute("SELECT * FROM members WHERE appt=?", (appt_id,))}


def put_review(appt_id, role, last, lang, data):
    with closing(_connect()) as con, con:
        _put(con, "reviews", "appt, role", appt=appt_id, role=role, last=last, lang=lang, data=json.dumps(data))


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
        con.execute("INSERT INTO ai_usage VALUES (?, 0) ON CONFLICT DO NOTHING", (day,))
        return con.execute("UPDATE ai_usage SET n=n+1 WHERE day=? AND n<?", (day, limit)).rowcount > 0


def put_signal(appt_id, role, data):
    text = json.dumps(data)
    if len(text) <= MAX_SIGNAL:
        with closing(_connect()) as con, con:
            _put(con, "signals", "appt, role", appt=appt_id, role=role, data=text)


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
    for (sid,) in old:
        _remove(con, sid)
    con.execute("DELETE FROM reports WHERE at < ?", (now - KEEP_DAYS * 86400,))
    con.execute(
        "DELETE FROM blocks WHERE at < ? AND NOT (owner IN (SELECT mail FROM profiles WHERE mail IS NOT NULL)"
        " AND target IN (SELECT mail FROM profiles WHERE mail IS NOT NULL))", (now - KEEP_DAYS * 86400,),
    )
    con.execute("DELETE FROM requests WHERE start_utc < ?", (datetime.fromtimestamp(now - 86400, timezone.utc).isoformat(),))
    _sweep(con)


def _remove(con, sid):
    """프로필과 약속을 지운다. 상대에게는 취소로 보인다."""
    _close(con, sid)
    con.execute("DELETE FROM appointments WHERE sid=? OR peer=?", (sid, sid))
    con.execute("DELETE FROM profiles WHERE sid=?", (sid,))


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
            "INSERT INTO profiles (nick, salt, pin, sid, data, used, pub) VALUES (?,?,?,?,?,?,?)",
            (_key(nick), salt, digest, sid, json.dumps(data), now, secrets.token_hex(8)),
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
        con.execute("BEGIN IMMEDIATE")
        return con.execute("UPDATE profiles SET data=?, used=? WHERE nick=?", (json.dumps(data), time.time(), _key(nick))).rowcount > 0


def delete_profile(nick):
    """프로필과 그 약속을 함께 지운다."""
    with closing(_connect()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        r = con.execute("SELECT sid FROM profiles WHERE nick=?", (_key(nick),)).fetchone()
        if r:
            _remove(con, r["sid"])
        _sweep(con)


# ---------- 실제 학생 매칭 ----------
# 차단과 신고는 메일을 바꾼 값으로 기록한다. 프로필을 지우고 다시 만들어도 풀리지 않는다.
def mail_id(email):
    """메일 주소를 되돌릴 수 없는 값으로 바꾼다. 같은 사람이면 '+별칭'을 붙여도 같은 값이 나온다."""
    user, _, domain = email.strip().lower().partition("@")
    with closing(_connect()) as con:
        key = con.execute("SELECT v FROM meta WHERE k='mail_key'").fetchone()["v"]
    return hmac.new(key, f"{user.split('+')[0]}@{domain}".encode(), hashlib.sha256).hexdigest()


def set_mail(sid, mail, domain):
    """메일 인증을 마친 프로필에 표시한다. 다른 메일로 바꾸면 매칭 참여는 다시 골라야 한다."""
    with closing(_connect()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        r = con.execute("SELECT mail, data FROM profiles WHERE sid=?", (sid,)).fetchone()
        if not r:
            return
        if r["mail"] != mail:
            _unlist(con, sid)
        data = json.dumps({**json.loads(r["data"]), "verified": "mail"})
        con.execute("UPDATE profiles SET mail=?, domain=?, data=? WHERE sid=?", (mail, domain, data, sid))


def _student(r):
    """다른 학생에게 보여도 되는 항목만 담는다. sid와 mail은 넣지 않는다."""
    d = json.loads(r["data"])
    country = d.get("country", "kr")
    return {
        "id": r["pub"], "real": True, "name": d.get("name") or r["nick"], "school": d["school"], "domain": r["domain"] or "", "country": country,
        "tz": ZONES[country], **{k: d[k] for k in ("interests", "level", "days", "start", "end")}, "avatar": int(r["pub"][:4], 16) % len(PARTNERS),
    }


def account(sid):
    """내 매칭 상태: 메일 인증을 마쳤는지, 참여 중인지, 신고로 멈췄는지."""
    with closing(_connect()) as con:
        r = con.execute("SELECT mail, listed FROM profiles WHERE sid=?", (sid,)).fetchone()
        return {"mail": bool(r and r["mail"]), "listed": bool(r and r["listed"]), "stopped": bool(r and r["mail"] and _stopped(con, r["mail"]))}


def student(sid):
    with closing(_connect()) as con:
        r = con.execute("SELECT * FROM profiles WHERE sid=?", (sid,)).fetchone()
    return _student(r) if r else None


def _stopped(con, mail):
    return con.execute("SELECT COUNT(*) FROM reports WHERE target=?", (mail,)).fetchone()[0] >= HIDE_REPORTS


def _close(con, sid, other=None):
    """기다리는 신청과 아직 남은 매칭 약속을 취소로 바꾼다. other가 있으면 그 사람과의 것만."""
    who, args = "(sender=? OR receiver=?)", [sid, sid]
    if other:
        who, args = "((sender=? AND receiver=?) OR (sender=? AND receiver=?))", [sid, other, other, sid]
    con.execute(f"DELETE FROM appointments WHERE id IN (SELECT appt FROM requests WHERE status='accepted' AND {who})", args)
    con.execute(f"UPDATE requests SET status='cancelled', closed_by=? WHERE status IN ('pending', 'accepted') AND {who}", [sid, *args])
    _sweep(con)


def _unlist(con, sid):
    con.execute("UPDATE profiles SET listed=0 WHERE sid=?", (sid,))
    con.execute("UPDATE requests SET status='cancelled', closed_by=? WHERE status='pending' AND (sender=? OR receiver=?)", (sid, sid, sid))


def set_listed(sid, on):
    """매칭 참여를 켜거나 끈다. 메일 인증을 하지 않았거나 신고로 멈춘 사람은 켤 수 없다."""
    with closing(_connect()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        if not on:
            _unlist(con, sid)
            return True
        r = con.execute("SELECT mail FROM profiles WHERE sid=?", (sid,)).fetchone()
        if not r or not r["mail"] or _stopped(con, r["mail"]):
            return False
        # 한 사람은 프로필 하나로만 참여한다. PIN을 잊고 새로 만든 경우 예전 것은 내린다.
        for old in con.execute("SELECT sid FROM profiles WHERE mail=? AND listed=1 AND sid!=?", (r["mail"], sid)).fetchall():
            _unlist(con, old["sid"])
        con.execute("UPDATE profiles SET listed=1 WHERE sid=?", (sid,))
        return True


def _visible(con, sid):
    """나에게 보이는 학생들. 나도 참여 중이어야 하고, 어느 쪽이든 차단했으면 서로 보이지 않는다."""
    me = con.execute("SELECT mail FROM profiles WHERE sid=? AND listed=1", (sid,)).fetchone()
    if not me:
        return []
    return con.execute(
        "SELECT * FROM profiles WHERE listed=1 AND sid!=? AND mail NOT IN (SELECT target FROM blocks WHERE owner=?)"
        " AND mail NOT IN (SELECT owner FROM blocks WHERE target=?)", (sid, me["mail"], me["mail"]),
    ).fetchall()


def students(sid):
    with closing(_connect()) as con:
        return [{**_student(r), "busy": _busy(con, r["sid"])} for r in _visible(con, sid)]


def send_request(sid, pub, start, mode, now=None):
    """'sent', 'gone', 'past', 'conflict', 'dup', 'limit' 중 하나."""
    now = now or datetime.now(timezone.utc)
    with closing(_connect()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        them = next((r["sid"] for r in _visible(con, sid) if r["pub"] == pub), None)
        if not them:
            return "gone"
        if start <= now:
            return "past"
        if _clash(con, sid, start) or _clash(con, them, start):
            return "conflict"
        # 거절한 사람에게 같은 때 다시 조르지 못하게, 거절된 신청도 그 시각이 지날 때까지 센다.
        if con.execute(
            "SELECT 1 FROM requests WHERE start_utc > ? AND ((sender=? AND receiver=? AND status IN ('pending', 'declined'))"
            " OR (sender=? AND receiver=? AND status='pending'))", (now.isoformat(), sid, them, them, sid),
        ).fetchone():
            return "dup"
        if con.execute("SELECT COUNT(*) FROM requests WHERE sender=? AND status='pending' AND start_utc > ?", (sid, now.isoformat())).fetchone()[0] >= MAX_PENDING:
            return "limit"
        con.execute("INSERT INTO requests (sender, receiver, start_utc, mode) VALUES (?,?,?,?)", (sid, them, start.isoformat(), mode))
    return "sent"


def requests(sid, now=None):
    """아직 시각이 지나지 않은 신청. 받은 것과 보낸 것, 상대가 거절하거나 취소한 것."""
    now = now or datetime.now(timezone.utc)
    with closing(_connect()) as con:
        rows = con.execute("SELECT * FROM requests WHERE (sender=? OR receiver=?) AND start_utc > ? ORDER BY start_utc, id", (sid, sid, now.isoformat())).fetchall()
        out = []
        for r in rows:
            sent = r["sender"] == sid
            other = con.execute("SELECT * FROM profiles WHERE sid=?", (r["receiver"] if sent else r["sender"],)).fetchone()
            out.append({
                "id": r["id"], "start": datetime.fromisoformat(r["start_utc"]), "mode": r["mode"], "status": r["status"], "sent": sent,
                "by_me": r["closed_by"] == sid, "who": _student(other) if other else None,
            })
    return out


def answer_request(sid, req_id, yes, now=None):
    """받은 사람만 답할 수 있다. 'accepted', 'declined', 'gone', 'conflict' 중 하나."""
    now = now or datetime.now(timezone.utc)
    with closing(_connect()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        r = con.execute("SELECT * FROM requests WHERE id=? AND receiver=? AND status='pending' AND start_utc > ?", (req_id, sid, now.isoformat())).fetchone()
        if not r:
            return "gone"
        if not yes:
            con.execute("UPDATE requests SET status='declined', closed_by=? WHERE id=?", (sid, req_id))
            return "declined"
        start = datetime.fromisoformat(r["start_utc"])
        if _clash(con, sid, start) or _clash(con, r["sender"], start):
            return "conflict"
        appt = con.insert(
            "INSERT INTO appointments (sid, partner_id, start_utc, mode, room, peer) VALUES (?,'',?,?,?,?)",
            (r["sender"], r["start_utc"], r["mode"], secrets.token_hex(16), sid),
        )
        con.execute("UPDATE requests SET status='accepted', appt=? WHERE id=?", (appt, req_id))
    return "accepted"


def withdraw_request(sid, req_id):
    with closing(_connect()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        con.execute("DELETE FROM requests WHERE id=? AND sender=? AND status='pending'", (req_id, sid))


def block(sid, pub, reason=None, now=None):
    """서로 보이지 않게 하고 둘 사이의 신청과 약속을 없앤다. reason이 있으면 신고도 남긴다. 신고한 사람 수를 돌려준다."""
    now = now or time.time()
    with closing(_connect()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        me = con.execute("SELECT mail FROM profiles WHERE sid=? AND mail IS NOT NULL", (sid,)).fetchone()
        them = con.execute("SELECT sid, mail FROM profiles WHERE pub=? AND mail IS NOT NULL", (pub,)).fetchone()
        if not me or not them or me["mail"] == them["mail"]:
            return 0
        _put(con, "blocks", "owner, target", owner=me["mail"], target=them["mail"], at=now)
        _close(con, sid, them["sid"])
        if reason in REASONS:
            _put(con, "reports", "owner, target", owner=me["mail"], target=them["mail"], reason=reason, at=now)
            if _stopped(con, them["mail"]):
                for r in con.execute("SELECT sid FROM profiles WHERE mail=?", (them["mail"],)).fetchall():
                    _unlist(con, r["sid"])
        return con.execute("SELECT COUNT(*) FROM reports WHERE target=?", (them["mail"],)).fetchone()[0]
