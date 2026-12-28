from datetime import datetime, timedelta

import pytest

from gonggang import cards
from gonggang.catalog import INTERESTS, LANGUAGES
from gonggang.db import SlotTaken, Store, valid_space
from gonggang.matching import language_fit, recommend
from gonggang.seed import DEMO_PROFILE, MON, TUE, slot
from gonggang.timeslots import UTC, meeting_starts, to_utc_intervals

NOW = datetime(2026, 12, 28, 0, 0, tzinfo=UTC)  # 월요일 09:00 KST
SEOUL, TOKYO, NEW_YORK = "Asia/Seoul", "Asia/Tokyo", "America/New_York"


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "t.db")


@pytest.fixture
def me(store):
    student_id = store.save_student(DEMO_PROFILE)
    return next(s for s in store.students() if s["id"] == student_id)


def test_demo_scenario_from_proposal(store, me):
    matches, excluded = recommend(me, store.students(), NOW)
    assert [m.student["nickname"] for m in matches] == ["Haru", "Linh", "Wei"]
    assert [round(m.score * 100) for m in matches] == [87, 70, 57]
    assert matches[0].starts[0] == datetime(2026, 12, 29, 5, 0, tzinfo=UTC)  # 화 14:00 KST
    assert matches[1].starts[0] == datetime(2026, 12, 31, 5, 0, tzinfo=UTC)  # 목 12:00 베트남
    assert excluded == 2  # Sora, Alex


def test_only_partner_universities_are_recommended(store, me):
    haru = next(s for s in store.students() if s["nickname"] == "Haru")
    matches, _ = recommend(haru, store.students(), NOW)
    assert {m.student["university"] for m in matches} == {"K"}


def test_less_than_30_minutes_is_not_a_match():
    a, b = [slot(TUE, "14:00", "15:00")], [slot(TUE, "14:45", "16:00")]
    assert meeting_starts(a, SEOUL, b, TOKYO, NOW) == []


def test_adjacent_slots_are_merged():
    split = [slot(TUE, "14:00", "14:30"), slot(TUE, "14:30", "15:00")]
    other = [slot(TUE, "14:15", "14:45")]
    assert len(meeting_starts(split, SEOUL, other, TOKYO, NOW)) == 2  # 2주 동안 두 번


def test_overlap_across_date_line_and_midnight():
    korea = [slot(TUE, "10:00", "11:00")]
    us = [slot(MON, "20:30", "24:00")]  # 월 20:30 EST = 화 10:30 KST
    assert meeting_starts(korea, SEOUL, us, NEW_YORK, NOW)[0] == datetime(2026, 12, 29, 1, 30, tzinfo=UTC)


def test_daylight_saving_changes_utc_time():
    # 미국 서머타임은 2027-03-14에 시작한다.
    now = datetime(2027, 3, 7, tzinfo=UTC)
    hours = [s.hour for s, _ in to_utc_intervals([slot(TUE, "09:00", "10:00")], NEW_YORK, now) if s > now]
    assert hours[:2] == [14, 13]


def test_past_and_busy_times_are_hidden():
    s = [slot(TUE, "14:00", "15:00")]
    now = datetime(2026, 12, 29, 5, 10, tzinfo=UTC)  # 화 14:10 KST
    starts = meeting_starts(s, SEOUL, s, TOKYO, now)
    assert starts[0] == datetime(2026, 12, 29, 5, 30, tzinfo=UTC)
    assert starts[0] not in meeting_starts(s, SEOUL, s, TOKYO, now, busy=[starts[0]])


def test_language_fit_uses_weaker_speaker():
    assert language_fit({"ko": 4, "en": 1}, {"en": 4, "ko": 2}) == (2 / 3, "ko")
    assert language_fit({"ko": 4}, {"vi": 4}) == (0.0, None)


def test_double_booking_is_rejected_and_cancel_frees_time(store, me):
    by_name = {s["nickname"]: s["id"] for s in store.students()}
    start = NOW + timedelta(days=1)
    meeting = store.book(me["id"], by_name["Haru"], start)
    with pytest.raises(SlotTaken):
        store.book(me["id"], by_name["Wei"], start + timedelta(minutes=15))
    store.cancel(meeting)
    store.book(me["id"], by_name["Wei"], start)


def test_data_survives_reopen_and_reset_clears_it(store, me):
    again = Store(store.path)
    assert len(again.students()) == len(store.students())
    again.reset()
    assert all(s["is_sample"] for s in again.students())


def test_space_id_cannot_be_a_path():
    assert valid_space("a" * 32)
    assert not valid_space("../../etc/passwd")
    assert not valid_space(None)


def test_every_card_has_every_language():
    assert set(cards.TOPICS) == set(INTERESTS)
    for entry in list(cards.TOPICS.values()) + cards.PHRASES:
        assert set(entry) == set(LANGUAGES)
