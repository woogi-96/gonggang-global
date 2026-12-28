"""GongGang Global (공강 글로벌) - 자매대학 학생 30분 교류 매칭 시연 앱.

실행: streamlit run app.py

[생성형 AI 사용 공개]
- 개발: 이 앱의 코드·화면 스타일·SVG 그림·번역 초안·대화 카드·가상 인물은
  생성형 AI(Anthropic Claude, Claude Code)가 사용자의 기획서와 UI 목업 이미지를 바탕으로 작성했다.
- 실행: Secrets에 AI 키를 넣고 이용자가 동의했을 때만 번역·교정·복습에 Claude를 부른다(ai.py). 그 밖에는 AI를 부르지 않는다.
  추천은 matching.py의 규칙 계산이고, 대화 카드는 i18n.py에 미리 만들어 둔 문구다.
"""
import html
import os
import re
import smtplib
import unicodedata
import uuid
from datetime import datetime, time, timezone
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from zoneinfo import ZoneInfo

import streamlit as st
import streamlit.components.v1 as components

import ai
import art
import db
import ics
import mail
from i18n import CARDS, COUNTRIES, COUNTRY_TALK, INTERESTS, LANG_FLAGS, LANGS, LEVEL_TEXT, PHRASE_LANGS, TALK_LANGS, TEXT, UI_TALK, WEEKDAYS, fmt_date
from matching import LEVELS, SLOT, ZONES, recommend

st.set_page_config(page_title="GongGang Global", page_icon="🌏", layout="wide", initial_sidebar_state="collapsed")

S = st.session_state
ABOUT_URL = "https://github.com/woogi-96/gonggang-global#readme"
PAGES = ["home", "match", "appts", "cards"]
DEFAULTS = {
    "p_interests": ["kpop", "data"], "p_days": [1, 3], "p_start": time(14, 0), "p_end": time(14, 30),
    "p_level": "intermediate", "p_country": "kr", "phrase_country": "jp",
}


@st.cache_resource(show_spinner=False)
def setup(schema, where):
    db.init()
    return {p["id"]: p for p in db.partners()}


@st.cache_resource(ttl=15, show_spinner=False)
def reachable(where):
    db.ping()
    return True


def database_config():
    """Supabase 접속 정보. Secrets의 [database]나 환경 변수에서 읽고, 없으면 이 폴더의 SQLite 파일을 쓴다."""
    try:
        conf = dict(st.secrets["database"])
    except (KeyError, FileNotFoundError):
        conf = {"url": os.environ.get("DATABASE_URL")}
    else:
        if not conf.get("url"):
            raise ValueError("[database] has no url")
    return {"url": conf.get("url"), "password": conf.get("password"), "schema": conf.get("schema") or os.environ.get("DATABASE_SCHEMA") or "gonggang"}


# 주소를 적어 두었는데 연결이 안 되면 파일로 넘어가지 않고 멈춘다. 데이터가 두 곳으로 갈라지지 않게 하기 위해서다.
try:
    where = db.use(**database_config())
    PARTNERS = setup(db.SCHEMA, where)
    # 켜진 뒤에 끊긴 경우도 알아챈다
    reachable(where)
except Exception as e:
    # 오류 글에는 접속 주소가 들어 있을 수 있어 종류만 남긴다.
    print("database failed:", type(e).__name__)
    code = S.get("lang") or st.query_params.get("lang")
    st.error(TEXT["db_down"][code if code in LANGS else "ko"])
    st.stop()


# ---------- 상태 ----------
if "page" not in S:
    q = st.query_params
    S.lang = q.get("lang") if q.get("lang") in LANGS else "ko"
    S.prev_lang = S.lang
    # 이름이나 이메일이 아닌 임의 번호로만 약속을 구분한다. 주소에 넣어 새로고침해도 약속이 남는다.
    S.sid = q.get("sid") if re.fullmatch(r"[0-9a-f]{32}", q.get("sid", "")) else uuid.uuid4().hex
    S.page, S.verified = "home", False
    if re.fullmatch(r"[0-9a-f]{32}", q.get("room", "")):
        S.page, S.room = "room", q["room"]
    S.p_school = TEXT["school_sample"][S.lang]
    for k, v in DEFAULTS.items():
        S[k] = v
# 다른 화면에 가 있거나 언어가 바뀌어도 입력값이 사라지지 않게 다시 넣어 둔다.
for k in ["lang", "p_school", *DEFAULTS]:
    if k in S:
        S[k] = S[k]
st.query_params.from_dict({"lang": S.lang, "sid": S.sid, **({"room": S.room} if S.page == "room" else {})})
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
    return {"interests": list(S.p_interests or []), "days": sorted(S.p_days or []), "start": S.p_start, "end": S.p_end, "level": S.p_level, "country": S.p_country}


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


def smtp_config():
    """메일 발송 설정. 없으면 None이고, 그때는 주소 형식만 보는 시연 모드로 동작한다."""
    try:
        return dict(st.secrets["smtp"])
    except (KeyError, FileNotFoundError):
        return None


def joined_matching():
    """실제 학생을 볼 수 있는 상태인지. PIN으로 로그인했고 매칭에 참여 중이어야 한다."""
    return bool(S.get("nick") and smtp_config() and db.account(S.sid)["listed"])


