"""실행: python -m unittest -v

기본은 임시 SQLite 파일로 돈다. DATABASE_URL과 DATABASE_SCHEMA를 주면 Postgres로 돈다.
매번 표를 모두 지우므로 이름이 _test로 끝나는 스키마에서만 실행된다.
"""
import json
import os
import re
import tempfile
import threading
import time as clock
import unittest
from contextlib import closing, contextmanager
from datetime import datetime, time, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

import ai
import db
import i18n
import ics
import mail
from matching import overlap_slots, recommend, to_utc_ranges

NOW = datetime(2026, 12, 28, 3, 0, tzinfo=timezone.utc)  # 월요일 12:00 KST
PARTNERS = [dict(zip(db.FIELDS, p)) for p in db.PARTNERS]
ME = {"interests": ["kpop", "data"], "days": [1, 3], "start": time(14), "end": time(14, 30), "level": "intermediate"}


REMOTE = os.environ.get("DATABASE_URL")
SPACE = os.environ.get("DATABASE_SCHEMA", "")
if REMOTE and not SPACE.endswith("_test"):
    raise SystemExit("DATABASE_SCHEMA must end with _test: the tests delete every table in it")


def start():
    """빈 저장소로 시작한다."""
    db.use(REMOTE, schema=SPACE)
    if REMOTE:
        with closing(db._connect()) as con:
            con.raw.execute(f"DROP SCHEMA IF EXISTS {SPACE} CASCADE")
    db.init()


def stored():
    """저장된 모든 내용. 남기지 않기로 한 값이 없는지 볼 때 쓴다."""
    if not REMOTE:
        return db.DB_PATH.read_bytes()
    import pg

    with closing(db._connect()) as con:
        return repr([[list(r.values()) for r in con.execute(f"SELECT * FROM {x}")] for x in pg.TABLES]).encode()


def local(dt, tz):
    d = dt.astimezone(ZoneInfo(tz))
    return d.weekday(), f"{d:%H:%M}"


class Matching(unittest.TestCase):
    def test_example_top3(self):
        got = recommend(ME, PARTNERS, NOW)
        self.assertEqual([(r["partner_id"], r["score"]) for r in got], [("yuki", 92), ("linh", 70), ("yuen", 62)])
        want = {"yuki": ((1, "14:00"), "Asia/Tokyo", (1, "14:00")), "linh": ((3, "14:00"), "Asia/Ho_Chi_Minh", (3, "12:00")), "yuen": ((1, "14:00"), "Asia/Taipei", (1, "13:00"))}
        for r in got:
            kst, tz, there = want[r["partner_id"]]
            self.assertEqual(local(r["slots"][0], "Asia/Seoul"), kst)
            self.assertEqual(local(r["slots"][0], tz), there)

    def test_needs_30_minutes(self):
        a = NOW + timedelta(hours=1)
        self.assertEqual(overlap_slots([(a, a + timedelta(minutes=29))], [(a, a + timedelta(hours=1))], NOW), [])
        self.assertEqual(len(overlap_slots([(a, a + timedelta(minutes=60))], [(a, a + timedelta(hours=1))], NOW)), 2)

    def test_own_time_zone_and_country(self):
        got = recommend({**ME, "country": "jp"}, PARTNERS, NOW, top=9)
        self.assertNotIn("jp", [dict((p["id"], p["country"]) for p in PARTNERS)[r["partner_id"]] for r in got])
        linh = [p for p in PARTNERS if p["id"] == "linh"]
        vn = {**ME, "country": "vn", "start": time(12), "end": time(12, 30)}
        self.assertEqual(recommend(vn, [{**linh[0], "country": "th", "tz": "Asia/Bangkok"}], NOW)[0]["slots"], recommend(ME, linh, NOW)[0]["slots"])

    def test_busy_slots_hidden(self):
        slot = recommend(ME, PARTNERS[:1], NOW)[0]["slots"]
        self.assertEqual(recommend(ME, [{**PARTNERS[0], "busy": slot}], NOW), [])

    def test_no_overlap(self):
        self.assertEqual(recommend({**ME, "start": time(3), "end": time(4)}, PARTNERS, NOW), [])

    def test_past_slots_hidden(self):
        late = datetime(2026, 12, 29, 6, 0, tzinfo=timezone.utc)  # 화요일 15:00 KST
        for r in recommend(ME, PARTNERS, late):
            self.assertTrue(all(s > late for s in r["slots"]))

    def test_utc_can_be_previous_day(self):
        s, _ = to_utc_ranges([1], time(8), time(9), "Asia/Seoul", NOW)[0]
        self.assertEqual((s.weekday(), s.hour), (0, 23))


