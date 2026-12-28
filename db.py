"""SQLite 저장소.

저장하는 것: 가상 예시 상대, 약속(임의 세션 번호 + 상대 번호 + UTC 시각).
저장하지 않는 것: 학교 이름, 이메일, 관심사 등 사용자가 입력한 프로필.

[생성형 AI 사용 공개] 코드와 가상 예시 인물은 생성형 AI(Anthropic Claude)로 만들었다.
"""
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path

SLOT = timedelta(minutes=30)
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


def add_appointment(sid, partner_id, start_utc):
    """이미 있는 약속과 조금이라도 겹치면 False. 확인과 저장을 한 트랜잭션에서 처리한다."""
    with closing(_connect()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        booked = con.execute("SELECT start_utc FROM appointments WHERE sid=?", (sid,)).fetchall()
        if any(abs(datetime.fromisoformat(r["start_utc"]) - start_utc) < SLOT for r in booked):
            return False
        con.execute(
            "INSERT INTO appointments (sid, partner_id, start_utc) VALUES (?,?,?)",
            (sid, partner_id, start_utc.isoformat()),
        )
    return True


def appointments(sid):
    with closing(_connect()) as con:
        rows = con.execute("SELECT * FROM appointments WHERE sid=? ORDER BY start_utc", (sid,)).fetchall()
    return [{**dict(r), "start": datetime.fromisoformat(r["start_utc"])} for r in rows]


def cancel_appointment(sid, appt_id):
    with closing(_connect()) as con, con:
        con.execute("DELETE FROM appointments WHERE id=? AND sid=?", (appt_id, sid))
