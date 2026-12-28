"""GongGang Global (공강 글로벌) - 자매대학 학생 30분 교류 매칭 시연 앱.

실행: streamlit run app.py

[생성형 AI 사용 공개]
- 개발: 이 앱의 코드·화면 스타일·SVG 그림·번역 초안·대화 카드·가상 인물은
  생성형 AI(Anthropic Claude, Claude Code)가 사용자의 기획서와 UI 목업 이미지를 바탕으로 작성했다.
- 실행: 앱은 실행 중에 생성형 AI나 유료 API를 전혀 호출하지 않는다.
  추천은 matching.py의 규칙 계산이고, 대화 카드는 i18n.py에 미리 만들어 둔 문구다.
"""
import html
import re
import smtplib
import uuid
from datetime import datetime, time, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

import art
import db
import mail
from i18n import CARDS, CITIES, COUNTRIES, INTERESTS, LANG_FLAGS, LANGS, LEVEL_TEXT, PHRASE_LANGS, TEXT, WEEKDAYS, fmt_date
from matching import HOME_TZ, LEVELS, SLOT, recommend

st.set_page_config(page_title="GongGang Global", page_icon="🌏", layout="wide", initial_sidebar_state="collapsed")

S = st.session_state
PAGES = ["home", "match", "appts", "cards"]
DEFAULTS = {
    "p_interests": ["kpop", "data"], "p_days": [1, 3], "p_start": time(14, 0), "p_end": time(14, 30),
    "p_level": "intermediate", "phrase_country": "jp",
}


@st.cache_resource
def setup(schema):
    db.init()
    return True


setup(db.SCHEMA)
PARTNERS = {p["id"]: p for p in db.partners()}


# ---------- 상태 ----------
if "page" not in S:
    q = st.query_params
    S.lang = q.get("lang") if q.get("lang") in LANGS else "ko"
    S.prev_lang = S.lang
    # 이름이나 이메일이 아닌 임의 번호로만 약속을 구분한다. 주소에 넣어 새로고침해도 약속이 남는다.
    S.sid = q.get("sid") if re.fullmatch(r"[0-9a-f]{32}", q.get("sid", "")) else uuid.uuid4().hex
    S.page, S.verified = "home", False
    S.p_school = TEXT["school_sample"][S.lang]
    for k, v in DEFAULTS.items():
        S[k] = v
# 다른 화면에 가 있거나 언어가 바뀌어도 입력값이 사라지지 않게 다시 넣어 둔다.
for k in ["lang", "p_school", *DEFAULTS]:
    if k in S:
        S[k] = S[k]
st.query_params.from_dict({"lang": S.lang, "sid": S.sid})
L = S.lang


def t(key, **kw):
    return TEXT[key][L].format(**kw)


def esc(s):
    return html.escape(str(s))


def go(page):
    S.page = page
    S.pop("flash", None)


def on_lang():
    # 예시 학교 이름을 그대로 두었다면 그것도 새 언어로 바꾼다.
    if S.p_school == TEXT["school_sample"][S.prev_lang]:
        S.p_school = TEXT["school_sample"][S.lang]
    S.prev_lang = S.lang


def profile():
    return {"interests": list(S.p_interests or []), "days": sorted(S.p_days or []), "start": S.p_start, "end": S.p_end, "level": S.p_level}


def profile_errors():
    p, errs = profile(), []
    if not S.p_school.strip():
        errs.append("err_school")
    if not p["interests"]:
        errs.append("err_interests")
    if not p["days"]:
        errs.append("err_days")
    minutes = lambda x: x.hour * 60 + x.minute
    if not p["start"] or not p["end"] or minutes(p["end"]) - minutes(p["start"]) < 30:
        errs.append("err_time")
    if not p["level"]:
        errs.append("err_level")
    return errs


def find():
    S.errors = profile_errors()
    if not S.errors:
        S.searched = profile()
        S.results = recommend(S.searched, list(PARTNERS.values()))


if "results" not in S:
    find()