class Translations(unittest.TestCase):
    def walk(self, x, path=""):
        if isinstance(x, dict) and "ko" in x:
            yield path, x
        elif isinstance(x, dict):
            for k, v in x.items():
                yield from self.walk(v, f"{path}/{k}")
        elif isinstance(x, list):
            for i, v in enumerate(x):
                yield from self.walk(v, f"{path}/{i}")

    def test_all_languages_filled(self):
        n = 0
        for table in (i18n.TEXT, i18n.INTERESTS, i18n.LEVEL_TEXT, i18n.COUNTRIES, i18n.PHRASE_LANGS, i18n.CARDS):
            for path, d in self.walk(table):
                n += 1
                self.assertEqual(set(d), set(i18n.LANGS), path)
                if path not in ("/hero_pre", "/hero_3"):  # 어순 때문에 비워 두는 조각
                    self.assertTrue(all(v.strip() for v in d.values()), path)
                holes = [sorted(re.findall(r"{(\w+)}", v)) for v in d.values()]
                self.assertTrue(all(h == holes[0] for h in holes), path)
                for lang in ("zh", "en", "ja"):
                    self.assertIsNone(re.search("[가-힣]", d[lang]), path)
        self.assertGreater(n, 100)

    def test_app_keys_exist(self):
        src = Path(__file__).with_name("app.py").read_text(encoding="utf-8")
        for k in re.findall(r'\bt\("(\w+)"', src) + re.findall(r'"(err_\w+)"', src):
            self.assertIn(k, i18n.TEXT)

    def test_no_korean_in_screen_code(self):
        for line in Path(__file__).with_name("app.py").read_text(encoding="utf-8").split('"""', 2)[2].splitlines():
            code = line.split("#", 1)[0] if line.strip().startswith("#") else line
            if '"""' not in code:
                self.assertIsNone(re.search("[가-힣]", code), line)

    def test_phrase_language_order(self):
        self.assertEqual(list(i18n.PHRASE_LANGS), ["kr", "cn", "tw", "jp", "vn", "th"])

    def test_cards_have_every_phrase(self):
        for c in i18n.CARDS:
            self.assertEqual(set(c["p"]), set(i18n.PHRASE_LANGS))


class Storage(unittest.TestCase):
    def test_appointments(self):
        old = db.DB_PATH
        with tempfile.TemporaryDirectory() as d:
            db.DB_PATH = Path(d) / "t.db"
            try:
                start()
                self.assertTrue(db.add_appointment("a", "yuki", NOW))
                self.assertFalse(db.add_appointment("a", "yuen", NOW))
                self.assertFalse(db.add_appointment("a", "yuen", NOW + timedelta(minutes=20)))  # 일부만 겹침
                self.assertTrue(db.add_appointment("b", "yuki", NOW))
                self.assertEqual(db.appointments("a")[0]["start"], NOW)
                db.cancel_appointment("b", db.appointments("a")[0]["id"])
                self.assertEqual(len(db.appointments("a")), 1)
            finally:
                db.DB_PATH = old


    def test_profiles(self):
        old = db.DB_PATH
        with tempfile.TemporaryDirectory() as d:
            db.DB_PATH = Path(d) / "t.db"
            try:
                start()
                self.assertEqual(db.create_profile("Mina", "123456", "s1", {"x": 1}, now=1000), "s1")
                self.assertIsNone(db.create_profile("mina", "999999", "s2", {}, now=1000))
                self.assertNotEqual(db.create_profile("jun", "123456", "s1", {}, now=1000), "s1")  # 약속 목록을 공유하지 않는다
                self.assertNotIn(b"123456", stored())
                self.assertEqual([db.login("mina", "000000", now=1001)[0] for _ in range(5)], ["wrong"] * 4 + ["locked"])
                self.assertEqual(db.login("mina", "123456", now=1100)[0], "locked")
                self.assertEqual(db.login("MINA", "123456", now=1001 + db.LOCK_SECONDS), ("ok", {"sid": "s1", "data": {"x": 1}}))
                self.assertEqual(db.login("jun", "123456", now=1000 + 181 * 86400)[0], "wrong")  # 오래 쓰지 않아 삭제됨
            finally:
                db.DB_PATH = old


    def test_rooms(self):
        old = db.DB_PATH
        with tempfile.TemporaryDirectory() as d:
            db.DB_PATH = Path(d) / "t.db"
            try:
                start()
                db.add_appointment("me", "yuki", NOW, "video")
                a = db.appointments("me")[0]
                room, i = a["room"], a["id"]
                self.assertRegex(room, r"^[0-9a-f]{32}$")
                self.assertEqual([db.enter_room(room, s)[0] for s in ("me", "friend", "stranger", "friend")], ["host", "guest", "full", "guest"])
                self.assertEqual([len(db.upcoming(s)) for s in ("me", "friend", "stranger")], [int(NOW > datetime.now(timezone.utc) - db.SLOT)] * 2 + [0])
                import time as clock
                self.assertEqual([db.enter_room(room, s, now=clock.time() + 100)[0] for s in ("later", "friend")], ["guest", "full"])
                self.assertEqual(db.enter_room("0" * 32, "me"), (None, None))
                t0 = NOW.timestamp()
                db.add_message(i, "host", "Mina", None, now=t0)
                db.add_message(i, "guest", "Friend", "x" * 600, now=t0)
                self.assertEqual([m["text"] and len(m["text"]) for m in db.messages(i)], [None, db.MAX_TEXT])
                db.add_message(i, "host", "Mina", "later", now=t0 + 25 * 3600)
                self.assertEqual([m["text"] for m in db.messages(i)], ["later"])  # 24시간이 지난 대화는 지운다
                db.put_signal(i, "host", {"cid": "1", "sdp": "v=0"})
                self.assertEqual(db.get_signal(i, "host")["sdp"], "v=0")
                db.put_signal(i, "host", {"sdp": "x" * db.MAX_SIGNAL})
                self.assertEqual(db.get_signal(i, "host")["sdp"], "v=0")
                self.assertIsNone(db.reset_room("friend", i))
                new = db.reset_room("me", i)
                self.assertEqual((db.enter_room(room, "friend")[0], db.enter_room(new, "stranger")[0], db.messages(i)), (None, "guest", []))
                db.add_message(i, "host", "Mina", "hi")
                db.cancel_appointment("me", i)
                self.assertEqual((db.messages(i), db.get_signal(i, "host")), ([], None))
            finally:
                db.DB_PATH = old