def find():
    S.errors = profile_errors()
    if not S.errors:
        S.searched = profile()
        S.live = joined_matching()
        people = db.students(S.sid) if S.live else list(PARTNERS.values())
        S.people = {p["id"]: p for p in people}
        S.results = recommend(S.searched, people)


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


def my_tz():
    return ZONES[S.p_country]


def person(a):
    """약속 상대. 매칭으로 잡은 약속이면 실제 학생, 아니면 예시 상대."""
    if a["peer"]:
        return db.student(a["peer"] if a["sid"] == S.sid else a["sid"])
    return PARTNERS.get(a["partner_id"])


def uni(p):
    # 학교 이름은 본인이 적은 글이라 그대로 믿지 않고, 인증한 메일의 도메인을 함께 보여 준다.
    if p.get("real"):
        return f"{esc(p['school'])}, {COUNTRIES[p['country']][L]} <span class='gg-dom'>✓ {esc(p['domain'])}</span>"
    return f"{t('uni', x=p['uni'])}, {COUNTRIES[p['country']][L]}"


def side(dt, tz, country):
    return f"<span>{art.flag(country)}{COUNTRIES[country][L]} <b>{WEEKDAYS[L][local(dt, tz).weekday()]} {clock(dt, tz)}</b></span>"


def both_big(dt, p):
    box = lambda tz, c, who: (
        f"<div><small>{art.flag(c)}{COUNTRIES[c][L]} · {who}</small><strong>{clock(dt, tz)}</strong><span>{fmt_date(local(dt, tz), L)}</span></div>"
    )
    return f'<div class="gg-both">{box(my_tz(), S.p_country, t("you"))}<em>=</em>{box(p["tz"], p["country"], esc(p["name"]))}</div>'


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
    """제작자가 준 배너 그림 위에 제목과 버튼을 얹는다. 글자는 그림에 넣지 않아 언어를 바꾸면 함께 바뀐다."""
    with st.container(key="hero"):
        st.html(
            f'<span class="gg-pill">{art.icon("heart", art.MINT)}{t("hero_badge")}</span>'
            f'<h1>{t("hero_1")}<br>{t("hero_pre")}<span class="gg-hl">{t("hero_2")}</span>{t("hero_3")}</h1><p class="gg-sub">{t("hero_sub")}</p>'
        )
        with st.container(key="herobtn", horizontal=True):
            st.button(t("hero_go"), key="hero_go", type="primary", icon=":material/arrow_circle_right:", on_click=go, args=("match",))
            st.link_button(t("hero_about"), ABOUT_URL, icon=":material/play_circle:")


@st.cache_resource(show_spinner=False)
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
        S.v_mail = (db.mail_id(S.v_to), S.v_to.rsplit("@", 1)[1])
        if S.get("nick"):
            db.set_mail(S.sid, *S.v_mail)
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
    return {**p, "start": f"{p['start']:%H:%M}", "end": f"{p['end']:%H:%M}", "school": S.p_school.strip(), "verified": S.verified, "name": S.get("nick", "")}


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
        sid = db.create_profile(nick, pin, S.sid, {**profile_data(), "name": nick})
        if sid:
            if S.get("v_mail"):
                db.set_mail(sid, *S.v_mail)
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
    S.p_country = d.get("country", "kr")
    S.verified = "mail" if db.account(S.sid)["mail"] else d["verified"] if not smtp_config() else False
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
                st.caption(t("save_note") + ("" if db.remote() else " " + t("save_note_file")))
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


def start_matching():
    if not S.get("m_ok"):
        S.m_msg = "consent_need"
        return
    save_changes()
    if S.get("acct_msg"):
        return
    S.m_msg = None if db.set_listed(S.sid, True) else "match_stopped"
    find()


def stop_matching():
    db.set_listed(S.sid, False)
    S.m_ok = False
    find()


def match_box():
    """실제 학생 매칭 참여. 프로필 저장 동의와는 따로 동의를 받는다."""
    if not smtp_config():
        st.caption(t("match_off"))
        return
    mine = db.account(S.sid) if S.get("nick") else {"mail": False}
    with st.container(key="matchbox"):
        if not mine["mail"]:
            st.caption(t("match_need"))
        elif mine["stopped"]:
            st.warning(t("match_stopped"))
        elif mine["listed"]:
            st.html(f'<span class="gg-ok">{art.icon("check", art.MINT)} {t("match_on")}</span>')
            st.button(t("match_stop"), key="match_stop", on_click=stop_matching)
        else:
            with st.popover(t("match_join"), icon=":material/group_add:"):
                st.caption(t("match_note"))
                st.checkbox(t("match_consent"), key="m_ok")
                st.button(t("match_go"), key="match_go", type="primary", on_click=start_matching)
                if S.get("m_msg"):
                    st.error(t(S.m_msg))