# ---------- 표시용 도우미 ----------
# 한자·성조 기호가 다른 언어 글꼴과 섞이지 않게 언어마다 글꼴을 따로 고른다.
FONTS = {
    "ko": "Pretendard,'Apple SD Gothic Neo','Noto Sans KR','Malgun Gothic',system-ui,sans-serif",
    "ja": "'Hiragino Sans','Noto Sans JP','Yu Gothic',Meiryo,system-ui,sans-serif",
    "zh": "'PingFang SC','Noto Sans SC','Microsoft YaHei',system-ui,sans-serif",
    "zh-Hant": "'PingFang TC','Noto Sans TC','Microsoft JhengHei',system-ui,sans-serif",
    "en": "system-ui,'Segoe UI','Noto Sans','Noto Sans Thai',sans-serif",
}
PHRASE_FONT = {"jp": "ja", "cn": "zh", "tw": "zh-Hant", "kr": "ko", "vn": "en", "th": "en"}


def local(dt, tz):
    return dt.astimezone(ZoneInfo(tz))


def clock(dt, tz):
    s = local(dt, tz)
    return f"{s:%H:%M}~{s + SLOT:%H:%M}"


def uni(p):
    return f"{t('uni', x=p['uni'])}, {COUNTRIES[p['country']][L]}"


def side(dt, tz, country):
    return f"<span>{art.flag(country)}{COUNTRIES[country][L]} <b>{WEEKDAYS[L][local(dt, tz).weekday()]} {clock(dt, tz)}</b></span>"


def both_big(dt, p):
    box = lambda tz, c, who: (
        f"<div><small>{art.flag(c)}{COUNTRIES[c][L]} · {who}</small><strong>{clock(dt, tz)}</strong><span>{fmt_date(local(dt, tz), L)}</span></div>"
    )
    return f'<div class="gg-both">{box(HOME_TZ, "kr", t("you"))}<em>=</em>{box(p["tz"], p["country"], p["name"])}</div>'


def talk_card(c, country):
    return (
        f'<div class="gg-card"><h3>{art.icon(c["icon"])}{c["title"][L]}</h3><p>{c["q"][L]}</p>'
        f'<div class="gg-say"><small>{t("phrase")} · {PHRASE_LANGS[country][L]}</small><b style="font-family:{FONTS[PHRASE_FONT[country]]}">{c["p"][country]}</b><span>{c["m"][L]}</span></div></div>'
    )


# ---------- 화면 조각 ----------
def topbar():
    with st.container(key="topbar", horizontal=True, vertical_alignment="center"):
        st.html(f'<div class="gg-brand">{art.logo()}<b>GongGang <i>Global</i></b><span>{t("brand_sub")}</span></div>', width="content")
        with st.container(key="nav", horizontal=True):
            for p in PAGES:
                st.button(t(f"nav_{p}"), key=f"nav_{p}", on_click=go, args=(p,))
        with st.container(key="langbox"):
            st.selectbox(t("lang_label"), list(LANGS), format_func=LANGS.get, key="lang", on_change=on_lang, label_visibility="collapsed")


def hero():
    base = datetime(2026, 1, 6, 14, tzinfo=ZoneInfo(HOME_TZ))
    chip = lambda cls, c, tz: f'<div class="gg-city {cls}"><div>{art.flag(c)}{CITIES[c][L]}</div><small>{local(base, tz):%H:%M}</small></div>'
    st.html(
        f'<section class="gg-hero"><div><span class="gg-pill">{art.icon("globe")}{t("hero_badge")}</span>'
        f'<h1>{t("hero_1")}<br>{t("hero_pre")}<span class="gg-hl">{t("hero_2")}</span>{t("hero_3")} 👋🌏</h1><p class="gg-sub">{t("hero_sub")}</p>'
        f'<div class="gg-chips"><span>{art.icon("clock")}{t("chip_30")}</span><span>{art.icon("heart")}{t("chip_interest")}</span><span>{art.icon("globe")}{t("chip_tz")}</span></div></div>'
        f'<div class="gg-art">{art.hero()}{chip("a", "jp", "Asia/Tokyo")}{chip("b", "vn", "Asia/Ho_Chi_Minh")}{chip("c", "tw", "Asia/Taipei")}</div></section>'
    )


def smtp_config():
    """메일 발송 설정. 없으면 None이고, 그때는 주소 형식만 보는 시연 모드로 동작한다."""
    try:
        return dict(st.secrets["smtp"])
    except (KeyError, FileNotFoundError):
        return None


@st.cache_resource
def limiter():
    return mail.Limiter()


