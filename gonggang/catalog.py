"""선택지 목록. 대학은 모두 가상이며 실제 협약과 관계없다. 라벨은 (한국어, 영어)."""

UNIVERSITIES = {
    "K": {"label": ("예시대학 K (한국)", "Example Univ. K (Korea)"), "tz": "Asia/Seoul"},
    "A": {"label": ("예시대학 A (일본)", "Example Univ. A (Japan)"), "tz": "Asia/Tokyo"},
    "B": {"label": ("예시대학 B (베트남)", "Example Univ. B (Vietnam)"), "tz": "Asia/Ho_Chi_Minh"},
    "C": {"label": ("예시대학 C (대만)", "Example Univ. C (Taiwan)"), "tz": "Asia/Taipei"},
    "D": {"label": ("예시대학 D (미국 동부)", "Example Univ. D (US East)"), "tz": "America/New_York"},
}

# 협약 관계(예시): K가 네 대학과 각각 협약을 맺었다고 가정한다.
PARTNERSHIPS = {frozenset(("K", other)) for other in "ABCD"}

INTERESTS = {
    "kpop": ("K-pop", "K-pop"),
    "data": ("데이터", "Data"),
    "travel": ("여행", "Travel"),
    "food": ("음식", "Food"),
    "game": ("게임", "Games"),
    "sports": ("스포츠", "Sports"),
    "film": ("영화·드라마", "Film & drama"),
    "campus": ("대학 생활", "Campus life"),
}

LANGUAGES = {
    "ko": ("한국어", "Korean"),
    "en": ("영어", "English"),
    "ja": ("일본어", "Japanese"),
    "zh": ("중국어(번체)", "Chinese (Traditional)"),
    "vi": ("베트남어", "Vietnamese"),
}

LEVELS = {
    1: ("초급", "Beginner"),
    2: ("중급", "Intermediate"),
    3: ("고급", "Advanced"),
    4: ("원어민", "Native"),
}


def are_partners(a, b):
    return frozenset((a, b)) in PARTNERSHIPS
