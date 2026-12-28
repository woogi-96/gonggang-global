"""SQLite 저장소. 방문자마다 파일을 나눠 서로의 입력과 약속이 섞이지 않게 한다."""
import json
import re
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from .seed import STUDENTS
from .timeslots import MEETING, UTC

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
KEEP_SECONDS = 7 * 24 * 3600

SCHEMA = """
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY,
    nickname TEXT NOT NULL,
    university TEXT NOT NULL,
    interests TEXT NOT NULL,
    languages TEXT NOT NULL,
    slots TEXT NOT NULL,
    verified INTEGER NOT NULL DEFAULT 0,
    is_sample INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS meetings (
    id INTEGER PRIMARY KEY,
    student_a INTEGER NOT NULL REFERENCES students(id),
    student_b INTEGER NOT NULL REFERENCES students(id),
    start_utc TEXT NOT NULL
);
"""


class SlotTaken(Exception):
    """확정하려는 시간에 둘 중 한 명의 약속이 이미 있다."""


def valid_space(space):
    return bool(re.fullmatch(r"[0-9a-f]{32}", space or ""))


def remove_old_files(folder=DATA_DIR):
    for path in Path(folder).glob("*.db"):
        if time.time() - path.stat().st_mtime > KEEP_SECONDS:
            path.unlink(missing_ok=True)


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as con:
            con.executescript(SCHEMA)
            con.execute("BEGIN IMMEDIATE")
            if not con.execute("SELECT 1 FROM students LIMIT 1").fetchone():
                self._seed(con)

    @contextmanager
    def _connect(self):
        con = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        con.row_factory = sqlite3.Row
        try:
            yield con
            if con.in_transaction:
                con.execute("COMMIT")
        except BaseException:
            if con.in_transaction:
                con.execute("ROLLBACK")
            raise
        finally:
            con.close()

    def _seed(self, con):
        for student in STUDENTS:
            self._insert(con, student, verified=1, is_sample=1)

    @staticmethod
    def _insert(con, s, verified, is_sample):
        return con.execute(
            "INSERT INTO students (nickname, university, interests, languages, slots, verified, is_sample)"
            " VALUES (?,?,?,?,?,?,?)",
            (s["nickname"], s["university"], json.dumps(s["interests"]), json.dumps(s["languages"]),
             json.dumps(s["slots"]), verified, is_sample),
        ).lastrowid

    def reset(self):
        with self._connect() as con:
            con.execute("BEGIN IMMEDIATE")
            con.execute("DELETE FROM meetings")
            con.execute("DELETE FROM students")
            self._seed(con)

    def students(self):
        with self._connect() as con:
            rows = con.execute("SELECT * FROM students ORDER BY id").fetchall()
        return [
            {**dict(r), "interests": json.loads(r["interests"]), "languages": json.loads(r["languages"]),
             "slots": [tuple(s) for s in json.loads(r["slots"])]}
            for r in rows
        ]

    def save_student(self, s, student_id=None):
        with self._connect() as con:
            if student_id is None:
                return self._insert(con, s, verified=0, is_sample=0)
            con.execute(
                "UPDATE students SET nickname=?, university=?, interests=?, languages=?, slots=? WHERE id=?",
                (s["nickname"], s["university"], json.dumps(s["interests"]), json.dumps(s["languages"]),
                 json.dumps(s["slots"]), student_id),
            )
            return student_id

    def verify(self, student_id):
        with self._connect() as con:
            con.execute("UPDATE students SET verified=1 WHERE id=?", (student_id,))

    def meetings(self, student_id=None):
        with self._connect() as con:
            rows = con.execute("SELECT * FROM meetings ORDER BY start_utc").fetchall()
        return [
            {**dict(r), "start": datetime.fromisoformat(r["start_utc"])}
            for r in rows
            if student_id is None or student_id in (r["student_a"], r["student_b"])
        ]

    def busy(self):
        taken = {}
        for m in self.meetings():
            for sid in (m["student_a"], m["student_b"]):
                taken.setdefault(sid, []).append(m["start"])
        return taken

    def book(self, a, b, start):
        """충돌 확인과 저장을 한 트랜잭션에서 처리해 이중 예약을 막는다."""
        start = start.astimezone(UTC)
        with self._connect() as con:
            con.execute("BEGIN IMMEDIATE")
            rows = con.execute(
                "SELECT start_utc FROM meetings WHERE student_a IN (?,?) OR student_b IN (?,?)", (a, b, a, b)
            )
            if any(abs(datetime.fromisoformat(r["start_utc"]) - start) < MEETING for r in rows):
                raise SlotTaken
            return con.execute(
                "INSERT INTO meetings (student_a, student_b, start_utc) VALUES (?,?,?)",
                (a, b, start.isoformat()),
            ).lastrowid

    def cancel(self, meeting_id):
        with self._connect() as con:
            con.execute("DELETE FROM meetings WHERE id=?", (meeting_id,))
