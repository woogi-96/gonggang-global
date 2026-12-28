"""GongGang Global 화면. 실행: streamlit run app.py"""
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st

from gonggang import cards
from gonggang.catalog import INTERESTS, LANGUAGES, LEVELS, UNIVERSITIES
from gonggang.db import DATA_DIR, SlotTaken, Store, remove_old_files, valid_space
from gonggang.matching import recommend
from gonggang.seed import DEMO_PROFILE
from gonggang.timeslots import MEETING, UTC

TEXT = {
    "tagline": ("자매대학 학생과 공강 30분, 바로 약속 잡기",
                "Turn a free 30 minutes into a chat with a partner-university student"),
    "demo_note": ("시연용 서비스입니다. 모든 인물과 대학은 가상이며, 협약 관계도 예시입니다. 실제 개인정보를 입력하지 마세요.",
                  "Demo only. All people, universities and partnerships are fictional. Please do not enter real personal data."),
    "profile": ("① 프로필", "① Profile"),
    "match": ("② 추천", "② Matches"),
    "meetings": ("③ 내 약속", "③ My meetings"),
    "viewer": ("누구의 화면으로 볼까요?", "View as"),
    "viewer_help": ("상대 학생에게 어떻게 보이는지 확인하는 시연용 기능입니다.",
                    "Demo feature: see the service from the other student's side."),
    "me": ("나", "me"),
    "reset": ("처음 상태로 되돌리기", "Reset demo"),
    "fill": ("데모 값 채우기", "Fill with demo profile"),
    "nickname": ("별명 (실명 대신)", "Nickname (not your real name)"),
    "university": ("학교", "University"),
    "interests": ("관심사", "Interests"),
    "languages": ("대화할 수 있는 언어", "Languages you can speak"),
    "choose": ("골라 주세요", "Choose options"),
    "level": ("수준", "level"),
    "slots": ("매주 가능한 시간 (내 학교 현지 시각)", "Weekly free time (local time at your university)"),
    "day": ("요일", "Day"),
    "start": ("시작", "Start"),
    "end": ("끝", "End"),
    "add": ("시간 추가", "Add time"),
    "remove": ("삭제", "Remove"),
    "no_slots": ("아직 추가한 시간이 없습니다.", "No free time added yet."),
    "bad_range": ("끝 시각은 시작 시각보다 늦어야 합니다.", "End time must be after start time."),
    "save": ("저장하고 추천 보기", "Save and see matches"),
    "missing": ("입력이 필요한 항목: ", "Please fill in: "),
    "verify": ("학교 이메일 인증 (시연용 모의)", "Verify university email (mock)"),
    "verified": ("인증됨 (모의)", "Verified (mock)"),
    "verify_note": ("실제 메일은 보내지 않고, 이메일 주소도 받지 않습니다.",
                    "No email is sent and no address is collected."),
    "need_profile": ("먼저 프로필을 저장해 주세요.", "Please save your profile first."),
    "go_profile": ("프로필 입력하기", "Go to profile"),
    "match_title": ("시간이 맞는 협약대학 학생", "Partner students who are free when you are"),
    "no_match": ("앞으로 2주 안에 30분 이상 겹치는 학생이 없습니다. 가능한 시간을 더 추가해 보세요.",
                 "No one shares a free 30 minutes with you in the next two weeks. Try adding more free time."),
    "excluded": ("시간이 겹치지 않아 제외한 협약대학 학생: {}명", "Partner students left out because no time overlaps: {}"),
    "common": ("공통 관심사", "Shared interests"),
    "none": ("없음", "none"),
    "speak": ("함께 쓸 언어", "Shared language"),
    "no_language": ("없음. 대화 카드를 활용해 보세요.", "none. The conversation cards can help."),
    "score": ("매칭 점수", "Match score"),
    "score_detail": ("관심사 {}% × 0.6 + 언어 {}% × 0.4", "Interests {}% × 0.6 + language {}% × 0.4"),
    "time": ("약속 시간", "Meeting time"),
    "book": ("30분 약속 확정", "Confirm 30-minute meeting"),
    "booked": ("약속을 확정했습니다.", "Your meeting is confirmed."),
    "taken": ("방금 다른 약속이 잡힌 시간입니다. 다른 시간을 골라 주세요.",
              "That time was just taken. Please pick another one."),
    "no_meetings": ("확정된 약속이 없습니다.", "No confirmed meetings yet."),
    "cancel": ("약속 취소", "Cancel meeting"),
    "topics": ("대화 주제 카드", "Conversation topics"),
    "phrases": ("도움 되는 표현", "Handy phrases"),
}