class Students(unittest.TestCase):
    """실제 학생 매칭의 저장 규칙. 화면 없이 확인한다."""

    def setUp(self):
        self.dir, self.old = tempfile.TemporaryDirectory(), db.DB_PATH
        db.DB_PATH = Path(self.dir.name) / "t.db"
        start()
        for who, country in (("mina", "kr"), ("yuki", "jp"), ("linh", "vn")):
            self.join(who, country)
        self.t = NOW + timedelta(days=1)

    def tearDown(self):
        db.DB_PATH = self.old
        self.dir.cleanup()

    def join(self, who, country, mail=None):
        data = {"interests": ["kpop"], "days": [1], "start": "14:00", "end": "15:00", "level": "beginner", "school": "S", "verified": False, "name": who.title(), "country": country}
        self.assertEqual(db.create_profile(who, "123456", who, data), who)
        db.set_mail(who, db.mail_id(mail or f"{who}@x.ac.kr"), "x.ac.kr")
        return db.set_listed(who, True)

    def pub(self, who):
        return db.student(who)["id"]

    def ask(self, a, b, start=None, now=NOW):
        return db.send_request(a, self.pub(b), start or self.t, "video", now=now)

    def inbox(self, who):
        return db.requests(who, now=NOW)

    def names(self, who):
        return sorted(p["name"] for p in db.students(who))

    def test_only_joined_students_see_each_other(self):
        self.assertEqual(self.names("mina"), ["Linh", "Yuki"])
        db.set_listed("yuki", False)
        self.assertEqual((self.names("mina"), self.names("yuki")), (["Linh"], []))
        db.create_profile("nomail", "123456", "nomail", {})
        self.assertFalse(db.set_listed("nomail", True))
        shown = json.dumps(db.students("mina"), default=str)
        self.assertNotIn('"linh"', shown)  # sid
        self.assertNotIn(db.mail_id("linh@x.ac.kr"), shown)

    def test_accept_makes_a_private_room(self):
        self.assertEqual(self.ask("mina", "yuki"), "sent")
        r = self.inbox("yuki")[0]
        self.assertEqual((r["who"]["name"], r["sent"], r["status"]), ("Mina", False, "pending"))
        self.assertEqual([db.answer_request(s, r["id"], True, now=NOW) for s in ("mina", "linh", "yuki", "yuki")], ["gone", "gone", "accepted", "gone"])
        a = db.appointments("yuki")[0]
        self.assertEqual((a["mode"], a["id"]), ("video", db.appointments("mina")[0]["id"]))
        self.assertEqual([db.enter_room(a["room"], s)[0] for s in ("mina", "yuki", "linh", "someone")], ["host", "guest", "full", "full"])
        self.assertIsNone(db.reset_room("mina", a["id"]))
        self.assertFalse(db.add_appointment("yuki", "linh", self.t))
        self.assertEqual(self.ask("linh", "mina"), "conflict")
        self.assertEqual(next(p for p in db.students("linh") if p["name"] == "Mina")["busy"], [self.t])
        db.cancel_appointment("linh", a["id"])
        self.assertEqual(len(db.appointments("mina")), 1)
        db.cancel_appointment("yuki", a["id"])
        self.assertEqual((db.appointments("mina"), self.inbox("mina")[0]["status"], self.inbox("mina")[0]["by_me"]), ([], "cancelled", False))

    def test_request_rules(self):
        self.assertEqual(self.ask("mina", "yuki", now=self.t), "past")
        self.assertEqual([self.ask("mina", "yuki"), self.ask("mina", "yuki"), self.ask("yuki", "mina")], ["sent", "dup", "dup"])
        self.assertEqual(db.answer_request("yuki", self.inbox("yuki")[0]["id"], False, now=NOW), "declined")
        self.assertEqual(self.ask("mina", "yuki", self.t + timedelta(hours=1)), "dup")  # 거절한 사람을 다시 조르지 못한다
        self.assertEqual(self.ask("yuki", "mina"), "sent")
        for i in range(db.MAX_PENDING + 1):
            self.join(f"s{i}", "jp")
        self.assertEqual([self.ask("mina", f"s{i}") for i in range(db.MAX_PENDING + 1)], ["sent"] * db.MAX_PENDING + ["limit"])
        self.assertEqual(self.ask("linh", "yuki"), "sent")
        ids = [r["id"] for r in self.inbox("yuki") if not r["sent"] and r["status"] == "pending"]
        db.answer_request("mina", next(r["id"] for r in self.inbox("mina") if not r["sent"]), True, now=NOW)
        self.assertEqual(db.answer_request("yuki", ids[0], True, now=NOW), "conflict")

    def test_block_survives_a_new_profile(self):
        self.ask("mina", "yuki")
        db.answer_request("yuki", self.inbox("yuki")[0]["id"], True, now=NOW)
        db.block("mina", self.pub("yuki"))
        self.assertEqual((self.names("mina"), self.names("yuki"), db.appointments("yuki")), (["Linh"], ["Linh", ], []))
        db.delete_profile("yuki")
        self.assertTrue(self.join("again", "jp", "Yuki+2@x.ac.kr"))
        self.assertEqual((self.names("mina"), self.names("linh")), (["Linh"], ["Again", "Mina"]))

    def test_three_reports_stop_matching(self):
        self.join("aoi", "jp")
        target = self.pub("yuki")
        self.assertEqual([db.block(s, target, "rude") for s in ("mina", "mina", "linh")], [1, 1, 2])
        self.assertTrue(db.account("yuki")["listed"])
        self.assertEqual(db.block("aoi", target, "spam"), 3)
        self.assertEqual((db.account("yuki")["listed"], db.set_listed("yuki", True)), (False, False))
        db.delete_profile("yuki")
        self.assertFalse(self.join("again", "jp", "yuki@x.ac.kr"))

    def test_one_profile_per_mail(self):
        self.assertTrue(self.join("mina2", "kr", "mina@x.ac.kr"))
        self.assertEqual((db.account("mina")["listed"], self.names("linh")), (False, ["Mina2", "Yuki"]))

    def test_leaving_cancels_for_the_partner(self):
        self.ask("mina", "yuki")
        db.answer_request("yuki", self.inbox("yuki")[0]["id"], True, now=NOW)
        db.delete_profile("mina")
        r = self.inbox("yuki")[0]
        self.assertEqual((db.appointments("yuki"), r["status"], r["who"]), ([], "cancelled", None))

    def test_mail_address_is_not_stored(self):
        self.assertNotIn(b"mina@x.ac.kr", stored())

    @unittest.skipIf(REMOTE, "SQLite only")
    def test_old_database_is_upgraded(self):
        import sqlite3
        db.DB_PATH = Path(self.dir.name) / "old.db"
        con = sqlite3.connect(db.DB_PATH)
        con.execute("CREATE TABLE profiles (nick TEXT PRIMARY KEY, salt BLOB NOT NULL, pin BLOB NOT NULL, sid TEXT NOT NULL UNIQUE, data TEXT NOT NULL, fails INTEGER NOT NULL DEFAULT 0, locked_until REAL NOT NULL DEFAULT 0, used REAL NOT NULL)")
        con.execute("INSERT INTO profiles (nick, salt, pin, sid, data, used) VALUES ('a', x'00', x'00', 'a', '{}', 0)")
        con.execute("CREATE TABLE appointments (id INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT NOT NULL, partner_id TEXT NOT NULL, start_utc TEXT NOT NULL, UNIQUE (sid, start_utc))")
        con.execute("INSERT INTO appointments (sid, partner_id, start_utc) VALUES ('a', 'yuki', ?)", (NOW.isoformat(),))
        con.commit()
        con.close()
        db.init()
        db.init()
        self.assertIsNone(db.appointments("a")[0]["peer"])
        self.assertEqual(db.account("a"), {"mail": False, "listed": False, "stopped": False})


