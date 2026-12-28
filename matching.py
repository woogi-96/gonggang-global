"""매칭 로직. 화면(Streamlit)과 무관한 순수 함수만 둔다.

프로필 -> 가능 시간을 UTC로 변환 -> 30분 이상 겹치는 상대만 후보
-> 관심사 일치 60% + 언어 수준 적합도 40% -> 상위 3명

[생성형 AI 사용 공개]
- 이 파일의 코드는 생성형 AI(Anthropic Claude, Claude Code)로 작성했다.
- 매칭 자체는 AI가 아니라 아래 규칙 계산이며, 실행 중 AI를 호출하지 않는다.
"""
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

UTC = timezone.utc
HOME_TZ = "Asia/Seoul"
ZONES = {"kr": HOME_TZ, "jp": "Asia/Tokyo", "cn": "Asia/Shanghai", "tw": "Asia/Taipei", "vn": "Asia/Ho_Chi_Minh", "th": "Asia/Bangkok"}
SLOT = timedelta(minutes=30)
HORIZON_DAYS = 14  # 오늘부터 2주 안의 날짜만 본다

LEVELS = ["beginner", "intermediate", "advanced"]
LEVEL_FIT = {0: 1.0, 1: 0.8, 2: 0.4}  # 수준 차이(단계) -> 적합도


def to_utc_ranges(days, start, end, tz, now):
    """매주 반복되는 현지 시간대(요일 0=월)를 앞으로 2주 동안의 UTC 구간으로 바꾼다."""
    zone = ZoneInfo(tz)
    first = now.astimezone(zone).date()
    out = []
    for i in range(-1, HORIZON_DAYS + 1):
        d = first + timedelta(days=i)
        if d.weekday() in days:
            s = datetime.combine(d, start, zone).astimezone(UTC)
            e = datetime.combine(d, end, zone).astimezone(UTC)
            if e > s:
                out.append((s, e))
    return out


def overlap_slots(mine, theirs, now):
    """겹치는 구간에서 바로 약속할 수 있는 30분 칸의 시작 시각(UTC) 목록."""
    slots = set()
    for a, b in mine:
        for c, d in theirs:
            s, e = max(a, c), min(b, d)
            while s + SLOT <= e:
                if s > now:
                    slots.add(s)
                s += SLOT
    return sorted(slots)


def score(my_interests, my_level, partner):
    common = [i for i in my_interests if i in partner["interests"]]
    interest = 60 * len(common) / len(my_interests) if my_interests else 0
    gap = abs(LEVELS.index(my_level) - LEVELS.index(partner["level"]))
    level = 40 * LEVEL_FIT[gap]
    return {
        "score": round(interest + level),
        "interest_pts": round(interest),
        "level_pts": round(level),
        "common": common,
    }


def recommend(profile, partners, now=None, top=3):
    now = now or datetime.now(UTC)
    mine = to_utc_ranges(profile["days"], profile["start"], profile["end"], ZONES[profile.get("country", "kr")], now)
    results = []
    for p in partners:
        if p["country"] == profile.get("country", "kr"):
            continue  # 다른 나라 학생끼리 만나는 서비스다
        theirs = to_utc_ranges(
            p["days"], time.fromisoformat(p["start"]), time.fromisoformat(p["end"]), p["tz"], now
        )
        # 상대가 이미 다른 약속을 잡은 시간은 뺀다.
        slots = [s for s in overlap_slots(mine, theirs, now) if all(abs(s - b) >= SLOT for b in p.get("busy", []))]
        if slots:
            results.append({"partner_id": p["id"], "slots": slots, **score(profile["interests"], profile["level"], p)})
    results.sort(key=lambda r: (-r["score"], r["slots"][0], r["partner_id"]))
    return results[:top]
