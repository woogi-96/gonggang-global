# GongGang Global (공강 글로벌)

**Turn a free 30 minutes between classes into a conversation with a student at a partner university.**

- Live demo: https://gonggang-global.streamlit.app/?lang=en
- Built for Cosmo Hacks 2026, College+ division
- Theme: *Tech for Student & Community Life*
- [한국어 설명으로 이동](#한국어-설명)

> This is a demo. Every person, university and partnership shown in the app is fictional.

## Contents

[Why "GongGang"?](#why-gonggang) · [The problem](#the-problem) · [Our approach](#our-approach) · [Features](#features) · [Try the demo](#try-the-demo) · [How matching works](#how-matching-works) · [Run it yourself](#run-it-yourself) · [Project structure](#project-structure) · [Privacy and security](#privacy-and-security) · [Limits and next steps](#limits-and-next-steps) · [Use of AI](#use-of-ai)

## Why "GongGang"?

**GongGang (공강, 空講)** is an everyday word on Korean campuses. It means the empty time between one class and the next. *Gong* (空) means "empty" and *gang* (講) means "lecture".

Korean university students build their own timetables, so a day often has a gap of an hour or two in the middle. It is too short to go home and too long to just wait. Students have a word for it because it is such a familiar part of campus life: they eat, nap, study or meet friends "during gonggang". English has no single everyday word that carries the same feeling. "Free period" or "gap between classes" comes close.

We kept the Korean word on purpose:

- **It names the exact moment we want to use.** The service is built around the gap itself, not around evenings or weekends.
- **It sets the size of the commitment.** Thirty minutes fits inside a gonggang, so meeting someone new does not need a big plan.
- **It is a first piece of culture to share.** Explaining what "gonggang" means is already a conversation starter.

"Global" is the other half of the idea: a small gap in a Korean timetable can overlap with a gap in Tokyo, Hanoi or Taipei.

## The problem

Universities sign partnership agreements with universities abroad, but the students often have no place to talk to each other.

We asked 10 university students:

| Question | Answer |
|---|---|
| Have you ever talked with a student from a partner university? | 2 of 10 had |
| Why not? | There was no platform to reach them |
| Would you join a 30-minute online exchange if one were arranged? | 8 of 10 would |

Ten people cannot represent all students. Still, the gap between interest and experience was enough to make us try this.

A platform alone would not remove two other obstacles: working out the time difference, and starting a conversation in a foreign language. So the app also calculates shared time and offers talk cards.

## Our approach

Language exchange apps such as Tandem and HelloTalk connect people broadly. GongGang Global is narrower in two ways:

1. **Who:** students at partner universities.
2. **When:** a confirmed 30-minute slot that fits both students' free time.

## Features

| Feature | What it does |
|---|---|
| Profile | University, interests, free days and hours, language level |
| Matching | Up to three partners who share at least 30 free minutes, with the score and shared interests shown |
| Time zones | Every meetup is shown in both local times |
| Chat or video | Choose how to talk. Choosing video shows a reminder that it is most stable on Wi-Fi |
| Double-booking check | A meetup that overlaps one you already have is refused |
| Talk cards | Six topics with a phrase in Japanese, Vietnamese, Simplified Chinese, Traditional Chinese, Thai or Korean |
| University email check | Sends a 6-digit code to academic addresses, or runs in demo mode without mail settings |
| Saved profile | Optional. Load it next time with a nickname and a 6-digit PIN |
| Four languages | Korean, Chinese, English and Japanese interface |

## Try the demo

1. Open the [live demo](https://gonggang-global.streamlit.app/?lang=en). A sample profile is already filled in: K-pop and data, free on Tuesday and Thursday from 14:00 to 14:30 Korea time.
2. Look at the three suggested partners:

   | Partner | Korea time | Partner's local time |
   |---|---|---|
   | Yuki, Japan | Tue 14:00–14:30 | Tue 14:00–14:30 |
   | Linh, Vietnam | Thu 14:00–14:30 | Thu 12:00–12:30 |
   | Yu-en, Taiwan | Tue 14:00–14:30 | Tue 13:00–13:30 |

3. Choose **Book 30 minutes** for Yuki, pick chat or video, and confirm.
4. Try to book Yu-en at the same time. The app refuses because the two meetups overlap.
5. Open **Talk cards** for conversation starters.

## How matching works

1. Your free time (Korea time) and each partner's free time (their local time) are converted to UTC for each actual date in the next two weeks.
2. Partners who do not share at least 30 minutes are left out, and so are times that have already passed.
3. Everyone else is scored out of 100:

   | Part | Points |
   |---|---|
   | Interests | 60 × (shared interests ÷ interests you chose) |
   | Language level | 40 for the same level, 32 for one step apart, 16 for two steps apart |

4. The three highest scores are shown.

Example: you chose K-pop and data at intermediate level. Yuki likes both and is advanced, so the score is 60 + 32 = 92.

This is a fixed calculation, not AI, so the same profile always gets the same scores.

## Run it yourself

Requires Python 3.9 or later.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

On macOS you can also double-click `run.command`.

Run the tests:

```bash
.venv/bin/python -m unittest
```

### Sending verification codes (optional)

Without mail settings the app runs in demo mode: it checks only the address format and says so on screen. To send real codes, create `.streamlit/secrets.toml` (ignored by Git), or paste the same text into the app's Secrets setting on Streamlit Community Cloud:

```toml
[smtp]
host = "smtp.gmail.com"
port = 465
user = "sender@example.com"
password = "app password"
```

Never commit this file.

## Project structure

Built with Streamlit, SQLite and Python. No paid API is used.

| File | Role |
|---|---|
| `app.py` | Screens and user flow |
| `matching.py` | Time zone conversion, overlap search and scoring |
| `db.py` | SQLite storage, fictional partners, saved profiles and PIN login |
| `mail.py` | University address check and code delivery |
| `i18n.py` | Text in four languages and talk cards |
| `art.py`, `style.css` | SVG drawings and styling |
| `test_app.py` | Tests for matching, storage, mail, translations and screens |

## Privacy and security

- **Saving is optional.** Your profile is saved only if you agree and choose "Save profile". Matching works without it, and you can delete a saved profile at any time.
- **PIN.** Stored as a salted hash, never as plain text. Five wrong tries lock the profile for 15 minutes. A lost PIN cannot be recovered.
- **Email.** Only academic addresses (`.edu`, `.edu.xx`, `.ac.xx`) are accepted. The address is used to send the code and is not saved. Codes expire after 10 minutes or five wrong tries, and sending is rate-limited.
- **Meetups.** Saved under a random ID in the `sid` part of the URL. Anyone with that full URL can see and cancel those meetups, so share the address without it.
- **Notice.** The home page has a privacy notice that refers to Korean and overseas data protection laws. It is a draft and has not been legally reviewed.

## Limits and next steps

- Partners are fictional. Visitors are not matched with each other.
- Chat and video are recorded as a choice, but no real chat room or video link is created.
- Data is kept in a local SQLite file and can be lost when the hosting server restarts. A real service needs an external database.
- Email verification is optional and does not restrict matching. A few universities use other domains and are not covered.
- A real service would also need reporting and blocking tools.
- Translations and talk cards have not been checked by native speakers.

## Use of AI

Generative AI (Anthropic Claude, through Claude Code) was used to write the code, styling, SVG drawings, translations, talk cards, fictional profiles, privacy notice and this README. The team provided the proposal, survey and UI mockup. The app itself does not call any AI service while running.

---

# 한국어 설명

**수업과 수업 사이 비는 30분을, 자매대학 학생과의 대화로 바꾸는 서비스입니다.**

- 시연 주소: https://gonggang-global.streamlit.app
- Cosmo Hacks 2026 College+ 부문 출품작
- 화면의 인물, 대학, 협약은 모두 가상입니다.

## 기획 의도

### 왜 "공강"인가요?

**공강(空講)** 은 수업과 수업 사이에 비는 시간을 뜻하는, 한국 대학생들이 일상에서 쓰는 말입니다. 한국 대학생은 시간표를 직접 짜기 때문에 하루 중간에 한두 시간이 비는 일이 많습니다. 집에 다녀오기에는 짧고 그냥 기다리기에는 긴 시간입니다. 학생들은 이때 밥을 먹거나, 쉬거나, 과제를 하거나, 친구를 만납니다.

영어에는 이 느낌을 그대로 담은 한 단어가 없습니다. 그래서 번역하지 않고 "GongGang"을 이름으로 썼습니다.

- **쓰려는 순간을 정확히 가리킵니다.** 저녁이나 주말이 아니라, 이미 비어 있는 시간을 씁니다.
- **부담의 크기를 알려 줍니다.** 30분은 공강 안에 들어가므로 새로운 사람을 만나는 데 큰 결심이 필요하지 않습니다.
- **그 자체로 첫 대화 주제가 됩니다.** "공강이 무슨 뜻이야?"라는 질문에서 문화 교류가 시작됩니다.

여기에 "Global"을 붙여, 한국 시간표의 작은 빈칸이 도쿄, 하노이, 타이베이 학생의 빈칸과 만난다는 뜻을 담았습니다.

### 어떤 문제를 풀고 싶었나요?

해외 자매대학과 협약이 있어도 학생끼리 소통할 곳이 없어 교류로 이어지기 어렵습니다. 대학생 10명에게 물었더니 자매대학 학생과 교류해 본 사람은 2명이었지만, 30분 온라인 교류가 잡히면 참여하겠다는 사람은 8명이었습니다. 소규모 설문이라 전체 대학생을 대표하지는 않습니다.

시차 계산과 외국어 대화의 부담도 남기 때문에, 겹치는 시간 계산과 대화카드를 함께 제공합니다.

## 주요 기능

- **매칭:** 30분 이상 시간이 겹치는 상대를 최대 3명 추천하고, 점수와 공통 관심사를 보여 줍니다.
- **약속:** 양쪽 현지 시각을 확인하고 채팅이나 화상을 골라 확정합니다. 이미 있는 약속과 겹치면 막습니다.
- **대화카드:** 6가지 주제와 일본어, 베트남어, 중국어 간체·번체, 태국어, 한국어 표현을 제공합니다.
- **학교 메일 인증:** 대학 주소로 6자리 인증번호를 보냅니다. 메일 설정이 없으면 주소 형식만 확인하는 시연 모드로 동작합니다.
- **프로필 저장:** 동의한 경우에만 저장하고, 다음에 닉네임과 6자리 PIN으로 불러옵니다.
- **4개 언어 화면:** 한국어, 중국어, 영어, 일본어

## 매칭 방식

1. 내 가능 시간(한국 시간)과 상대의 현지 시간을 UTC로 바꿉니다.
2. 앞으로 2주 안에 30분 이상 겹치는 상대만 남기고, 이미 지난 시간은 뺍니다.
3. 관심사 60점 = 60 × (공통 관심사 수 ÷ 내가 고른 관심사 수)
4. 언어 40점 = 수준이 같으면 40, 한 단계 차이면 32, 두 단계 차이면 16
5. 점수가 높은 3명을 추천합니다. AI가 아닌 정해진 계산입니다.

## 실행

macOS에서는 `run.command`를 더블클릭하거나 위의 [Run it yourself](#run-it-yourself) 명령을 실행합니다.

## 개인정보와 한계

- PIN은 해시로만 저장하고, 학교 메일 주소는 저장하지 않습니다. PIN을 5번 틀리면 15분 동안 잠깁니다.
- `sid`가 든 주소를 공유하면 그 약속을 다른 사람이 보고 취소할 수 있습니다.
- 시연 서버가 다시 시작되면 저장한 데이터가 지워질 수 있습니다.
- 실제 채팅방이나 화상 링크는 만들어지지 않으며, 이용자끼리 매칭되지는 않습니다.
- 개인정보 안내는 법률 검토를 받지 않은 초안이고, 번역은 원어민 검수를 거치지 않았습니다.

## 생성형 AI 사용 공개

코드, 화면 스타일, SVG 그림, 번역, 대화카드, 가상 인물, 개인정보 안내, 이 문서는 Anthropic Claude(Claude Code)로 작성했습니다. 기획서, 설문, UI 목업은 제작자가 제공했습니다. 앱은 실행 중에 생성형 AI를 호출하지 않습니다.
