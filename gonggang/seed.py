"""데모용 가상 학생. 모든 인물과 대학은 가상이다."""

MON, TUE, WED, THU, FRI = range(5)


def slot(day, start, end):
    def minutes(text):
        hour, minute = text.split(":")
        return int(hour) * 60 + int(minute)
    return (day, minutes(start), minutes(end))


# 프로필 화면의 "데모 값 채우기"가 넣는 한국 학생
DEMO_PROFILE = {
    "nickname": "Minji", "university": "K", "interests": ["kpop", "data"],
    "languages": {"ko": 4, "en": 2},
    "slots": [slot(TUE, "14:00", "14:30"), slot(THU, "14:00", "14:30")],
}

STUDENTS = [
    # 기획안 데모 시나리오의 세 명
    {"nickname": "Haru", "university": "A", "interests": ["kpop", "data", "travel"],
     "languages": {"ja": 4, "ko": 2, "en": 2}, "slots": [slot(TUE, "14:00", "14:30")]},
    {"nickname": "Linh", "university": "B", "interests": ["kpop", "food"],
     "languages": {"vi": 4, "ko": 3}, "slots": [slot(THU, "12:00", "12:30")]},
    {"nickname": "Wei", "university": "C", "interests": ["data", "game"],
     "languages": {"zh": 4, "en": 3}, "slots": [slot(TUE, "13:00", "13:30")]},
    # 시간은 겹치지만 점수가 낮아 3명 안에 들지 않는 학생
    {"nickname": "Mai", "university": "B", "interests": ["food", "sports"],
     "languages": {"vi": 4, "en": 1}, "slots": [slot(TUE, "12:00", "13:00")]},
    # 관심사는 맞지만 시간이 겹치지 않아 제외되는 학생
    {"nickname": "Sora", "university": "A", "interests": ["kpop", "data"],
     "languages": {"ja": 4, "en": 3}, "slots": [slot(WED, "10:00", "11:00")]},
    {"nickname": "Alex", "university": "D", "interests": ["data", "film", "campus"],
     "languages": {"en": 4, "ko": 1}, "slots": [slot(MON, "20:00", "21:30"), slot(THU, "19:00", "20:00")]},
    # 상대 대학 학생으로 볼 때 추천될 한국 학생
    {"nickname": "Jun", "university": "K", "interests": ["travel", "game", "campus"],
     "languages": {"ko": 4, "en": 3, "ja": 1},
     "slots": [slot(TUE, "10:00", "12:00"), slot(FRI, "09:00", "11:00"), slot(WED, "10:00", "12:00")]},
]