def send_code():
    email = S.get("v_email", "").strip().lower()
    cfg = smtp_config()
    if not mail.is_school(email):
        S.v_msg = "verify_bad"
    elif not cfg:
        S.verified, S.v_email = "demo", ""
    elif not limiter().allow(email):
        S.v_msg = "verify_wait"
    else:
        ticket = mail.new_ticket()
        try:
            mail.send(cfg, email, t("mail_subject"), t("mail_body", code=ticket["code"], n=mail.CODE_MINUTES))
        except (smtplib.SMTPException, OSError, KeyError, ValueError) as e:
            # 주소는 기록하지 않고 오류 종류만 남긴다.
            print("mail send failed:", type(e).__name__)
            S.v_msg = "verify_fail"
        else:
            S.v_ticket, S.v_to, S.v_msg, S.v_email = ticket, email, None, ""


def check_code():
    result = mail.check(S.v_ticket, S.get("v_code", ""))
    S.v_code = ""
    S.v_msg = None if result == "ok" else f"verify_{result}"
    if result == "ok":
        S.verified = "mail"
    if result != "wrong":
        reset_code()


def reset_code():
    S.pop("v_ticket", None)
    S.pop("v_to", None)


def verify_box():
    if S.verified:
        label = t("verified_demo") if S.verified == "demo" else t("verified")
        st.html(f'<span class="gg-ok">{label} {art.icon("check", art.MINT)}</span>')
        return
    live = smtp_config() is not None
    with st.popover(t("verify") if live else t("verify_demo"), icon=":material/verified_user:"):
        if "v_ticket" in S:
            st.caption(t("verify_sent", to=S.v_to, n=mail.CODE_MINUTES))
            st.text_input(t("code"), key="v_code", max_chars=6)
            st.button(t("code_btn"), key="do_check", type="primary", on_click=check_code)
            st.button(t("code_again"), key="do_reset", on_click=reset_code)
        else:
            st.caption(t("verify_note") if live else t("verify_note_demo"))
            st.text_input(t("email"), key="v_email", placeholder="name@example.ac.kr", max_chars=120)
            st.button(t("verify_btn") if live else t("verify_btn_demo"), key="do_verify", on_click=send_code)
        if S.get("v_msg"):
            st.error(t(S.v_msg))


# ---------- 프로필 저장과 PIN 로그인 ----------
def profile_data():
    p = profile()
    return {**p, "start": f"{p['start']:%H:%M}", "end": f"{p['end']:%H:%M}", "school": S.p_school.strip(), "verified": S.verified}


def valid_pin(pin):
    return bool(re.fullmatch(r"[0-9]{6}", pin))


def sign_up():
    nick, pin, pin2 = S.get("a_nick", "").strip(), S.get("a_pin", ""), S.get("a_pin2", "")
    S.a_pin = S.a_pin2 = ""
    S.acct_msg = None
    errs = profile_errors()
    if errs:
        S.acct_msg = errs[0]
    elif not re.fullmatch(r"\w{2,20}", nick):
        S.acct_msg = "nick_bad"
    elif not valid_pin(pin):
        S.acct_msg = "pin_bad"
    elif pin != pin2:
        S.acct_msg = "pin_diff"
    elif not S.get("a_ok"):
        S.acct_msg = "consent_need"
    else:
        sid = db.create_profile(nick, pin, S.sid, profile_data())
        if sid:
            S.sid, S.nick, S.acct_done = sid, nick, "saved"
        else:
            S.acct_msg = "nick_taken"


def sign_in():
    nick, pin = S.get("l_nick", "").strip(), S.get("l_pin", "")
    S.l_pin, S.login_msg = "", None
    result, found = db.login(nick, pin) if nick and valid_pin(pin) else ("wrong", None)
    if result != "ok":
        S.login_msg = f"login_{result}"
        return
    d = found["data"]
    S.sid, S.nick, S.acct_done = found["sid"], nick, None
    S.p_school, S.p_interests, S.p_days, S.p_level = d["school"], d["interests"], d["days"], d["level"]
    S.p_start, S.p_end = time.fromisoformat(d["start"]), time.fromisoformat(d["end"])
    # 시연 모드에서 확인한 기록은 실제 메일 인증으로 치지 않는다.
    S.verified = d["verified"] if d["verified"] == "mail" or not smtp_config() else False
    find()


def save_changes():
    errs = profile_errors()
    S.acct_msg, S.acct_done = (errs[0], None) if errs else (None, "saved")
    if not errs and not db.update_profile(S.nick, profile_data()):
        sign_out()


def sign_out():
    lang = S.lang
    S.clear()
    S.lang = lang
    st.query_params.clear()
    st.query_params["lang"] = lang


def remove_account():
    db.delete_profile(S.nick)
    sign_out()


