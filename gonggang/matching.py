"""협약대학 학생 중 시간이 겹치는 사람을 점수순으로 추천한다."""
from dataclasses import dataclass

from .catalog import UNIVERSITIES, are_partners
from .timeslots import meeting_starts

INTEREST_WEIGHT = 0.6
LANGUAGE_WEIGHT = 0.4
TOP_N = 3


@dataclass
class Match:
    student: dict
    score: float
    interest_score: float
    language_score: float
    common_interests: list
    language: str  # 함께 쓰기 가장 좋은 언어. 없으면 None
    starts: list


def interest_fit(mine, theirs):
    """내 관심사 가운데 상대와 겹치는 비율."""
    common = [i for i in mine if i in theirs]
    return (len(common) / len(mine) if mine else 0.0), common


def language_fit(mine, theirs):
    """공통 언어마다 둘 중 낮은 수준을 보고, 가장 잘 통하는 언어를 고른다.

    초급 1/3, 중급 2/3, 고급 이상 1. 공통 언어가 없으면 0.
    """
    shared = [(min(level, theirs[code]), code) for code, level in mine.items() if code in theirs]
    if not shared:
        return 0.0, None
    level, code = max(shared, key=lambda pair: pair[0])
    return min(level, 3) / 3, code


def recommend(me, students, now, busy=None):
    """(추천 목록, 시간이 안 맞아 제외된 협약대학 학생 수)를 돌려준다.

    busy는 {학생 id: [이미 잡힌 약속의 시작 시각]}이다.
    """
    busy = busy or {}
    matches, excluded = [], 0
    for other in students:
        if other["id"] == me["id"] or not are_partners(me["university"], other["university"]):
            continue
        starts = meeting_starts(
            me["slots"], UNIVERSITIES[me["university"]]["tz"],
            other["slots"], UNIVERSITIES[other["university"]]["tz"],
            now, busy.get(me["id"], []) + busy.get(other["id"], []),
        )
        if not starts:
            excluded += 1
            continue
        interest, common = interest_fit(me["interests"], other["interests"])
        language, code = language_fit(me["languages"], other["languages"])
        score = INTEREST_WEIGHT * interest + LANGUAGE_WEIGHT * language
        matches.append(Match(other, score, interest, language, common, code, starts))
    matches.sort(key=lambda m: (-m.score, m.starts[0], m.student["id"]))
    return matches[:TOP_N], excluded