MESSAGE = {"translation": "はじめまして。", "corrected": "", "why": ""}
REVIEW = {
    "summary": "전공을 이야기했어요.",
    "mistakes": [{"original": "私は学生だです。", "corrected": "私は学生です。", "why": "<b>です</b>만 써요."}],
    "sounds": [{"heard": "びよういん", "likely": "びょういん", "tip": "짧게 말해요."}],
    "phrases": [{"phrase": "専攻は何ですか？", "meaning": "전공이 뭐예요?"}],
}


@contextmanager
def fake_claude(reply, stop="end_turn", status=200):
    """Claude API와 같은 형식으로 답하는 가짜 서버. 실제 AI는 부르지 않는다."""
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append({"path": self.path, "headers": dict(self.headers), "body": body})
            out = {"type": "error", "error": {"type": "authentication_error", "message": "no"}} if status != 200 else {
                "id": "msg_1", "type": "message", "role": "assistant", "model": body["model"], "stop_reason": stop, "stop_sequence": None,
                "usage": {"input_tokens": 1, "output_tokens": 1},
                "content": [{"type": "thinking", "thinking": "", "signature": "x"}, {"type": "text", "text": json.dumps(MESSAGE if body["output_config"]["format"]["schema"] == ai.MESSAGE and "translation" not in reply else reply)}],
            }
            data = json.dumps(out).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield {"api_key": "test-key", "base_url": f"http://127.0.0.1:{server.server_port}"}, seen
    finally:
        server.shutdown()
        server.server_close()


class AiHelp(unittest.TestCase):
    def setUp(self):
        self.dir, self.old = tempfile.TemporaryDirectory(), db.DB_PATH
        db.DB_PATH = Path(self.dir.name) / "t.db"
        start()
        db.add_appointment("me", "yuki", NOW)
        self.appt = db.appointments("me")[0]["id"]

    def tearDown(self):
        db.DB_PATH = self.old
        self.dir.cleanup()

    def message(self, conf, text="안녕하세요"):
        i = db.add_message(self.appt, "host", "Mina", text)
        ai.help_message(conf, i, text, "ko", "ja")
        return next(m["ai"] for m in db.messages(self.appt) if m["id"] == i)

    def test_request(self):
        with fake_claude(MESSAGE) as (conf, seen):
            self.assertEqual(self.message(conf), {"state": "ok", "to": "ja", **MESSAGE})
        body = seen[0]["body"]
        self.assertEqual((body["model"], body["fallbacks"], body["output_config"]["effort"]), (ai.MODEL, "default", "low"))
        self.assertEqual(body["output_config"]["format"]["schema"], ai.MESSAGE)
        self.assertEqual(json.loads(body["messages"][0]["content"])["reader_language"], "Japanese")
        self.assertNotIn("Mina", json.dumps(body))  # 이름은 보내지 않는다

    def test_same_text_is_not_a_correction(self):
        with fake_claude({**MESSAGE, "corrected": "안녕하세요", "why": "x"}) as (conf, _):
            self.assertEqual((self.message(conf)["corrected"], self.message(conf)["why"]), ("", ""))

    def test_failures_keep_the_chat(self):
        for kw in ({"status": 401}, {"stop": "refusal"}, {"stop": "max_tokens"}, {"stop": "schema_enforcement_failed"}):
            with self.subTest(kw), fake_claude(MESSAGE, **kw) as (conf, _):
                self.assertEqual(self.message(conf)["state"], "fail")
        self.assertEqual(self.message({"api_key": "k", "base_url": "http://127.0.0.1:9"})["state"], "fail")

    def test_daily_limit(self):
        with fake_claude(MESSAGE) as (conf, seen):
            states = [self.message({**conf, "daily_limit": 2})["state"] for _ in range(3)]
        self.assertEqual((states, len(seen)), (["ok", "ok", "fail"], 2))
        self.assertTrue(db.count_ai(2, now=clock.time() + 2 * 86400))  # 다음 날에는 다시 쓸 수 있다

    def test_records_are_deleted(self):
        db.set_member(self.appt, "host", "ko", True)
        db.put_review(self.appt, "host", 1, "ko", REVIEW)
        db.cancel_appointment("me", self.appt)
        self.assertEqual((db.members(self.appt), db.get_review(self.appt, "host")), ({}, None))