def login_box():
    if S.get("nick"):
        st.html(f'<span class="gg-ok">{t("logged_in", name=esc(S.nick))}</span>')
        return
    with st.popover(t("login"), icon=":material/lock_open:"):
        st.text_input(t("nick"), key="l_nick", max_chars=20)
        st.text_input(t("pin"), key="l_pin", type="password", max_chars=6)
        st.button(t("login_btn"), key="do_login", type="primary", on_click=sign_in)
        if S.get("login_msg"):
            st.error(t(S.login_msg))


def save_box():
    with st.container(key="savebox", horizontal=True):
        if S.get("nick"):
            st.button(t("save_changes"), key="do_update", icon=":material/save:", on_click=save_changes)
            st.button(t("logout"), key="do_logout", on_click=sign_out)
            with st.popover(t("delete")):
                st.caption(t("delete_note"))
                st.button(t("delete_btn"), key="do_delete", on_click=remove_account)
        else:
            with st.popover(t("save_profile"), icon=":material/save:"):
                st.caption(t("save_note"))
                st.text_input(t("nick"), key="a_nick", max_chars=20, placeholder=t("nick_ph"))
                st.text_input(t("pin"), key="a_pin", type="password", max_chars=6)
                st.text_input(t("pin_again"), key="a_pin2", type="password", max_chars=6)
                st.checkbox(t("consent"), key="a_ok")
                st.caption(t("consent_note", n=db.KEEP_DAYS))
                st.button(t("save_btn"), key="do_signup", type="primary", on_click=sign_up)
                if S.get("acct_msg"):
                    st.error(t(S.acct_msg))
    if S.get("nick"):
        if S.get("acct_msg"):
            st.error(t(S.acct_msg))
        elif S.get("acct_done"):
            st.success(t("saved"))


def profile_card():
    with st.container(key="profile_card"):
        st.html(f'<div class="gg-head"><div class="gg-box">{art.icon("user")}</div><div><h2>{t("profile_title")}</h2><p>{t("profile_sub")}</p></div></div>')
        with st.container(key="acctbox", horizontal=True, vertical_alignment="center"):
            login_box()
            verify_box()
        st.text_input(t("school"), key="p_school", placeholder=t("school_ph"), max_chars=60)
        st.pills(t("interests"), list(INTERESTS), format_func=lambda k: INTERESTS[k][L], selection_mode="multi", key="p_interests")
        st.pills(t("days"), list(range(7)), format_func=lambda d: WEEKDAYS[L][d], selection_mode="multi", key="p_days")
        a, b = st.columns(2)
        a.time_input(t("start"), key="p_start", step=1800)
        b.time_input(t("end"), key="p_end", step=1800)
        days = " · ".join(WEEKDAYS[L][d] for d in sorted(S.p_days or [])) or "-"
        hours = f"{S.p_start:%H:%M}~{S.p_end:%H:%M}" if S.p_start and S.p_end else "-"
        st.html(f'<div class="gg-kst">{art.icon("clock")}<span>{days} {hours}<br><small style="color:#56657B;font-weight:500">{t("kst_note")}</small></span></div>')
        st.pills(t("level"), LEVELS, format_func=lambda k: LEVEL_TEXT[k][L], key="p_level")
        st.button(t("find"), key="find", type="primary", icon=":material/auto_awesome:", width="stretch", on_click=find)
        for e in S.get("errors", []):
            st.error(t(e))
        save_box()
        st.html(f'<p class="gg-note">{t("privacy")}</p>')


def start_booking(pid):
    S.booking = next(r for r in S.results if r["partner_id"] == pid)
    S.page = "book"
    S.pop("flash", None)
    S.pop("slot", None)


def partner_card(r):
    p, s = PARTNERS[r["partner_id"]], r["slots"][0]
    tags = "".join(f'<span class="gg-tag">{INTERESTS[i][L]}</span>' for i in r["common"]) or f'<span class="gg-tag n">{t("no_common")}</span>'
    ring = f'background:conic-gradient(#26C6A2 0,#29B6F6 {r["score"]}%,#E6EEF5 {r["score"]}% 100%)'
    with st.container(key=f"pc_{p['id']}"):
        st.html(
            f'<div class="gg-pc">{art.avatar(p["avatar"])}<div><div class="gg-name">{p["name"]} <span>· {uni(p)} {art.flag(p["country"])}</span></div><div class="gg-tags">{tags}</div></div>'
            f'<div class="gg-score"><div class="gg-ring" style="{ring}"><b>{t("points", n=r["score"])}</b></div><small>{t("points_detail", i=r["interest_pts"], l=r["level_pts"])}</small></div>'
            f'<div class="gg-time">{art.icon("clock")}<b>{t("overlap")}:</b>{side(s, HOME_TZ, "kr")}<em>=</em>{side(s, p["tz"], p["country"])}</div></div>'
        )
        st.button(t("book"), key=f"book_{p['id']}", type="primary", icon=":material/calendar_month:", width="stretch", on_click=start_booking, args=(p["id"],))