def profile_card():
    with st.container(key="profile_card"):
        st.html(f'<div class="gg-head"><div class="gg-box">{art.icon("user")}</div><div><h2>{t("profile_title")}</h2><p>{t("profile_sub")}</p></div></div>')
        with st.container(key="acctbox", horizontal=True, vertical_alignment="center"):
            login_box()
            verify_box()
        a, b = st.columns([3, 2])
        a.text_input(t("school"), key="p_school", placeholder=t("school_ph"), max_chars=60)
        b.selectbox(t("country"), list(ZONES), format_func=lambda c: COUNTRIES[c][L], key="p_country")
        st.pills(t("interests"), list(INTERESTS), format_func=lambda k: INTERESTS[k][L], selection_mode="multi", key="p_interests")
        st.pills(t("days"), list(range(7)), format_func=lambda d: WEEKDAYS[L][d], selection_mode="multi", key="p_days")
        a, b = st.columns(2)
        a.time_input(t("start"), key="p_start", step=1800)
        b.time_input(t("end"), key="p_end", step=1800)
        days = " · ".join(WEEKDAYS[L][d] for d in sorted(S.p_days or [])) or "-"
        hours = f"{S.p_start:%H:%M}~{S.p_end:%H:%M}" if S.p_start and S.p_end else "-"
        st.html(f'<div class="gg-kst">{art.icon("clock")}<span>{days} {hours}<br><small style="color:#56657B;font-weight:500">{t("tz_note", c=COUNTRIES[S.p_country][L])}</small></span></div>')
        st.pills(t("level"), LEVELS, format_func=lambda k: LEVEL_TEXT[k][L], key="p_level")
        st.button(t("find"), key="find", type="primary", icon=":material/auto_awesome:", width="stretch", on_click=find)
        for e in S.get("errors", []):
            st.error(t(e))
        save_box()
        match_box()
        st.html(f'<p class="gg-note">{t("privacy")}</p>')


def start_booking(pid):
    S.booking = next(r for r in S.results if r["partner_id"] == pid)
    S.page = "book"
    S.pop("flash", None)
    S.pop("slot", None)


def do_block(pub, key, report):
    """차단은 신고 없이도 할 수 있다. 신고는 운영자 메일로도 알린다."""
    reason = S.get(f"why_{key}") if report else None
    if report and not reason:
        return
    count, cfg = db.block(S.sid, pub, reason), smtp_config()
    if report and cfg:
        try:
            mail.send(cfg, cfg.get("report_to") or cfg.get("sender") or cfg["user"], "[GongGang Global] Report", f"student: {pub}\nreason: {reason}\nreporters: {count}")
        except (smtplib.SMTPException, OSError, KeyError, ValueError) as e:
            print("report mail failed:", type(e).__name__)
    if S.page == "room":
        hang_up()
        S.pop("joined", None)
    if S.page in ("room", "book"):
        go("appts")
    S.flash = "reported" if report else "blocked"
    find()


def safety(p, place):
    """실제 학생에게만 붙는 차단·신고 메뉴."""
    if p.get("real") and S.get("nick"):
        key = f"{place}_{p['id']}"
        with st.popover(t("safety"), icon=":material/shield:"):
            st.caption(t("safety_note", name=esc(p["name"])))
            st.button(t("block"), key=f"block_{key}", on_click=do_block, args=(p["id"], key, False))
            st.radio(t("why"), db.REASONS, format_func=lambda x: t(f"why_{x}"), key=f"why_{key}", index=None)
            st.button(t("report"), key=f"report_{key}", on_click=do_block, args=(p["id"], key, True))


def partner_card(r, first):
    p, s = S.people[r["partner_id"]], r["slots"][0]
    tags = "".join(f'<span class="gg-tag">{INTERESTS[i][L]}</span>' for i in r["common"]) or f'<span class="gg-tag n">{t("no_common")}</span>'
    with st.container(key=f"pc_{p['id']}"):
        st.html(
            f'<div class="gg-pc">{art.avatar(p["avatar"])}<b class="gg-name">{esc(p["name"])}</b><small>{art.flag(p["country"])}<span>{uni(p)}</span></small>'
            f'<span class="gg-score" title="{t("points_detail", i=r["interest_pts"], l=r["level_pts"])}">{t("match_pts", n=r["score"])} ♥</span><div class="gg-tags">{tags}</div>'
            f'<div class="gg-time"><b>{art.icon("clock")}{t("overlap")}</b>{side(s, my_tz(), S.p_country)}<em>=</em>{side(s, p["tz"], p["country"])}</div></div>'
        )
        st.button(t("ask" if p.get("real") else "book"), key=f"book_{p['id']}", type="primary" if first else "secondary", width="stretch", on_click=start_booking, args=(p["id"],))
        safety(p, "rec")


def recommendations():
    with st.container(key="reclist"):
        count = f'<span class="gg-badge">{t("rec_badge")} · {t("rec_count", n=len(S.results))}</span>' if S.results else ""
        st.html(f'<div class="gg-head"><div class="gg-box m">{art.icon("spark", art.MINT)}</div><h2>{t("rec_title")}</h2>{count}</div>')
        if S.live:
            st.caption(t("live_note"))
        if S.get("flash") in ("blocked", "reported") and S.page != "appts":
            st.success(t(S.flash))
        if S.searched != profile():
            st.html(f'<div class="gg-stale">{t("stale")}</div>')
        if S.results:
            with st.container(key="cardrow"):
                for r, col in zip(S.results, st.columns(3)):
                    with col:
                        partner_card(r, r is S.results[0])
        if not S.results:
            st.html(f'<div class="gg-empty"><h3>{t("empty_title")}</h3><p>{t("empty_live" if S.live else "empty_sub")}</p></div>')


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


def send(pid, slot):
    """화면을 연 뒤에 상대가 프로필이나 약속을 바꿨을 수 있어, 보내기 직전에 다시 계산한다."""
    now = recommend(S.searched, [p for p in db.students(S.sid) if p["id"] == pid]) if joined_matching() else []
    if not now or slot not in now[0]["slots"]:
        S.flash = "req_gone"
        return
    result = db.send_request(S.sid, pid, slot, S.get("mode") or "chat")
    if result == "sent":
        go("appts")
    S.flash = f"req_{result}"


