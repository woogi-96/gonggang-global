"""주간 가능 시간을 UTC로 바꿔 30분 이상 겹치는 구간을 찾는다.

가능 시간(slot)은 (요일, 시작 분, 끝 분) 튜플이다. 요일은 월=0 … 일=6,
분은 현지 자정부터 센 값이고 끝은 1440(24:00)까지 쓸 수 있다.
같은 "화 14:00"도 서머타임에 따라 UTC가 달라지므로, 고정 시차를 더하지 않고
실제 날짜마다 변환한다.
"""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

UTC = timezone.utc
MEETING = timedelta(minutes=30)
HORIZON_DAYS = 14


def _at(day, minutes, tz):
    day = day + timedelta(days=minutes // 1440)
    local = datetime(day.year, day.month, day.day, minutes % 1440 // 60, minutes % 60, tzinfo=tz)
    return local.astimezone(UTC)


def to_utc_intervals(slots, tz_name, now, days=HORIZON_DAYS):
    """now 전후의 가능 시간을 UTC 구간 목록으로 펼치고, 이어진 구간은 합친다."""
    tz = ZoneInfo(tz_name)
    today = now.astimezone(tz).date()
    found = []
    for offset in range(-1, days + 2):
        day = today + timedelta(days=offset)
        for weekday, start, end in slots:
            if day.weekday() == weekday:
                found.append((_at(day, start, tz), _at(day, end, tz)))
    merged = []
    for start, end in sorted(found):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged


def overlaps(a, b):
    """정렬된 두 구간 목록에서 30분 이상 겹치는 부분만 돌려준다."""
    result, i, j = [], 0, 0
    while i < len(a) and j < len(b):
        start, end = max(a[i][0], b[j][0]), min(a[i][1], b[j][1])
        if end - start >= MEETING:
            result.append((start, end))
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return result


def meeting_starts(slots_a, tz_a, slots_b, tz_b, now, busy=(), days=HORIZON_DAYS):
    """두 학생이 앞으로 잡을 수 있는 30분 약속의 시작 시각(UTC) 목록."""
    limit = now + timedelta(days=days)
    starts = []
    for start, end in overlaps(
        to_utc_intervals(slots_a, tz_a, now, days), to_utc_intervals(slots_b, tz_b, now, days)
    ):
        while start + MEETING <= end:
            is_free = all(abs(start - taken) >= MEETING for taken in busy)
            if now < start <= limit and is_free:
                starts.append(start)
            start += MEETING
    return starts