def recommendations():
    with st.container(key="reclist"):
        count = f'<span class="gg-badge">{t("rec_badge")} · {t("rec_count", n=len(S.results))}</span>' if S.results else ""
        st.html(f'<div class="gg-head"><div class="gg-box m">{art.icon("spark", art.MINT)}</div><h2>{t("rec_title")}</h2>{count}</div>')
        if S.searched != profile():
            st.html(f'<div class="gg-stale">{t("stale")}</div>')
        for r in S.results:
            partner_card(r)
        if not S.results:
            st.html(f'<div class="gg-empty"><h3>{t("empty_title")}</h3><p>{t("empty_sub")}</p></div>')


def main_grid():
    with st.container(key="maingrid"):
        left, right = st.columns([2, 3])
        with left:
            profile_card()
        with right:
            recommendations()


def strip():
    step = lambda n, ic, col: f'<div><i>{n}</i>{art.icon(ic, col)}<b>{t(f"how{n}")}</b><small>{t(f"how{n}s")}</small></div>'
    with st.container(key="strip"):
        a, b, c = st.columns([45, 22, 33])
        a.html(f'<div class="gg-how"><h3>{t("how")}</h3><div class="gg-steps">{step(1, "users", art.BLUE)}{step(2, "chat", art.MINT)}{step(3, "calendar", art.BLUE)}</div></div>')
        lands = " · ".join(COUNTRIES[k][L] for k in dict.fromkeys(p["country"] for p in PARTNERS.values()))
        faces = "".join(art.avatar(i) for i in (3, 5, 6))
        b.html(f'<div class="gg-stat"><h3>{t("stat_1")}<br>{t("stat_2", n=len(PARTNERS))}</h3><p>{lands}</p><div class="gg-faces">{faces}</div></div>')
        with c, st.container(key="banner"):
            st.html(f'<div class="gg-ban">{art.icon("chat", "#0FA98A")}<div><h3>{t("banner_1")}</h3><p>{t("banner_2")}</p></div></div>')
            st.button(t("banner_btn"), key="to_cards", on_click=go, args=("cards",))


def page_title(title, sub):
    st.html(f'<div class="gg-page"><h1>{t(title)}</h1><p>{t(sub)}</p></div>')


def confirm(pid):
    slot = S.slot if "slot" in S else S.booking["slots"][0]
    if slot <= datetime.now(timezone.utc):
        S.flash = "expired"
    elif db.add_appointment(S.sid, pid, slot, S.get("mode") or "chat"):
        S.page, S.flash = "appts", "booked"
    else:
        S.flash = "conflict"


def booking_page():
    r = S.booking
    p = PARTNERS[r["partner_id"]]
    st.button(t("back"), key="back", icon=":material/arrow_back:", on_click=go, args=("match",))
    page_title("confirm_title", "confirm_sub")
    with st.container(key="maingrid"):
        left, right = st.columns([3, 2])
        with left, st.container(key="confirm_card"):
            st.html(f'<div class="gg-who">{art.avatar(p["avatar"])}<div><div class="gg-name">{p["name"]}</div><span style="color:#6B7A90">{uni(p)}</span></div></div>')
            place = st.container()
            slot = st.selectbox(
                t("pick_slot"), r["slots"], key="slot",
                format_func=lambda s: f"{fmt_date(local(s, HOME_TZ), L)} {clock(s, HOME_TZ)}",
            )
            place.html(f'<div class="gg-date">{fmt_date(local(slot, HOME_TZ), L)}</div>{both_big(slot, p)}')
            mode = st.radio(t("mode"), db.MODES, key="mode", format_func=lambda m: t(f"mode_{m}"), horizontal=True)
            if mode == "video":
                st.info(t("wifi"), icon=":material/wifi:")
            st.button(t("confirm_btn"), key="confirm", type="primary", icon=":material/check_circle:", width="stretch", on_click=confirm, args=(p["id"],))
            if S.get("flash") in ("conflict", "expired"):
                st.error(t(S.flash))
        with right:
            cards = "".join(talk_card(c, p["country"]) for c in CARDS[:3])
            st.html(f'<div class="gg-head" style="margin-bottom:14px"><div class="gg-box m">{art.icon("chat", art.MINT)}</div><h2>{t("cards_for")}</h2></div><div class="gg-cards">{cards}</div>')