def confirm(pid):
    slot = S.slot if "slot" in S else S.booking["slots"][0]
    if S.people[pid].get("real"):
        send(pid, slot)
    elif slot <= datetime.now(timezone.utc):
        S.flash = "expired"
    elif db.add_appointment(S.sid, pid, slot, S.get("mode") or "chat"):
        S.page, S.flash = "appts", "booked"
    else:
        S.flash = "conflict"


def booking_page():
    r = S.booking
    p = S.people[r["partner_id"]]
    real = p.get("real")
    st.button(t("back"), key="back", icon=":material/arrow_back:", on_click=go, args=("match",))
    page_title("ask" if real else "confirm_title", "ask_sub" if real else "confirm_sub")
    with st.container(key="maingrid"):
        left, right = st.columns([3, 2])
        with left, st.container(key="confirm_card"):
            st.html(f'<div class="gg-who">{art.avatar(p["avatar"])}<div><div class="gg-name">{esc(p["name"])}</div><span style="color:#6B7A90">{uni(p)}</span></div></div>')
            place, zone = st.container(), my_tz()
            slot = st.selectbox(
                t("pick_slot", c=COUNTRIES[S.p_country][L]), r["slots"], key="slot",
                format_func=lambda s: f"{fmt_date(local(s, zone), L)} {clock(s, zone)}",
            )
            place.html(f'<div class="gg-date">{fmt_date(local(slot, my_tz()), L)}</div>{both_big(slot, p)}')
            mode = st.radio(t("mode"), db.MODES, key="mode", format_func=lambda m: t(f"mode_{m}"), horizontal=True)
            if mode == "video":
                st.info(t("wifi"), icon=":material/wifi:")
            st.button(t("ask_btn" if real else "confirm_btn"), key="confirm", type="primary", icon=":material/check_circle:", width="stretch", on_click=confirm, args=(p["id"],))
            if S.get("flash"):
                st.error(t(S.flash, n=db.MAX_PENDING))
        with right:
            cards = "".join(talk_card(c, p["country"]) for c in CARDS[:3])
            st.html(f'<div class="gg-head" style="margin-bottom:14px"><div class="gg-box m">{art.icon("chat", art.MINT)}</div><h2>{t("cards_for")}</h2></div><div class="gg-cards">{cards}</div>')


def answer(req_id, yes):
    result = db.answer_request(S.sid, req_id, yes) if S.get("nick") else "gone"
    S.flash = {"accepted": "booked", "declined": "req_declined"}.get(result, f"req_{result}")


def withdraw(req_id):
    db.withdraw_request(S.sid, req_id)
    S.pop("flash", None)


def my_requests():
    """로그인한 사람에게만 신청을 보여 준다. 수락한 것은 약속 목록에 나온다."""
    if not S.get("nick") or not smtp_config():
        return []
    return [r for r in db.requests(S.sid) if r["status"] == "pending" or (r["status"] in ("declined", "cancelled") and not r["by_me"])]


def request_cards():
    if smtp_config() and not S.get("nick"):
        st.caption(t("req_login"))
    items = my_requests()
    S.req_seen = [(r["id"], r["status"]) for r in items]
    if not items:
        return
    st.html(f'<h3 class="gg-sec">{t("req_title")}</h3>')
    for r in items:
        p, when = r["who"], f'{fmt_date(local(r["start"], my_tz()), L)} {clock(r["start"], my_tz())}'
        name = esc(p["name"]) if p else t("req_nobody")
        with st.container(key=f"req_{r['id']}"):
            if r["status"] != "pending" or not p:
                st.html(f'<p>{t("req_no" if r["status"] == "declined" else "req_off", name=name, when=when)}</p>')
                continue
            tag = t("tag_video") if r["mode"] == "video" else t("tag_chat")
            st.html(f'<div class="gg-who">{art.avatar(p["avatar"])}<div><div class="gg-name">{name} <span>· {uni(p)}</span></div><b>{t("req_wait" if r["sent"] else "req_got")}</b> <span class="gg-tag">{tag}</span></div></div>{both_big(r["start"], p)}')
            with st.container(key=f"reqbtn_{r['id']}", horizontal=True):
                if r["sent"]:
                    st.button(t("req_undo"), key=f"undo_{r['id']}", on_click=withdraw, args=(r["id"],))
                else:
                    st.button(t("req_yes"), key=f"yes_{r['id']}", type="primary", icon=":material/check:", on_click=answer, args=(r["id"], True))
                    st.button(t("req_nope"), key=f"no_{r['id']}", on_click=answer, args=(r["id"], False))
                safety(p, f"req{r['id']}")