class RoomRace(unittest.TestCase):
    def test_cancelled_while_guest_enters(self):
        """방을 읽는 사이에 약속이 취소돼도 오류 없이 '없는 방'으로 답한다."""
        class Vanishing:
            def __init__(self):
                self.reads = 0

            def __enter__(self):
                return self

            def __exit__(self, *error):
                return False

            def close(self):
                pass

            def execute(self, sql, args=()):
                return self

            def fetchone(self):
                self.reads += 1
                return {"id": 1, "sid": "h", "peer": None, "guest": None, "guest_seen": 0, "start_utc": "2027-01-01T00:00:00+00:00"} if self.reads == 1 else None

        with patch("db._connect", Vanishing):
            self.assertEqual(db.enter_room("token", "g"), (None, None))


class Database(unittest.TestCase):
    """연결 정보 다루기. 실제 서버 없이 확인한다."""

    def store(self, url, **kw):
        import pg

        with patch("pg.ConnectionPool") as pool:
            return pg.Store(url, **kw), pool.call_args[1]["kwargs"]

    def test_supabase_address(self):
        url = "postgresql://postgres.abc:[YOUR-PASSWORD]@aws-1-us-east-1.pooler.supabase.com:6543/postgres"
        store, kw = self.store(url, password="p@ss/w#rd")
        self.assertEqual((kw["password"], kw["user"], kw["port"], kw["sslmode"], kw["prepare_threshold"]), ("p@ss/w#rd", "postgres.abc", "6543", "require", None))
        self.assertEqual(store.region(), "us-east-1")
        self.assertEqual(self.store(url + "?sslmode=disable", password="x")[1]["sslmode"], "require")
        self.assertEqual(self.store(url + "?sslmode=verify-full", password="x")[1]["sslmode"], "verify-full")
        with self.assertRaises(ValueError):
            self.store(url, schema="a; drop")

    def test_sql_is_translated(self):
        import pg

        self.assertEqual(pg.translate("SELECT * FROM messages WHERE appt=?", "g"), "SELECT * FROM g.messages WHERE appt=%s")
        self.assertIn("at DOUBLE PRECISION", pg.translate("CREATE TABLE IF NOT EXISTS blocks (at REAL NOT NULL)", "g"))

    def test_no_silent_fallback(self):
        """주소가 틀리면 SQLite로 넘어가지 않고 안내만 보인다."""
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=20)
        app.secrets["database"] = {"url": "postgresql://u:hidden@127.0.0.1:9/x?connect_timeout=1"}
        try:
            with patch("db.init", side_effect=OSError("u:hidden")):
                app.run()
            self.assertEqual([e.value for e in app.error], [i18n.TEXT["db_down"]["ko"]])
            self.assertFalse(app.button)
        finally:
            db.use(REMOTE, schema=SPACE)


class Calendar(unittest.TestCase):
    def test_event(self):
        text = ics.event("u", NOW, timedelta(minutes=30), "가" * 60, "a,b;c\nd", "https://x/?a=1", now=NOW).decode()
        self.assertTrue(all(len(x.encode()) <= 75 for x in text.split("\r\n")))
        flat = text.replace("\r\n ", "").split("\r\n")
        for want in ("DTSTART:20261228T030000Z", "DTEND:20261228T033000Z", "TRIGGER:-PT5M", "SUMMARY:" + "가" * 60, "DESCRIPTION:a\\,b\\;c\\nd"):
            self.assertIn(want, flat)


class Mail(unittest.TestCase):
    def test_school_addresses(self):
        for ok in ("a@snu.ac.kr", "a@mail.example.edu", "a@example.edu.vn", "a.b@example.ac.jp"):
            self.assertTrue(mail.is_school(ok), ok)
        for bad in ("a@gmail.com", "a@naver.com", "a@snu.ac.kr.evil.com", "a@ac.kr", "a@fakeedu", "a@x.ac", "a@x.edu\nBcc: b@x.edu", "@x.edu", ""):
            self.assertFalse(mail.is_school(bad), bad)

    def test_code(self):
        k = mail.new_ticket(now=1000)
        self.assertRegex(k["code"], r"^\d{6}$")
        self.assertEqual(mail.check(dict(k), k["code"], now=1000 + 601), "expired")
        self.assertEqual(mail.check(dict(k), k["code"], now=1100), "ok")
        self.assertEqual([mail.check(k, "없음", now=1100) for _ in range(5)], ["wrong"] * 4 + ["expired"])
        self.assertEqual(mail.check(k, k["code"], now=1100), "expired")  # 5번 틀리면 맞는 번호도 막는다

    def test_limit(self):
        m = mail.Limiter(per_day=5)
        self.assertEqual([m.allow("a", now=s) for s in (1000, 1030, 1070, 1140, 1210)], [True, False, True, True, False])
        self.assertEqual([m.allow(x, now=1300) for x in "bcd"], [True, True, False])


