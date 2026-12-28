"""약속을 캘린더 파일(.ics)로 만든다. 시작 5분 전 알림이 들어 있어 앱을 닫아도 휴대폰 캘린더가 알려 준다.

[생성형 AI 사용 공개] 이 파일의 코드는 생성형 AI(Anthropic Claude, Claude Code)로 작성했다.
"""
from datetime import datetime, timedelta, timezone

LEAD_MINUTES = 5
LEAD = timedelta(minutes=LEAD_MINUTES)


def _esc(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r", "").replace("\n", "\\n")


def _fold(line):
    """한 줄은 75바이트를 넘지 않아야 한다. 글자 중간에서 자르지 않는다."""
    out, size = "", 0
    for ch in line:
        n = len(ch.encode())
        if size + n > 74:
            out, size = out + "\r\n ", 1
        out, size = out + ch, size + n
    return out


def event(uid, start, length, title, body, url, now=None):
    stamp = lambda d: f"{d.astimezone(timezone.utc):%Y%m%dT%H%M%SZ}"
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//GongGang Global//EN", "METHOD:PUBLISH", "BEGIN:VEVENT",
        f"UID:{uid}@gonggang-global", f"DTSTAMP:{stamp(now or datetime.now(timezone.utc))}",
        f"DTSTART:{stamp(start)}", f"DTEND:{stamp(start + length)}",
        f"SUMMARY:{_esc(title)}", f"DESCRIPTION:{_esc(body)}", f"URL:{url}",
        "BEGIN:VALARM", "ACTION:DISPLAY", f"TRIGGER:-PT{LEAD_MINUTES}M", f"DESCRIPTION:{_esc(title)}", "END:VALARM",
        "END:VEVENT", "END:VCALENDAR",
    ]
    return "".join(_fold(x) + "\r\n" for x in lines).encode()