def appointments_page():
    page_title("appts_title", "appts_sub")
    if S.get("flash") in ("booked", "req_sent", "req_declined", "blocked", "reported"):
        st.success(t(S.flash), icon=":material/check_circle:")
    elif S.get("flash"):
        st.error(t(S.flash))
    request_cards()
    items = db.appointments(S.sid)
    if not items:
        st.html(f'<div class="gg-empty"><h3>{t("appts_empty")}</h3><p>{t("appts_empty_sub")}</p></div>')
        st.button(t("find"), key="to_match", type="primary", on_click=go, args=("match",))
    now = datetime.now(timezone.utc)
    items.sort(key=lambda a: (a["start"] + SLOT < now, a["start"]))
    for a in items:
        p = person(a)
        if not p:
            continue
        past = f' <span class="gg-tag n">{t("past")}</span>' if a["start"] + SLOT < now else ""
        with st.container(key=f"ap_{a['id']}"):
            st.html(f'<div class="gg-who">{art.avatar(p["avatar"])}<div><div class="gg-name">{esc(p["name"])} <span>· {uni(p)}</span>{past}</div><b>{fmt_date(local(a["start"], my_tz()), L)}</b> <span class="gg-tag">{t("tag_video") if a["mode"] == "video" else t("tag_chat")}</span></div></div>{both_big(a["start"], p)}')
            if a["mode"] == "video":
                st.caption(f':material/wifi: {t("wifi")}')
            with st.container(key=f"apbtn_{a['id']}", horizontal=True):
                label, icon = ("open_video", ":material/videocam:") if a["mode"] == "video" else ("open_chat", ":material/chat:")
                st.button(t(label), key=f"open_{a['id']}", type="primary", icon=icon, on_click=open_room, args=(a["room"],))
                if not past:
                    calendar_button(a, True)
                st.button(t("cancel"), key=f"cancel_{a['id']}", on_click=cancel, args=(a["id"],))
                safety(p, f"ap{a['id']}")


def cancel(appt_id):
    db.cancel_appointment(S.sid, appt_id)
    S.pop("flash", None)


# ---------- 채팅방과 화상방 ----------
call = components.declare_component("call", path=str(Path(__file__).with_name("call")))
CALL_KEYS = ["start", "end", "mic_on", "mic_off", "cam_on", "cam_off", "idle", "waiting", "connecting", "live", "failed", "left", "denied", "nocam", "cap_on", "cap_no"]


def open_room(token):
    S.room = token
    go("room")


def new_link(appt_id):
    token = db.reset_room(S.sid, appt_id)
    if token:
        S.room = token
        S.pop("joined", None)


def join(appt_id, role):
    name = " ".join(S.get("r_name", "").split())[:20]
    S.join_bad = not name
    if name:
        S.r_as, S.joined = name, S.room
        lang, conf = S.get("r_lang") or UI_TALK[L], ai_config()
        db.set_member(appt_id, role, lang, bool(conf and S.get("r_ai")))
        # 내가 오기 전에 상대가 쓴 글도 내 언어로 번역한다.
        others = [m for m in db.messages(appt_id) if m["role"] != role and m["text"] and not m["spoken"]]
        writer = db.members(appt_id).get("guest" if role == "host" else "host")
        for m in others[-10:] if conf and writer and writer["ai"] else []:
            if m["ai"] and m["ai"]["to"] != lang:
                ai.help_later(conf, m["id"], m["text"], writer["lang"], lang)
        db.add_message(appt_id, role, name, None)


def hang_up():
    """화면을 옮기면 화상 부품이 사라지므로, 통화가 끝났다고 상대에게 대신 알린다."""
    mine, (role, a) = S.pop("signal", None), db.enter_room(S.room, S.sid)
    if mine and mine.get("cid") and role in ("host", "guest"):
        db.put_signal(a["id"], role, {"cid": mine["cid"], "bye": True})


def finish():
    hang_up()
    go("review")


def leave():
    hang_up()
    S.pop("joined", None)
    go("appts")


def link(**query):
    u = urlsplit(st.context.url or "")
    return f"{u.scheme}://{u.netloc}/?{urlencode({'lang': L, **query})}"


def calendar_button(a, host):
    """약속 5분 전 알림이 든 캘린더 파일. 만든 사람의 링크에는 본인 확인용 sid가 들어간다."""
    title = t("cal_title_video" if a["mode"] == "video" else "cal_title_chat")
    url = link(room=a["room"], sid=S.sid) if host else link(room=a["room"])
    body = f"{url}\n{t('cal_private')}" if host else url
    st.download_button(
        t("cal_btn", n=ics.LEAD_MINUTES), ics.event(a["room"][:12], a["start"], SLOT, title, body, url), "gonggang.ics", "text/calendar",
        key=f"cal_{a['id']}", icon=":material/event_available:", on_click="ignore",
    )


notify = components.declare_component("notify", path=str(Path(__file__).with_name("notify")))


