"""실행: python -m unittest -v"""
import re
import tempfile
import unittest
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

import db
import i18n
import mail
from matching import overlap_slots, recommend, to_utc_ranges

NOW = datetime(2026, 12, 28, 3, 0, tzinfo=timezone.utc)  # 월요일 12:00 KST
PARTNERS = [dict(zip(db.FIELDS, p)) for p in db.PARTNERS]
ME = {"interests": ["kpop", "data"], "days": [1, 3], "start": time(14), "end": time(14, 30), "level": "intermediate"}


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
        for table in (i18n.TEXT, i18n.INTERESTS, i18n.LEVEL_TEXT, i18n.COUNTRIES, i18n.CITIES, i18n.PHRASE_LANGS, i18n.CARDS):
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

    def test_cards_have_every_phrase(self):
        for c in i18n.CARDS:
            self.assertEqual(set(c["p"]), set(i18n.PHRASE_LANGS))


class Storage(unittest.TestCase):
    def test_appointments(self):
        old = db.DB_PATH
        with tempfile.TemporaryDirectory() as d:
            db.DB_PATH = Path(d) / "t.db"
            try:
                db.init()
                self.assertTrue(db.add_appointment("a", "yuki", NOW))
                self.assertFalse(db.add_appointment("a", "yuen", NOW))
                self.assertFalse(db.add_appointment("a", "yuen", NOW + timedelta(minutes=20)))  # 일부만 겹침
                self.assertTrue(db.add_appointment("b", "yuki", NOW))
                self.assertEqual(db.appointments("a")[0]["start"], NOW)
                db.cancel_appointment("b", db.appointments("a")[0]["id"])
                self.assertEqual(len(db.appointments("a")), 1)
            finally:
                db.DB_PATH = old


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

    def test_mail_failure(self):
        cfg = {"smtp": {"host": "h", "user": "u@example.com", "password": "p"}}
        with patch("streamlit.secrets", cfg), patch("mail.send", side_effect=OSError):
            self.app.run()
            self.app.text_input(key="v_email").set_value("a@example.ac.kr")
            self.click("do_verify")
            self.assertEqual(self.app.session_state["v_msg"], "verify_fail")
            self.assertNotIn("v_ticket", self.app.session_state)

    def test_bad_input(self):
        self.app.session_state["p_end"] = time(13)
        self.app.session_state["p_days"] = []
        self.app.session_state["p_school"] = " "
        self.app.run()
        self.click("find")
        self.assertEqual(self.app.session_state["errors"], ["err_school", "err_days", "err_time"])


if __name__ == "__main__":
    unittest.main()