def appointments_page():
    page_title("appts_title", "appts_sub")
    if S.get("flash") == "booked":
        st.success(t("booked"), icon=":material/check_circle:")
    items = db.appointments(S.sid)
    if not items:
        st.html(f'<div class="gg-empty"><h3>{t("appts_empty")}</h3><p>{t("appts_empty_sub")}</p></div>')
        st.button(t("find"), key="to_match", type="primary", on_click=go, args=("match",))
    now = datetime.now(timezone.utc)
    items.sort(key=lambda a: (a["start"] + SLOT < now, a["start"]))
    for a in items:
        p = PARTNERS.get(a["partner_id"])
        if not p:
            continue
        past = f' <span class="gg-tag n">{t("past")}</span>' if a["start"] + SLOT < now else ""
        with st.container(key=f"ap_{a['id']}"):
            st.html(f'<div class="gg-who">{art.avatar(p["avatar"])}<div><div class="gg-name">{p["name"]} <span>· {uni(p)}</span>{past}</div><b>{fmt_date(local(a["start"], HOME_TZ), L)}</b> <span class="gg-tag">{t("tag_video") if a["mode"] == "video" else t("tag_chat")}</span></div></div>{both_big(a["start"], p)}')
            if a["mode"] == "video":
                st.caption(f':material/wifi: {t("wifi")}')
            st.button(t("cancel"), key=f"cancel_{a['id']}", on_click=cancel, args=(a["id"],))


def cancel(appt_id):
    db.cancel_appointment(S.sid, appt_id)
    S.pop("flash", None)


def cards_page():
    page_title("cards_title", "cards_sub")
    country = st.pills(t("phrase_lang"), list(PHRASE_LANGS), format_func=lambda c: PHRASE_LANGS[c][L], key="phrase_country") or "jp"
    st.html(f'<div class="gg-cards three">{"".join(talk_card(c, country) for c in CARDS)}</div>')


def privacy_notice():
    lines = "".join(f"<p>{t(k, n=db.KEEP_DAYS)}</p>" for k in ("priv_items", "priv_use", "priv_keep", "priv_where", "priv_rights", "priv_law"))
    st.html(f'<section class="gg-priv"><h3>{t("priv_title")}</h3>{lines}</section>')


def footer():
    st.html(f'<div class="gg-foot">{t("footer_demo")} {t("footer_mail") if smtp_config() else t("footer_mail_demo")}<br>© 2026 GongGang Global · {t("footer_name")}</div>')


# ---------- 그리기 ----------
css = Path(__file__).with_name("style.css").read_text(encoding="utf-8")
current = "match" if S.page == "book" else S.page
css += f".st-key-nav_{current} button p{{color:#1597DB!important;font-weight:800!important}}.st-key-nav_{current} button{{box-shadow:inset 0 -3px 0 -0px #29B6F6!important;border-radius:0!important}}"
css += f":root{{--font:{FONTS[L]};--wb:{'keep-all' if L == 'ko' else 'normal'}}}"
# 언어 선택 상자는 글자만 넣을 수 있어 국기 그림은 CSS로 붙인다. (이모지 국기는 윈도우에서 글자로 보인다)
css += f'.st-key-langbox [data-baseweb="select"]>div::before{{background-image:url("{art.flag_uri(LANG_FLAGS[L])}")}}'
for i, code in enumerate(LANGS, 1):
    css += f'body:has(.st-key-langbox [aria-expanded="true"]) [data-testid="stSelectboxVirtualDropdown"] li:nth-child({i})::before{{background-image:url("{art.flag_uri(LANG_FLAGS[code])}")}}'
st.html(f"<style>{css}</style>")
topbar()
if S.page == "home":
    hero()
    main_grid()
    strip()
    privacy_notice()
elif S.page == "match":
    main_grid()
elif S.page == "book":
    booking_page()
elif S.page == "appts":
    appointments_page()
else:
    cards_page()
footer()