class Screens(unittest.TestCase):
    """화면 전체 흐름: 언어 변경, 입력 검사, 약속 확정·중복·취소."""

    def setUp(self):
        import streamlit as st
        from streamlit.testing.v1 import AppTest
        from streamlit.testing.v1.element_tree import ButtonGroup
        # Streamlit 1.50의 테스트 도구는 단일 선택 pills 값을 글자 목록으로 잘못 읽는다. 목록으로 감싸 준다.
        ButtonGroup.indices = property(lambda b: [
            b.options.index(b.format_func(v)) for v in (b.value if isinstance(b.value, list) else [b.value] if b.value is not None else [])
        ])
        self.dir, self.old = tempfile.TemporaryDirectory(), db.DB_PATH
        db.DB_PATH = Path(self.dir.name) / "t.db"
        start()
        st.cache_resource.clear()
        self.app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=20).run()

    def tearDown(self):
        db.DB_PATH = self.old
        self.dir.cleanup()

    def click(self, key):
        self.app.button(key=key).click().run()
        self.assertFalse(self.app.exception)

    def test_booking_flow(self):
        for expected in ("appts", "book"):  # 두 번째는 같은 시각이라 막혀야 한다
            self.click("nav_home")
            self.click("book_yuki")
            self.click("confirm")
            self.assertEqual(self.app.session_state["page"], expected)
        self.assertEqual(self.app.session_state["flash"], "conflict")
        self.click("nav_appts")
        cancel = [b for b in self.app.button if (b.key or "").startswith("cancel_")]
        self.assertEqual(len(cancel), 1)
        self.click(cancel[0].key)
        self.assertEqual(db.appointments(self.app.session_state["sid"]), [])

    def test_language_keeps_profile(self):
        self.app.session_state["p_interests"] = ["game", "sports"]
        self.app.run()
        for lang in ("en", "ja", "zh"):
            self.app.selectbox(key="lang").select(lang).run()
            self.assertFalse(self.app.exception)
            self.assertEqual(self.app.session_state["p_interests"], ["game", "sports"])
            self.assertEqual(self.app.session_state["p_school"], i18n.TEXT["school_sample"][lang])
            for page in ("cards", "appts", "match", "home"):
                self.click(f"nav_{page}")
                for b in self.app.button:
                    self.assertIsNone(re.search("[가-힣]", b.label), b.label)
            self.assertEqual(self.app.session_state["p_interests"], ["game", "sports"])

    def test_demo_verification(self):
        with patch("streamlit.secrets", {}):
            self.app.run()
            self.app.text_input(key="v_email").set_value("a@gmail.com")
            self.click("do_verify")
            self.assertFalse(self.app.session_state["verified"])
            self.app.text_input(key="v_email").set_value("a@example.ac.kr")
            self.click("do_verify")
            self.assertEqual(self.app.session_state["verified"], "demo")

    def test_mail_verification(self):
        cfg = {"smtp": {"host": "h", "user": "u@example.com", "password": "p"}}
        with patch("streamlit.secrets", cfg), patch("mail.send") as send:
            self.app.run()
            self.app.text_input(key="v_email").set_value(" A@Example.ac.kr ")
            self.click("do_verify")
            self.assertEqual(send.call_args[0][1], "a@example.ac.kr")
            code = self.app.session_state["v_ticket"]["code"]
            self.assertIn(code, send.call_args[0][3])
            self.app.text_input(key="v_code").set_value("x")
            self.click("do_check")
            self.assertFalse(self.app.session_state["verified"])
            self.app.text_input(key="v_code").set_value(code)
            self.click("do_check")
            self.assertEqual(self.app.session_state["verified"], "mail")
            self.assertNotIn("v_ticket", self.app.session_state)

    def test_student_matching(self):
        """메일 인증 -> 저장 -> 참여 -> 신청 -> 수락 -> 방 -> 신고까지 두 사람의 화면으로 확인한다."""
        from streamlit.testing.v1 import AppTest
        cfg = {"host": "h", "user": "u@example.com", "password": "p"}
        apps = [self.app, AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=20)]

        def press(app, key):
            app.button(key=key).click().run()
            self.assertFalse(app.exception)

        with patch("mail.send") as send:
            for app, nick, country, start in ((apps[0], "Mina", "kr", 14), (apps[1], "Yuki", "vn", 12)):
                app.secrets["smtp"] = cfg
                app.run()
                app.session_state["p_school"] = "<b>School</b>"
                app.selectbox(key="p_country").set_value(country)
                app.session_state["p_start"], app.session_state["p_end"] = time(start), time(start + 1)
                app.text_input(key="v_email").set_value(f"{nick}@example.ac.kr".lower())
                press(app, "do_verify")
                app.text_input(key="v_code").set_value(app.session_state["v_ticket"]["code"])
                press(app, "do_check")
                app.text_input(key="a_nick").set_value(nick)
                app.text_input(key="a_pin").set_value("123456")
                app.text_input(key="a_pin2").set_value("123456")
                app.checkbox(key="a_ok").set_value(True)
                press(app, "do_signup")
                press(app, "match_go")
                self.assertEqual((app.session_state["m_msg"], app.session_state["live"]), ("consent_need", False))
                app.checkbox(key="m_ok").set_value(True)
                press(app, "match_go")
                self.assertTrue(app.session_state["live"])
            mina, yuki = apps
            press(mina, "find")
            pub = db.student(yuki.session_state["sid"])["id"]
            self.assertEqual([r["partner_id"] for r in mina.session_state["results"]], [pub])
            page = self.page(mina)
            self.assertIn("&lt;b&gt;School&lt;/b&gt;", page)
            self.assertNotIn("<b>School</b>", page)
            self.assertIn("example.ac.kr", page)
            press(mina, f"book_{pub}")
            press(mina, "confirm")
            self.assertEqual(mina.session_state["flash"], "req_sent")
            yuki.run()
            press(yuki, "req_open")
            press(yuki, next(b.key for b in yuki.button if b.key.startswith("yes_")))
            self.assertEqual(yuki.session_state["flash"], "booked")
            a = db.appointments(yuki.session_state["sid"])[0]
            for app in apps:
                press(app, "nav_appts")
                press(app, f"open_{a['id']}")
                self.assertNotIn("new_link", [b.key for b in app.button])
                press(app, "join")
            self.assertEqual([m["name"] for m in db.messages(a["id"])], ["Mina", "Yuki"])
            sent = send.call_count
            mine = db.student(mina.session_state["sid"])["id"]
            press(yuki, f"report_room_{mine}")  # 이유를 고르지 않으면 보내지 않는다
            self.assertEqual(send.call_count, sent)
            yuki.radio(key=f"why_room_{mine}").set_value("rude")
            press(yuki, f"report_room_{mine}")
            self.assertEqual((send.call_args[0][1], yuki.session_state["flash"]), ("u@example.com", "reported"))
            self.assertEqual((db.appointments(mina.session_state["sid"]), yuki.session_state["results"]), ([], []))
            mina.run()
            self.assertFalse(mina.exception)
            # 로그아웃하면 실제 학생은 보이지 않는다.
            press(mina, "nav_home")
            press(mina, "do_logout")
            self.assertFalse(mina.session_state["live"])
            mina.text_input(key="l_nick").set_value("mina")
            mina.text_input(key="l_pin").set_value("123456")
            press(mina, "do_login")
            self.assertEqual((mina.session_state["live"], mina.session_state["verified"]), (True, "mail"))

    def test_no_real_students_without_mail(self):
        self.assertIn(i18n.TEXT["match_off"]["ko"], [c.value for c in self.app.caption])

    def test_mail_failure(self):
        cfg = {"smtp": {"host": "h", "user": "u@example.com", "password": "p"}}
        with patch("streamlit.secrets", cfg), patch("mail.send", side_effect=OSError):
            self.app.run()
            self.app.text_input(key="v_email").set_value("a@example.ac.kr")
            self.click("do_verify")
            self.assertEqual(self.app.session_state["v_msg"], "verify_fail")
            self.assertNotIn("v_ticket", self.app.session_state)

    def test_pin_profile(self):
        def sign_up(nick, pin, pin2=None, ok=True):
            self.app.text_input(key="a_nick").set_value(nick)
            self.app.text_input(key="a_pin").set_value(pin)
            self.app.text_input(key="a_pin2").set_value(pin2 or pin)
            self.app.checkbox(key="a_ok").set_value(ok)
            self.click("do_signup")

        S = self.app.session_state
        S["p_interests"] = ["game"]
        self.app.run()
        for args, msg in ((("a", "123456"), "nick_bad"), (("mina", "1234"), "pin_bad"), (("mina", "123456", "654321"), "pin_diff"), (("mina", "123456", None, False), "consent_need")):
            sign_up(*args)
            self.assertEqual(S["acct_msg"], msg)
        sign_up("Mina", "123456")
        self.assertEqual(S["nick"], "Mina")
        sid = S["sid"]
        self.click("do_logout")
        self.assertNotIn("nick", S)
        self.assertNotEqual(S["sid"], sid)
        self.assertEqual(S["p_interests"], ["kpop", "data"])
        sign_up("mina", "111111")
        self.assertEqual(S["acct_msg"], "nick_taken")
        for pin, msg in (("000000", "login_wrong"), ("123456", None)):
            self.app.text_input(key="l_nick").set_value("mina")
            self.app.text_input(key="l_pin").set_value(pin)
            self.click("do_login")
            self.assertEqual(S["login_msg"], msg)
        self.assertEqual((S["sid"], S["p_interests"], S["p_start"]), (sid, ["game"], time(14)))
        self.click("do_delete")
        self.assertEqual(db.login("mina", "123456")[0], "wrong")

    def test_video_choice(self):
        self.click("book_yuki")
        self.app.radio(key="mode").set_value("video").run()
        self.assertEqual([i.value for i in self.app.info], [i18n.TEXT["wifi"]["ko"]])
        self.click("confirm")
        self.assertEqual(db.appointments(self.app.session_state["sid"])[0]["mode"], "video")

    def test_chat_room(self):
        from streamlit.testing.v1 import AppTest
        self.click("book_yuki")
        self.click("confirm")
        a = db.appointments(self.app.session_state["sid"])[0]
        self.click(f"open_{a['id']}")
        self.app.text_input(key="r_name").set_value("Mina")
        self.click("join")
        friend = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=20)
        friend.query_params["room"] = a["room"]
        friend.run()
        friend.text_input(key="r_name").set_value("<b>Friend</b>")
        friend.button(key="join").click().run()
        friend.chat_input(key="r_text").set_value("<img src=x>").run()
        self.assertFalse(friend.exception)
        self.app.run()
        page = "".join(h.proto.body for h in self.app.get("html"))
        self.assertIn("&lt;img src=x&gt;", page)
        self.assertNotIn("<img src=x>", page)
        self.assertNotIn("<b>Friend</b>", page)

    def page(self, app):
        return "".join(h.proto.body for h in app.get("html"))

    def pair(self, conf, mina=True, friend=True, book=lambda: None):
        """Mina(한국어)와 친구(일본어)가 같은 방에 들어온 상태."""
        from streamlit.testing.v1 import AppTest
        self.app.secrets["ai"] = conf
        self.click("book_yuki")
        book()
        self.click("confirm")
        a = db.appointments(self.app.session_state["sid"])[0]
        self.click(f"open_{a['id']}")
        other = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=20)
        other.secrets["ai"] = conf
        other.query_params["room"] = a["room"]
        other.run()
        for app, name, lang, agree in ((self.app, "Mina", "ko", mina), (other, "Friend", "ja", friend)):
            app.text_input(key="r_name").set_value(name)
            app.selectbox(key="r_lang").set_value(lang)
            app.checkbox(key="r_ai").set_value(agree)
            app.button(key="join").click().run()
            self.assertFalse(app.exception)
        return a, other

    def settle(self, a):
        for _ in range(100):
            if not any((m["ai"] or {}).get("state") == "wait" for m in db.messages(a["id"])):
                return
            clock.sleep(.05)
        self.fail("ai help did not finish")

    def test_translation_and_correction(self):
        reply = {"translation": "はじめまして。<i>", "corrected": "私は学生です。", "why": "설명"}
        with fake_claude(reply) as (conf, seen):
            a, other = self.pair(conf)
            self.app.chat_input(key="r_text").set_value("안녕하세요").run()
            self.settle(a)
            mine, theirs = self.page(self.app.run()), self.page(other.run())
            self.assertIn("はじめまして。&lt;i&gt;", theirs)
            self.assertIn("안녕하세요", theirs)
            self.assertIn("私は学生です。", mine)
            self.assertNotIn("私は学生です。", theirs)  # 교정은 쓴 사람에게만 보인다
            self.app.chat_input(key="r_text").set_value("👋").run()
            self.assertEqual(len(seen), 1)

    def test_no_consent_no_call(self):
        with fake_claude(REVIEW) as (conf, seen):
            a, other = self.pair(conf, mina=False)
            self.app.chat_input(key="r_text").set_value("비밀").run()
            other.chat_input(key="r_text").set_value("こんにちは").run()
            self.settle(a)
            self.click("review")
            other.button(key="review").click().run()
            self.assertFalse(other.exception)
        self.assertEqual(len(seen), 2)  # 친구의 글 하나와 친구의 복습
        self.assertNotIn("비밀", json.dumps(seen, ensure_ascii=False) + json.dumps([json.loads(x["body"]["messages"][0]["content"]) for x in seen], ensure_ascii=False))

    def test_review(self):
        with fake_claude(REVIEW) as (conf, seen):
            a, other = self.pair(conf)
            db.add_message(a["id"], "host", "Mina", "私は学生だです。", spoken=True)
            self.click("review")
            self.app.run()
            self.assertEqual(len(seen), 1)  # 다시 열어도 새로 만들지 않는다
            page = self.page(self.app)
            for text in ("전공을 이야기했어요.", "私は学生だです。", "びょういん", "専攻は何ですか？", "&lt;b&gt;です"):
                self.assertIn(text, page)
            box = next(x for x in self.app.text_input if x.key.startswith("fix_"))
            box.set_value("私は学生だ").run()
            self.assertTrue(self.app.warning)
            next(x for x in self.app.text_input if x.key.startswith("fix_")).set_value("私は 学生です").run()
            self.assertTrue(self.app.success)
            db.add_message(a["id"], "guest", "Friend", "またね")
            self.app.run()
            self.click("rev_more")
            self.assertEqual(len(seen), 2)

    def test_review_failure(self):
        with fake_claude(REVIEW, status=401) as (conf, _):
            a, _other = self.pair(conf)
            db.add_message(a["id"], "host", "Mina", "안녕")
            self.click("review")
            self.assertTrue(self.app.error)
            self.assertIsNotNone(self.app.button(key="rev_retry"))

    def test_reminder(self):
        sid = self.app.session_state["sid"]
        now = datetime.now(timezone.utc)
        db.add_appointment(sid, "yuki", now + timedelta(minutes=4, seconds=30))
        db.add_appointment(sid, "linh", now + timedelta(minutes=50))
        self.app.run()
        self.assertFalse(self.app.exception)
        shown = [b.key for b in self.app.button if (b.key or "").startswith("soonbtn_")]
        self.assertEqual(shown, [f"soonbtn_{db.appointments(sid)[0]['id']}"])
        self.assertIn(i18n.TEXT["soon"]["ko"].format(n=5), "".join(h.proto.body for h in self.app.get("html")))

    def test_bad_input(self):
        self.app.session_state["p_end"] = time(13)
        self.app.session_state["p_days"] = []
        self.app.session_state["p_school"] = " "
        self.app.run()
        self.click("find")
        self.assertEqual(self.app.session_state["errors"], ["err_school", "err_days", "err_time"])


if __name__ == "__main__":
    unittest.main()