@st.fragment(run_every=20)
def reminder():
    """약속 5분 전부터 끝날 때까지 어느 화면에서나 알려 준다. 새 신청이 오면 그것도 알린다."""
    # 버튼에 on_click을 쓰면 화면 번호가 먼저 바뀌어 이 띠가 사라지고, 전체를 다시 그리는 st.rerun()까지 가지 못한다.
    now, items = datetime.now(timezone.utc), db.upcoming(S.sid)
    asked = my_requests()
    if S.page == "appts":
        seen = [(r["id"], r["status"]) for r in asked]
        if seen != S.get("req_seen", seen):
            S.req_seen = seen
            st.rerun()
    elif any(r["status"] == "pending" and not r["sent"] for r in asked):
        with st.container(key="soon_request", horizontal=True, vertical_alignment="center"):
            st.html(f'<b>{art.icon("users", art.BLUE)} {t("req_new")}</b>')
            if st.button(t("req_open"), key="req_open", type="primary"):
                go("appts")
                st.rerun()
    for a in items:
        if a["start"] - ics.LEAD <= now < a["start"] + SLOT and not (S.page == "room" and S.room == a["room"]):
            minutes = -(-(a["start"] - now).total_seconds() // 60)
            with st.container(key=f"soon_{a['id']}", horizontal=True, vertical_alignment="center"):
                st.html(f'<b>{art.icon("clock")} {t("soon", n=int(minutes)) if minutes > 0 else t("soon_now")}</b>')
                if st.button(t("open_video" if a["mode"] == "video" else "open_chat"), key=f"soonbtn_{a['id']}", type="primary"):
                    open_room(a["room"])
                    st.rerun()
    notify(
        items=[{"id": a["room"][:12], "start": a["start"].timestamp() * 1000, "title": t("soon", n=ics.LEAD_MINUTES), "body": clock(a["start"], my_tz()) + f" ({COUNTRIES[S.p_country][L]})"} for a in items],
        lead=ics.LEAD_MINUTES * 60000, show=S.page in ("appts", "room") and bool(items),
        text={"on": t("notify_on"), "ready": t("notify_ready", n=ics.LEAD_MINUTES), "blocked": t("notify_blocked")}, key="notify",
    )


def ice_servers():
    """직접 연결 주소를 찾는 STUN 서버. Secrets에 [turn]이 있으면 중계 서버도 쓴다."""
    servers = [{"urls": "stun:stun.l.google.com:19302"}]
    try:
        servers.append(dict(st.secrets["turn"]))
    except (KeyError, FileNotFoundError):
        pass
    return servers


def ai_config():
    """AI 설정. 없으면 None이고, 번역과 교정 없이 대화만 한다."""
    try:
        conf = dict(st.secrets["ai"])
        return conf if conf.get("api_key") else None
    except (KeyError, FileNotFoundError):
        return None


def other_of(role):
    return "guest" if role == "host" else "host"


def reader_lang(a, role):
    """상대가 읽을 언어. 아직 들어오지 않은 손님은 추천 상대의 나라 말로 짐작한다."""
    them = db.members(a["id"]).get(other_of(role))
    return them["lang"] if them else COUNTRY_TALK[person(a)["country"]] if role == "host" or a["peer"] else "ko"


def post_message(a, role):
    text = (S.get("r_text") or "").strip()
    if not text:
        return
    msg_id = db.add_message(a["id"], role, S.r_as, text)
    S.chat_full = msg_id is None
    me, conf = db.members(a["id"]).get(role), ai_config()
    if msg_id and conf and me and me["ai"] and any(c.isalpha() for c in text):
        ai.help_later(conf, msg_id, text, me["lang"], reader_lang(a, role))


def both_agree(a):
    people = db.members(a["id"])
    return bool(ai_config()) and len(people) == 2 and all(p["ai"] for p in people.values())


def save_speech(a, role, said):
    """화상 부품이 보낸 말의 글자 기록. 브라우저에서 온 값이라 모양을 확인하고 저장한다."""
    for x in said if isinstance(said, list) else []:
        if isinstance(x, dict) and isinstance(x.get("id"), (int, float)) and isinstance(x.get("text"), str) and x["id"] > S.get("said_last", 0):
            S.said_last = x["id"]
            if x["text"].strip():
                db.add_message(a["id"], role, S.r_as, x["text"].strip(), spoken=True)


@st.fragment(run_every=2)
def call_box(token):
    role, a = db.enter_room(token, S.sid)
    if role not in ("host", "guest"):
        # 취소나 차단으로 방이 없어지면 통화 화면도 바로 닫는다
        st.rerun()
    speech = ""
    if both_agree(a):
        langs = list(dict.fromkeys([reader_lang(a, role), db.members(a["id"])[role]["lang"], "en"]))
        speech = TALK_LANGS[st.radio(t("speak_lang"), langs, format_func=lambda x: TALK_LANGS[x][0], horizontal=True, key="speak") or langs[0]][1]
    elif ai_config():
        st.caption(t("speak_both"))
    mine = call(role=role, remote=db.get_signal(a["id"], other_of(role)), ice=ice_servers(), speech=speech, text={k: t(f"call_{k}") for k in CALL_KEYS}, key=f"call_{token}", default=None)
    if isinstance(mine, dict):
        said = mine.pop("said", None)
        if speech:
            save_speech(a, role, said)
        if mine != S.get("signal"):
            S.signal = mine
            db.put_signal(a["id"], role, mine)


def bubble(m, role, my_lang):
    """대화 한 줄. 상대 글은 번역을 크게, 원문을 작게 보여 준다. 교정은 쓴 사람에게만 보인다."""
    at, help_, mine = local(datetime.fromtimestamp(m["at"], timezone.utc), my_tz()), m["ai"] or {}, m["role"] == role
    state, main, extra = help_.get("state"), m["text"], ""
    if state == "wait" and datetime.now(timezone.utc).timestamp() - help_["at"] > ai.WAIT_SECONDS:
        state = "fail"
    if state in ("wait", "fail"):
        extra = f'<i>{t(f"ai_{state}")}</i>'
    elif state == "ok" and mine:
        extra = f'<i>→ {esc(help_["translation"])}</i>' if help_["translation"] else ""
        if help_["corrected"]:
            extra += f'<div class="fix"><b>{t("ai_fix")}</b>{esc(help_["corrected"])}<br><small>{esc(help_["why"])}</small></div>'
    elif state == "ok" and help_["translation"] and help_["to"] == my_lang:
        main, extra = help_["translation"], f'<i>{esc(m["text"])}</i>'
    mic = "🎤 " if m["spoken"] else ""
    return f'<div class="{"me" if mine else "you"}"><small>{mic}{esc(m["name"])} · {at:%H:%M}</small><span>{esc(main)}</span>{extra}</div>'


@st.fragment(run_every=2)
def chat_box(token):
    role, a = db.enter_room(token, S.sid)
    if role not in ("host", "guest"):
        st.rerun()
    rows, my_lang = [], db.members(a["id"]).get(role, {}).get("lang")
    for m in db.messages(a["id"]):
        if m["text"] is None:
            rows.append(f'<p class="sys">{t("joined", name=esc(m["name"]))}</p>')
        else:
            rows.append(bubble(m, role, my_lang))
    # 최신 글이 늘 아래에 보이도록 거꾸로 쌓는다.
    st.html(f'<div class="gg-chat" role="log">{"".join(reversed(rows))}</div>')
    st.chat_input(t("chat_ph"), key="r_text", max_chars=db.MAX_TEXT, on_submit=post_message, args=(a, role))
    if S.get("chat_full"):
        st.error(t("chat_full"))


def invite_card(role, a, p):
    if p.get("real"):
        safety(p, "room")
    elif role == "host":
        with st.container(key="invite_card"):
            st.html(f'<b>{t("invite")}</b><p class="gg-sub" style="font-size:14px">{t("invite_note", name=p["name"])}</p>')
            st.code(link(room=S.room), language=None, wrap_lines=True)
            st.button(t("new_link"), key="new_link", on_click=new_link, args=(a["id"],))
    if a["start"] > datetime.now(timezone.utc):
        calendar_button(a, role == "host" or bool(a["peer"]))


def room_page():
    role, a = db.enter_room(S.room, S.sid)
    if role not in ("host", "guest"):
        page_title("room_title", "room_full" if role == "full" else "room_gone")
        return
    p, video = person(a), a["mode"] == "video"
    st.button(t("leave"), key="leave", icon=":material/arrow_back:", on_click=leave)
    page_title("room_video" if video else "room_chat", "room_sub")
    st.html(f'<div class="gg-time">{art.icon("clock")}<b>{fmt_date(local(a["start"], my_tz()), L)}</b>{side(a["start"], my_tz(), S.p_country)}<em>=</em>{side(a["start"], p["tz"], p["country"])}</div>')
    if S.get("joined") != S.room:
        invite_card(role, a, p)
        with st.container(key="join_card"):
            if "r_name" not in S:
                S.r_name = S.get("nick", "")
            st.text_input(t("show_name"), key="r_name", max_chars=20, placeholder=t("nick_ph"))
            st.caption(t("join_note_video", n=db.CHAT_HOURS) if video else t("join_note", n=db.CHAT_HOURS))
            if ai_config():
                st.selectbox(t("ai_lang"), list(TALK_LANGS), index=list(TALK_LANGS).index(UI_TALK[L]), format_func=lambda x: TALK_LANGS[x][0], key="r_lang")
                st.checkbox(t("ai_agree"), key="r_ai")
                st.caption(t("ai_note") + (" " + t("ai_note_video") if video else ""))
            else:
                st.caption(t("ai_off"))
            st.button(t("join"), key="join", type="primary", on_click=join, args=(a["id"], role))
            if S.get("join_bad"):
                st.error(t("name_need"))
        return
    if video:
        st.caption(f':material/wifi: {t("wifi")}')
        left, right = st.columns([3, 2])
        with left:
            call_box(S.room)
        with right:
            chat_box(S.room)
    else:
        chat_box(S.room)
    if ai_config():
        st.button(t("rev_btn"), key="review", type="primary", icon=":material/school:", on_click=finish)
    invite_card(role, a, p)


def same(a, b):
    """띄어쓰기, 문장 부호, 대소문자는 빼고 비교한다."""
    a, b = ("".join(c for c in unicodedata.normalize("NFKC", x).casefold() if unicodedata.category(c)[0] in "LMN") for x in (a, b))
    return a == b


def make_review(conf, a, role, lang, talk):
    """성공하면 True. 화면을 건드리기 전에 저장해, 도중에 새로 고쳐도 다시 만들지 않는다."""
    lines = [{"who": "learner" if m["role"] == role else "partner", "text": m["text"], "spoken": bool(m["spoken"])} for m in talk]
    try:
        db.put_review(a["id"], role, talk[-1]["id"], lang, ai.review(conf, lines, lang))
        return True
    except ai.Unavailable as e:
        print("ai review failed:", e)
        return False


def review_text(r):
    parts = [t("rev_summary"), r["summary"]]
    for title, items in (
        ("rev_fix", [f'{m["original"]}\n→ {m["corrected"]}\n{m["why"]}' for m in r["mistakes"]]),
        ("rev_sound", [f'{s["likely"]} ({t("rev_heard", x=s["heard"])})\n{s["tip"]}' for s in r["sounds"]]),
        ("rev_phrases", [f'{x["phrase"]} - {x["meaning"]}' for x in r["phrases"]]),
    ):
        parts += ["", t(title), *items] if items else []
    return "\n".join([*parts, "", t("rev_note")])


def review_page():
    role, a = db.enter_room(S.room, S.sid)
    st.button(t("rev_back"), key="rev_back", icon=":material/arrow_back:", on_click=go, args=("room",))
    page_title("rev_title", "rev_sub")
    if role not in ("host", "guest"):
        st.error(t("room_gone"))
        return
    conf, people = ai_config(), db.members(a["id"])
    if not conf or not people.get(role, {}).get("ai"):
        st.info(t("rev_need"))
        return
    lang = people[role]["lang"]
    talk = [m for m in db.messages(a["id"]) if m["text"] and people.get(m["role"], {}).get("ai")]
    saved = db.get_review(a["id"], role)
    if not saved and not any(m["role"] == role for m in talk):
        st.info(t("rev_none"))
        return
    again = talk and saved and saved["last"] < talk[-1]["id"] and st.button(t("rev_more"), key="rev_more", icon=":material/refresh:")
    if not saved or again:
        with st.spinner(t("rev_making")):
            done = make_review(conf, a, role, lang, talk)
        if done:
            st.rerun()
        st.error(t("rev_fail"))
        if not saved:
            st.button(t("rev_retry"), key="rev_retry")
            return
    r = saved["data"]
    with st.container(key="rev_summary"):
        st.html(f'<h3>{t("rev_summary")}</h3><p>{esc(r["summary"])}</p>')
    with st.container(key="rev_fix"):
        st.html(f'<h3>{t("rev_fix")}</h3>' + ("" if r["mistakes"] else f'<p>{t("rev_nofix")}</p>'))
        for i, m in enumerate(r["mistakes"]):
            st.html(f'<p class="wrong">{i + 1}. {esc(m["original"])}</p>')
            answer = st.text_input(t("rev_try"), key=f"fix_{a['id']}_{saved['last']}_{i}", max_chars=db.MAX_TEXT)
            if answer.strip():
                (st.success if same(answer, m["corrected"]) else st.warning)(t("rev_ok" if same(answer, m["corrected"]) else "rev_no"))
            with st.expander(t("rev_show")):
                st.html(f'<p><b>{esc(m["corrected"])}</b></p><p>{esc(m["why"])}</p>')
    for key, title, items in (
        ("rev_sound", "rev_sound", [(s["likely"], f'{t("rev_heard", x=s["heard"])} · {s["tip"]}') for s in r["sounds"]]),
        ("rev_phrases", "rev_phrases", [(x["phrase"], x["meaning"]) for x in r["phrases"]]),
    ):
        if items:
            with st.container(key=key):
                st.html(f"<h3>{t(title)}</h3>" + "".join(f"<p><b>{esc(x)}</b><br>{esc(y)}</p>" for x, y in items))
    st.caption(t("rev_note"))
    st.download_button(t("rev_save"), review_text(r), "gonggang-review.txt", key="rev_save", icon=":material/download:", on_click="ignore")


def cards_page():
    page_title("cards_title", "cards_sub")
    country = st.pills(t("phrase_lang"), list(PHRASE_LANGS), format_func=lambda c: PHRASE_LANGS[c][L], key="phrase_country", default="kr") or "kr"
    st.html(f'<div class="gg-cards three">{"".join(talk_card(c, country) for c in CARDS)}</div>')


def privacy_notice():
    db_region = (db.remote().region() or "-") if db.remote() else ""
    lines = "".join(f"<p>{t(k, n=db.CHAT_HOURS if k == 'priv_talk' else db.KEEP_DAYS, m=db.HIDE_REPORTS, r=db_region)}</p>" for k in ("priv_items", *(["priv_match"] if smtp_config() else []), "priv_talk", *(["priv_ai"] if ai_config() else []), "priv_use", "priv_keep", "priv_where", *(["priv_db"] if db.remote() else []), "priv_rights", "priv_law"))
    st.html(f'<section class="gg-priv"><h3>{t("priv_title")}</h3>{lines}</section>')


def footer():
    st.html(f'<div class="gg-foot">{t("footer_live" if S.live else "footer_demo")} {t("footer_mail") if smtp_config() else t("footer_mail_demo")}<br>© 2026 GongGang Global · {t("footer_name")}</div>')


# ---------- 그리기 ----------
css = Path(__file__).with_name("style.css").read_text(encoding="utf-8")
current = {"book": "match", "room": "appts", "review": "appts"}.get(S.page, S.page)
css += f".st-key-nav_{current} button p{{color:#1597DB!important;font-weight:800!important}}.st-key-nav_{current} button{{box-shadow:inset 0 -3px 0 -0px #29B6F6!important;border-radius:0!important}}"
css += f":root{{--font:{FONTS[L]};--wb:{'keep-all' if L == 'ko' else 'normal'}}}"
# 언어 선택 상자는 글자만 넣을 수 있어 국기 그림은 CSS로 붙인다. (이모지 국기는 윈도우에서 글자로 보인다)
css += f'.st-key-langbox [data-baseweb="select"]>div::before{{background-image:url("{art.flag_uri(LANG_FLAGS[L])}")}}'
for i, code in enumerate(LANGS, 1):
    css += f'body:has(.st-key-langbox [aria-expanded="true"]) [data-testid="stSelectboxVirtualDropdown"] li:nth-child({i})::before{{background-image:url("{art.flag_uri(LANG_FLAGS[code])}")}}'
st.html(f"<style>{css}</style>")
topbar()
reminder()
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
elif S.page == "room":
    room_page()
elif S.page == "review":
    review_page()
else:
    cards_page()
footer()
