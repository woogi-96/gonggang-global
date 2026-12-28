"""미리 만든 대화 카드. 외부 API를 쓰지 않는다."""

TOPICS = {
    "kpop": {
        "ko": "요즘 가장 자주 듣는 K-pop 노래는 뭐예요?",
        "en": "Which K-pop song do you listen to most these days?",
        "ja": "最近いちばんよく聴くK-POPの曲は何ですか？",
        "zh": "你最近最常聽哪首K-pop歌曲？",
        "vi": "Dạo này bạn nghe bài K-pop nào nhiều nhất?",
    },
    "data": {
        "ko": "데이터로 풀어 보고 싶은 문제가 있어요?",
        "en": "Is there a problem you would like to solve with data?",
        "ja": "データを使って解決してみたい問題はありますか？",
        "zh": "有沒有你想用數據解決的問題？",
        "vi": "Có vấn đề nào bạn muốn giải quyết bằng dữ liệu không?",
    },
    "travel": {
        "ko": "친구가 놀러 오면 어디에 데려가고 싶어요?",
        "en": "Where would you take a friend who came to visit?",
        "ja": "友だちが遊びに来たら、どこに連れて行きたいですか？",
        "zh": "如果朋友來玩，你想帶他們去哪裡？",
        "vi": "Nếu bạn bè đến chơi, bạn muốn đưa họ đi đâu?",
    },
    "food": {
        "ko": "학교 근처에서 꼭 먹어 봐야 하는 음식은 뭐예요?",
        "en": "What food near your campus should everyone try?",
        "ja": "大学の近くで、ぜひ食べてほしいものは何ですか？",
        "zh": "你們學校附近有什麼一定要吃的美食？",
        "vi": "Gần trường bạn có món gì nhất định phải thử?",
    },
    "game": {
        "ko": "요즘 어떤 게임을 해요?",
        "en": "What games are you playing these days?",
        "ja": "最近どんなゲームをしていますか？",
        "zh": "你最近在玩什麼遊戲？",
        "vi": "Dạo này bạn chơi game gì?",
    },
    "sports": {
        "ko": "직접 하는 것과 보는 것 중 어떤 스포츠를 좋아해요?",
        "en": "Which sports do you like to play or watch?",
        "ja": "するのも見るのも含めて、どんなスポーツが好きですか？",
        "zh": "你喜歡做或看哪些運動？",
        "vi": "Bạn thích chơi hoặc xem môn thể thao nào?",
    },
    "film": {
        "ko": "최근에 본 영화나 드라마 중에 추천할 만한 게 있어요?",
        "en": "Have you seen a film or drama lately that you would recommend?",
        "ja": "最近見た映画やドラマで、おすすめはありますか？",
        "zh": "最近看過的電影或戲劇，有推薦的嗎？",
        "vi": "Gần đây bạn có xem phim nào hay để giới thiệu không?",
    },
    "campus": {
        "ko": "공강 시간에는 보통 뭐 해요?",
        "en": "What do you usually do between classes?",
        "ja": "空きコマの時間は、ふだん何をしていますか？",
        "zh": "沒課的空檔你通常做什麼？",
        "vi": "Lúc trống tiết bạn thường làm gì?",
    },
}

PHRASES = [
    {
        "ko": "안녕하세요, 만나서 반가워요.",
        "en": "Hi, nice to meet you.",
        "ja": "こんにちは、はじめまして。",
        "zh": "你好，很高興認識你。",
        "vi": "Xin chào, rất vui được gặp bạn.",
    },
    {
        "ko": "조금 천천히 말해 주세요.",
        "en": "Could you speak a little more slowly?",
        "ja": "もう少しゆっくり話してください。",
        "zh": "請說慢一點。",
        "vi": "Bạn nói chậm hơn một chút được không?",
    },
    {
        "ko": "한 번만 더 말해 줄래요?",
        "en": "Could you say that again?",
        "ja": "もう一度言ってもらえますか？",
        "zh": "可以再說一次嗎？",
        "vi": "Bạn nói lại một lần nữa được không?",
    },
    {
        "ko": "오늘 즐거웠어요. 또 이야기해요.",
        "en": "I enjoyed this. Let's talk again.",
        "ja": "今日は楽しかったです。また話しましょう。",
        "zh": "今天很開心，下次再聊。",
        "vi": "Hôm nay rất vui. Lần sau mình nói chuyện tiếp nhé.",
    },
]


def pick_topics(mine, theirs, count=3):
    """공통 관심사를 먼저 쓰고, 모자라면 상대의 관심사와 대학 생활로 채운다."""
    ordered = [i for i in mine if i in theirs] + list(theirs) + ["campus", "food", "travel"]
    return list(dict.fromkeys(ordered))[:count]


def card_languages(mine, theirs, shared):
    """카드에 함께 보여 줄 언어: 통하는 언어, 내가 가장 잘하는 언어, 상대가 가장 잘하는 언어."""
    order = [shared, max(mine, key=mine.get), max(theirs, key=theirs.get)]
    return [code for code in dict.fromkeys(order) if code]
