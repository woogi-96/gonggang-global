"""학교 메일 인증: 학교 주소인지 확인하고 6자리 인증번호를 메일로 보낸다.

메일 계정 정보는 코드에 두지 않고 Streamlit Secrets의 [smtp]에서만 읽는다.
주소와 인증번호는 DB에 저장하지 않는다.

[생성형 AI 사용 공개] 이 파일의 코드는 생성형 AI(Anthropic Claude, Claude Code)로 작성했다.
"""
import hashlib
import re
import secrets
import smtplib
import ssl
import threading
import time
from email.message import EmailMessage

# 대학이 쓰는 주소: .edu, .edu.xx(베트남·대만 등), .ac.xx(한국·일본·태국 등)
SCHOOL = re.compile(r"[a-z0-9._%+-]{1,64}@(?:[a-z0-9-]+\.)+(?:edu|edu\.[a-z]{2}|ac\.[a-z]{2})")
CODE_MINUTES = 10
TRIES = 5


def is_school(email):
    return bool(SCHOOL.fullmatch(email))


class Limiter:
    """메일 폭탄에 쓰이지 않게 발송 횟수를 제한한다. 주소는 해시로만, 메모리에만 둔다."""

    def __init__(self, gap=60, per_hour=3, per_day=100):
        self.gap, self.per_hour, self.per_day = gap, per_hour, per_day
        self.sent, self.lock = [], threading.Lock()

    def allow(self, email, now=None):
        now = now or time.time()
        key = hashlib.sha256(email.encode()).hexdigest()
        with self.lock:
            self.sent = [(k, s) for k, s in self.sent if now - s < 86400]
            mine = [s for k, s in self.sent if k == key and now - s < 3600]
            if len(self.sent) >= self.per_day or len(mine) >= self.per_hour or (mine and now - mine[-1] < self.gap):
                return False
            self.sent.append((key, now))
            return True


def new_ticket(now=None):
    return {"code": f"{secrets.randbelow(10**6):06d}", "until": (now or time.time()) + CODE_MINUTES * 60, "left": TRIES}


def check(ticket, typed, now=None):
    """'ok', 'wrong', 'expired' 중 하나. 틀릴 때마다 남은 횟수를 줄인다."""
    if (now or time.time()) > ticket["until"] or ticket["left"] <= 0:
        return "expired"
    if secrets.compare_digest(ticket["code"].encode(), typed.strip().encode()):
        return "ok"
    ticket["left"] -= 1
    return "wrong" if ticket["left"] else "expired"


def send(cfg, to, subject, body):
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, cfg.get("sender", cfg["user"]), to
    msg.set_content(body)
    host, port, tls = cfg["host"], int(cfg.get("port", 465)), ssl.create_default_context()
    if port == 465:
        server = smtplib.SMTP_SSL(host, port, timeout=15, context=tls)
    else:
        server = smtplib.SMTP(host, port, timeout=15)
    with server:
        if port != 465:
            server.starttls(context=tls)
        server.login(cfg["user"], cfg["password"])
        server.send_message(msg)
