# GongGang Global (공강 글로벌)

Turn a free 30 minutes between classes into a conversation with a student at a partner university.

"GongGang" (공강) is Korean for the gap between two classes. Built for Cosmo Hacks 2026, College+ division, theme *Tech for Student & Community Life*.

Live demo: https://gonggang-global.streamlit.app/?lang=en

> Demo only. Every person, university and partnership in this app is fictional.

## The problem

Universities sign partnership agreements, but their students often have nowhere to meet. In our small survey of 10 students, 2 had ever talked with a student from a partner university, while 8 said they would join a 30-minute online chat if one were arranged. Ten people cannot represent all students, but the gap was enough to make us try this.

## What it does

1. **Profile**: interests, free days and hours, and language level.
2. **Matches**: up to three students who share at least 30 free minutes with you in the next two weeks, with the reason for each match.
3. **Meetup**: confirm a 30-minute slot, shown in both local times.
4. **Talk cards**: ready-made topics with a phrase in your partner's language.

The interface is available in Korean, Chinese, English and Japanese.

## Run it

Requires Python 3.9 or later.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

Tests:

```bash
.venv/bin/python -m unittest
```

### Sending verification codes

Create `.streamlit/secrets.toml` locally (it is ignored by Git), or paste the same text into the app's Secrets setting on Streamlit Community Cloud:

```toml
[smtp]
host = "smtp.gmail.com"
port = 465
user = "sender@example.com"
password = "app password"
```

Never commit this file.

## How matching works

- Your free time (Korea time) and each partner's free time (their local time) are converted to UTC for each actual date in the next two weeks.
- Partners with no shared 30 minutes are left out.
- Everyone else is scored out of 100:
  - Interests, 60 points: the share of your interests that the partner also has.
  - Language level, 40 points: full marks for the same level, 80% for one step apart, 40% for two steps.
- A new meetup is refused if it overlaps one you already have.

| File | Role |
|---|---|
| `app.py`, `style.css`, `art.py` | Streamlit screens, styling and SVG drawings |
| `matching.py` | Time zone conversion, overlap search and scoring |
| `mail.py` | University address check and code delivery |
| `db.py` | SQLite storage and fictional partners |
| `i18n.py` | Text in four languages and talk cards |

## Privacy and limits

- The profile you enter is not saved to the database. Only confirmed meetups are saved, under a random ID in the `sid` part of the URL. Anyone with that full URL can see and cancel those meetups.
- University email verification accepts only academic addresses (`.edu`, `.edu.xx`, `.ac.xx`) and sends a 6-digit code. The address is not saved. A few universities use other domains and are not covered.
- Without mail settings the app runs in demo mode: it checks only the address format and says so on screen. Verification is optional and does not restrict matching.
- Visitors are matched with fictional students, not with each other. A real service would need student verification, accounts, and reporting and blocking tools.
- Translations and talk cards have not been checked by native speakers.

## Use of AI

Generative AI (Claude Code) was used to write the code, styling, SVG drawings, translations, talk cards, fictional profiles and this README, based on a proposal and a UI mockup provided by the team. The app itself does not call any AI service.

---

# 한국어 안내

자매대학 학생끼리 서로 가능한 30분을 찾아 주는 교류 매칭 시연 앱입니다. Streamlit, SQLite, Python으로 만들었고 유료 API는 쓰지 않습니다.

**실행** (macOS): `run.command`를 더블클릭하거나 위의 "Run it" 명령을 실행합니다.

**매칭 방식**

1. 내 가능 시간(한국 시간)과 상대의 현지 시간을 UTC로 바꿉니다.
2. 앞으로 2주 안에 30분 이상 겹치는 상대만 남기고, 이미 지난 시간은 뺍니다.
3. 관심사 60점 = 60 × (공통 관심사 수 ÷ 내가 고른 관심사 수)
4. 언어 40점 = 수준이 같으면 40, 한 단계 차이면 32, 두 단계 차이면 16
5. 점수가 높은 3명을 추천합니다.

**데이터**

- 화면의 인물과 대학은 모두 가상 예시입니다.
- 임의 세션 번호, 상대 번호, 약속 시각만 저장합니다. 학교, 이메일, 관심사는 저장하지 않습니다.
- `sid`가 든 주소를 공유하면 그 약속 목록도 보이고 취소할 수 있습니다.
- 학교 메일 인증은 대학 주소(`.edu`, `.edu.xx`, `.ac.xx`)로 6자리 인증번호를 보냅니다. 메일 설정이 없으면 주소 형식만 확인하는 시연 모드로 동작합니다.

**생성형 AI 사용 공개**

- 코드, 화면 스타일, SVG 그림, 번역 초안, 대화 카드, 가상 인물, 이 문서는 Anthropic Claude(Claude Code)로 작성했습니다.
- 기획서와 UI 목업 이미지는 제작자가 제공했습니다.
- 앱은 실행 중에 생성형 AI를 호출하지 않습니다. 번역과 외국어 표현은 원어민 검수를 거치지 않았습니다.