lang = "ko"  # main()이 실행마다 정한다. Streamlit은 방문자별로 이 파일을 따로 실행한다.


def t(key):
    return pick(TEXT[key])


def pick(pair):
    return pair[1 if lang == "en" else 0]


def weekday(index):
    return pick(("월화수목금토일"[index], ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")[index]))


def clock(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def university(student):
    return pick(UNIVERSITIES[student["university"]]["label"])


def local_time(start, student):
    tz = ZoneInfo(UNIVERSITIES[student["university"]]["tz"])
    begin, end = start.astimezone(tz), (start + MEETING).astimezone(tz)
    return f"{begin.month}/{begin.day} ({weekday(begin.weekday())}) {begin:%H:%M}–{end:%H:%M}"


def both_times(start, me, other):
    return f"{me['nickname']} {local_time(start, me)}  ·  {other['nickname']} {local_time(start, other)}"


def open_store():
    """방문자별 저장 공간. 주소의 space 값 덕분에 새로고침해도 이어진다."""
    space = st.query_params.get("space")
    if not valid_space(space):
        space = st.session_state.get("space") or uuid.uuid4().hex
        st.query_params["space"] = space
        remove_old_files()
    st.session_state.space = space
    return Store(DATA_DIR / f"{space}.db")


def go(page):
    st.session_state.page = page


def load_form(profile):
    state = st.session_state
    state.p_nickname = profile["nickname"]
    state.p_university = profile["university"]
    state.p_interests = list(profile["interests"])
    state.p_languages = list(profile["languages"])
    for code, level in profile["languages"].items():
        state[f"p_level_{code}"] = level
    state.slots = [tuple(s) for s in profile["slots"]]


def add_slot():
    state = st.session_state
    new = (state.s_day, state.s_start, state.s_end)
    state.slot_error = new[2] <= new[1]
    if not state.slot_error and new not in state.slots:
        state.slots = sorted(state.slots + [new])


def remove_slot(item):
    st.session_state.slots = [s for s in st.session_state.slots if s != item]


def save_profile(store, mine):
    state = st.session_state
    profile = {
        "nickname": state.p_nickname.strip(), "university": state.p_university,
        "interests": state.p_interests,
        "languages": {code: state[f"p_level_{code}"] for code in state.p_languages},
        "slots": state.slots,
    }
    state.missing = [key for key in ("nickname", "interests", "languages", "slots") if not profile[key]]
    if not state.missing:
        state.viewer = store.save_student(profile, mine["id"] if mine else None)
        go("match")


def book(store, viewer_id, other_id, time_key):
    state = st.session_state
    start = state[time_key]
    try:
        if start <= datetime.now(UTC):
            raise SlotTaken
        store.book(viewer_id, other_id, start)
    except SlotTaken:
        state.taken = True
    else:
        state.booked = True
        go("meetings")


def reset_demo(store):
    store.reset()
    for key in [k for k in st.session_state if k.startswith(("p_", "s_", "time_")) or k in ("slots", "viewer")]:
        del st.session_state[key]
    go("profile")


def profile_page(store, mine):
    state = st.session_state
    if "p_nickname" not in state:
        blank = {"nickname": "", "university": "K", "interests": [], "languages": {}, "slots": []}
        load_form(mine or blank)
    # 화면 언어를 바꿔도 입력값이 남도록 다시 넣어 준다.
    for key in [k for k in state if k.startswith("p_")]:
        state[key] = state[key]

    st.button(t("fill"), on_click=load_form, args=(DEMO_PROFILE,))
    left, right = st.columns(2)
    left.text_input(t("nickname"), key="p_nickname", max_chars=20)
    right.selectbox(t("university"), list(UNIVERSITIES), key="p_university",
                    format_func=lambda c: pick(UNIVERSITIES[c]["label"]))
    st.multiselect(t("interests"), list(INTERESTS), key="p_interests", placeholder=t("choose"),
                   format_func=lambda c: pick(INTERESTS[c]))
    st.multiselect(t("languages"), list(LANGUAGES), key="p_languages", placeholder=t("choose"),
                   format_func=lambda c: pick(LANGUAGES[c]))
    if state.p_languages:
        for column, code in zip(st.columns(len(state.p_languages)), state.p_languages):
            state.setdefault(f"p_level_{code}", 2)
            column.selectbox(f"{pick(LANGUAGES[code])} {t('level')}", list(LEVELS), key=f"p_level_{code}",
                             format_func=lambda n: pick(LEVELS[n]))

    st.markdown(f"**{t('slots')}**")
    day, start, end, add = st.columns(4, vertical_alignment="bottom")
    day.selectbox(t("day"), range(7), key="s_day", format_func=weekday)
    start.selectbox(t("start"), range(0, 1440, 30), key="s_start", index=28, format_func=clock)
    end.selectbox(t("end"), range(30, 1441, 30), key="s_end", index=28, format_func=clock)
    add.button(t("add"), on_click=add_slot, width="stretch")
    if state.pop("slot_error", False):
        st.error(t("bad_range"))
    if not state.slots:
        st.caption(t("no_slots"))
    for item in state.slots:
        label, button = st.columns([3, 1], vertical_alignment="center")
        label.write(f"{weekday(item[0])} {clock(item[1])}–{clock(item[2])}")
        button.button(t("remove"), key=f"s_remove_{item}", on_click=remove_slot, args=(item,), width="stretch")

    st.button(t("save"), type="primary", on_click=save_profile, args=(store, mine))
    missing = state.pop("missing", None)
    if missing:
        st.error(t("missing") + ", ".join(t(key) for key in missing))

    if mine:
        st.divider()
        if mine["verified"]:
            st.success(t("verified"))
        else:
            st.button(t("verify"), on_click=store.verify, args=(mine["id"],))
        st.caption(t("verify_note"))


def match_page(store, viewer, students):
    now = datetime.now(UTC)
    matches, excluded = recommend(viewer, students, now, store.busy())
    st.subheader(t("match_title"))
    if st.session_state.pop("taken", False):
        st.error(t("taken"))
    if not matches:
        st.info(t("no_match"))
    for match in matches:
        other = match.student
        with st.container(border=True):
            info, score = st.columns([3, 1])
            badge = f" · {t('verified')}" if other["verified"] else ""
            info.markdown(f"#### {other['nickname']}")
            info.caption(university(other) + badge)
            common = ", ".join(pick(INTERESTS[i]) for i in match.common_interests) or t("none")
            info.write(f"{t('common')}: **{common}**")
            if match.language:
                code = match.language
                speak = (f"**{pick(LANGUAGES[code])}** ({viewer['nickname']} {pick(LEVELS[viewer['languages'][code]])}"
                         f", {other['nickname']} {pick(LEVELS[other['languages'][code]])})")
            else:
                speak = t("no_language")
            info.write(f"{t('speak')}: {speak}")
            score.metric(t("score"), f"{match.score * 100:.0f}")
            st.caption(t("score_detail").format(f"{match.interest_score * 100:.0f}", f"{match.language_score * 100:.0f}"))
            time_key = f"time_{viewer['id']}_{other['id']}"
            st.selectbox(t("time"), match.starts, key=time_key,
                         format_func=lambda start, o=other: both_times(start, viewer, o))
            st.button(t("book"), key=f"book_{viewer['id']}_{other['id']}", type="primary",
                      on_click=book, args=(store, viewer["id"], other["id"], time_key))
    if excluded:
        st.caption(t("excluded").format(excluded))


def card(entry, codes):
    with st.container(border=True):
        st.markdown(f"**{entry[codes[0]]}**")
        for code in codes[1:]:
            st.caption(f"{pick(LANGUAGES[code])}: {entry[code]}")


def meetings_page(store, viewer, students):
    if st.session_state.pop("booked", False):
        st.success(t("booked"))
    now = datetime.now(UTC)
    upcoming = [m for m in store.meetings(viewer["id"]) if m["start"] + MEETING > now]
    if not upcoming:
        st.info(t("no_meetings"))
        return
    by_id = {s["id"]: s for s in students}
    for meeting in upcoming:
        other = by_id[meeting["student_b"] if meeting["student_a"] == viewer["id"] else meeting["student_a"]]
        with st.container(border=True):
            st.markdown(f"#### {other['nickname']} · {university(other)}")
            for person in (viewer, other):
                st.write(f"{person['nickname']}: **{local_time(meeting['start'], person)}**")
            st.button(t("cancel"), key=f"cancel_{meeting['id']}", on_click=store.cancel, args=(meeting["id"],))
            shared = max(
                (c for c in viewer["languages"] if c in other["languages"]),
                key=lambda c: min(viewer["languages"][c], other["languages"][c]), default=None,
            )
            codes = cards.card_languages(viewer["languages"], other["languages"], shared)
            with st.expander(t("topics"), expanded=meeting is upcoming[0]):
                for interest in cards.pick_topics(viewer["interests"], other["interests"]):
                    st.caption(pick(INTERESTS[interest]))
                    card(cards.TOPICS[interest], codes)
            with st.expander(t("phrases")):
                for phrase in cards.PHRASES:
                    card(phrase, codes)


def main():
    global lang
    st.set_page_config(page_title="GongGang Global", page_icon="🌏", layout="centered")
    state = st.session_state
    state.lang = state.get("lang") or ("en" if st.query_params.get("lang") == "en" else "ko")
    lang = state.lang
    state.page = state.get("page") or "profile"
    store = open_store()
    students = store.students()
    by_id = {s["id"]: s for s in students}
    mine = next((s for s in students if not s["is_sample"]), None)

    with st.sidebar:
        st.radio("Language", ["ko", "en"], key="lang", horizontal=True,
                 format_func={"ko": "한국어", "en": "English"}.get)
        wanted = state.get("viewer")
        if wanted not in by_id:
            wanted = mine["id"] if mine else None
        viewer = None
        if mine:
            state.viewer = wanted
            order = [mine["id"]] + [i for i in by_id if i != mine["id"]]
            st.selectbox(t("viewer"), order, key="viewer", help=t("viewer_help"),
                         format_func=lambda i: f"{by_id[i]['nickname']} ({t('me') if i == mine['id'] else university(by_id[i])})")
            viewer = by_id[state.viewer]
        st.button(t("reset"), on_click=reset_demo, args=(store,))

    st.title("GongGang Global")
    st.write(t("tagline"))
    st.warning(t("demo_note"))
    st.radio("Step", ["profile", "match", "meetings"], key="page", horizontal=True, format_func=t,
             label_visibility="collapsed")

    if state.page == "profile":
        profile_page(store, mine)
    elif viewer is None:
        st.info(t("need_profile"))
        st.button(t("go_profile"), on_click=go, args=("profile",))
    elif state.page == "match":
        match_page(store, viewer, students)
    else:
        meetings_page(store, viewer, students)


main()
