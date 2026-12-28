[![GongGang Global home screen](media/cover.png)](https://gonggang-global.streamlit.app/?lang=en)

# GongGang Global (공강 글로벌)

**Turn a free 30 minutes between classes into a conversation with a student at a partner university.**

- Live demo: https://gonggang-global.streamlit.app/?lang=en
- Built for Cosmo Hacks 2026, College+ division
- Theme: *Tech for Student & Community Life*
- [한국어 설명으로 이동](#한국어-설명)

> The suggested partners you see at first are fictional samples. Matching between real students is built in and opens only when the app can send verification emails (see [Matching real students](#matching-real-students)).

## See it in action

These are recordings of the app running in real browsers. For the test calls, drawn characters were used as the camera picture instead of real people.

**Book a 30-minute meetup and choose chat or video**

![Booking a meetup and choosing a video call](media/booking.gif)

**Chat: two browsers talking in the same room (AI help off)**

![Two browsers chatting in one room](media/chat.gif)

**Video call: two browsers connected directly (AI help off)**

![Two browsers in a video call](media/video.gif)

## Contents

[Why "GongGang"?](#why-gonggang) · [The problem](#the-problem) · [Our approach](#our-approach) · [Features](#features) · [Try the demo](#try-the-demo) · [How matching works](#how-matching-works) · [Matching real students](#matching-real-students) · [Run it yourself](#run-it-yourself) · [Project structure](#project-structure) · [Privacy and security](#privacy-and-security) · [Limits and next steps](#limits-and-next-steps) · [Use of AI](#use-of-ai)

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
| Profile | University, country, interests, free days and hours, language level |
| Matching | Up to three partners who share at least 30 free minutes, with the score and shared interests shown |
| Real student matching | Students who verified a university email and agreed to be shown can send each other requests. A meetup is booked when the other person accepts |
| Report and block | Available on every real student's card, request, meetup and room |
| Time zones | Every meetup is shown in both local times |
| Chat or video | Choose how to talk when you book. Choosing video shows a reminder that it is most stable on Wi-Fi |
| Meetup room | Each meetup has its own chat or video room. Matched students meet there directly. For a sample partner, send the invite link to one other person |
| AI chat help (optional) | Shows a message in the partner's language with the original below it. If you write in a language you are learning, it suggests a corrected sentence with a short explanation that only you see |
| Conversation review (optional) | After a chat or call: a summary, your own mistakes to rewrite, words that may need pronunciation practice, and useful phrases |
| Five-minute alert | A calendar file with an alert 5 minutes before, plus an on-screen and browser alert while the app is open |
| Double-booking check | A meetup that overlaps one you already have is refused |
| Talk cards | Six topics with a phrase in Korean, Simplified Chinese, Traditional Chinese, Japanese, Vietnamese or Thai |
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
5. In **My meetups**, open the room and send the invite link to a friend, or open it in another browser. Both of you enter a name and join. For video, both press **Turn on camera and start**.
6. Open **Talk cards** for conversation starters.

## How matching works

1. Your free time (in your country's time) and each partner's free time (their local time) are converted to UTC for each actual date in the next two weeks.
2. Partners in your own country or without at least 30 shared minutes are left out, and so are times that have passed or that a real student has already booked.
3. Everyone else is scored out of 100:

   | Part | Points |
   |---|---|
   | Interests | 60 × (shared interests ÷ interests you chose) |
   | Language level | 40 for the same level, 32 for one step apart, 16 for two steps apart |

4. The three highest scores are shown.

Example: you chose K-pop and data at intermediate level. Yuki likes both and is advanced, so the score is 60 + 32 = 92.

This is a fixed calculation, not AI, so the same profile always gets the same scores.

## Matching real students

1. Verify a university email with a 6-digit code.
2. Save your profile with a nickname and PIN.
3. Choose **Match with real students** and agree to what other students will see: nickname, university name, email domain, country, interests, language level and shared free time.
4. From then on you see real students instead of the samples. Only students who joined can see each other.
5. Send a request for a shared 30 minutes. The other person accepts or declines in **My meetups**.
6. Once accepted, the room opens only for those two people. An invite link does not work there.

Rules that keep it fair and safer:

- One verified email address can join with one profile at a time.
- You can have five requests waiting at once, and cannot ask again after a decline until that time has passed.
- Blocking hides both people from each other and cancels what was between them. It still holds if someone deletes their profile and signs up again with the same email.
- Reports are emailed to the operator. Reports from three different students stop matching for that account.

Without the `[smtp]` setting below, only sample partners are shown, because the app cannot check who is a student.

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

### AI translation, corrections and review (optional)

These features call the Claude API, which is paid by use. Without a key the app works as a normal chat and says the AI features are not set up. To turn them on, add this to `.streamlit/secrets.toml` (ignored by Git), or paste it into the app's Secrets setting on Streamlit Community Cloud:

```toml
[ai]
api_key = "your Anthropic API key"
# Optional
# model = "claude-opus-5-6"
# daily_limit = 500
```

`daily_limit` caps the number of AI calls per day (UTC) for the whole app, because anyone with the address can use it. Set a spending limit in the Anthropic Console as well.

In a video call, each browser turns its own microphone into text with its built-in speech recognition, so this part needs Chrome or Safari.

### Video calls across strict networks (optional)

Calls connect two browsers directly and use a public STUN server to find the route. Some company, campus or mobile networks block this. A TURN relay server fixes it: add its details to the same secrets file described below.

```toml
[turn]
urls = "turn:turn.example.com:3478"
username = "user"
credential = "password"
```

### Sending verification codes (optional)

Without mail settings the app runs in demo mode: it checks only the address format and says so on screen. To send real codes, create `.streamlit/secrets.toml` (ignored by Git), or paste the same text into the app's Secrets setting on Streamlit Community Cloud:

```toml
[smtp]
host = "smtp.gmail.com"
port = 465
user = "sender@example.com"
password = "app password"
# Optional: where reports go (default: sender, then user)
# report_to = "operator@example.com"
```

Never commit this file.

### Permanent storage with Supabase (needed before opening to real students)

Without this setting the app keeps its data in a local SQLite file, which a hosting server can erase when it restarts. With it, everything is stored in a Supabase (Postgres) database.

1. Create a project at [supabase.com](https://supabase.com) and keep the database password.
2. Press **Connect** at the top of the project page, choose **Transaction pooler**, and copy the connection string. Do not use the direct connection: on the free plan it needs IPv6.
3. Add this to the same secrets file. Leave `[YOUR-PASSWORD]` in the address as it is and put the password on its own line, so special characters need no conversion.

```toml
[database]
url = "postgresql://postgres.abcdefgh:[YOUR-PASSWORD]@aws-0-region.pooler.supabase.com:6543/postgres"
password = "database password"
```

The app creates its tables by itself on the first start. They go into a separate `gonggang` schema, which Supabase's automatic public API does not expose by default, with row level security switched on. Connections always use encryption.

If the address is set but the database cannot be reached, the app shows a notice instead of quietly switching to the local file. Existing SQLite data is not copied over.

On the free plan, Supabase pauses a project after a week without activity and does not include backups.

To run the tests against Postgres, set `DATABASE_URL` and a `DATABASE_SCHEMA` whose name ends in `_test`. The tests delete everything in that schema.

## Project structure

Built with Python, Streamlit, and SQLite or Postgres (Supabase). Matching, booking, chat and video use no paid API. Only the optional AI features do.

| File | Role |
|---|---|
| `app.py` | Screens and user flow |
| `ai.py` | Optional translation, corrections and review through the Claude API |
| `matching.py` | Time zone conversion, overlap search and scoring |
| `db.py` | Storage: sample partners, profiles and PIN login, requests, meetups, blocks and reports |
| `pg.py` | Connection layer that lets `db.py` use Postgres |
| `call/`, `notify/` | Browser parts for video calls (WebRTC) and alerts |
| `ics.py` | Calendar file with a 5-minute alert |
| `mail.py` | University address check and code delivery |
| `i18n.py` | Text in four languages and talk cards |
| `art.py`, `style.css`, `static/` | SVG drawings, styling and the banner image |
| `test_app.py` | Tests for matching, requests and blocking, storage, mail, AI requests (against a fake server), translations and screens |

## Privacy and security

- **Saving is optional.** Your profile is saved only if you agree and choose "Save profile". Matching works without it, and you can delete a saved profile at any time.
- **PIN.** Stored as a salted hash, never as plain text. Five wrong tries lock the profile for 15 minutes. A lost PIN cannot be recovered.
- **Email.** Only academic addresses (`.edu`, `.edu.xx`, `.ac.xx`) are accepted. The address is used to send the code and is not saved. If you save a profile after verifying, the email domain and a keyed hash of the address are kept to prevent duplicate accounts and to make blocks and reports work. Codes expire after 10 minutes or five wrong tries, and sending is rate-limited.
- **Student matching.** Off until you agree separately, and you can stop at any time. Other students never see your email address or the ID that opens your meetups. Report and block records are kept for up to 180 days after a profile is deleted.
- **Where data is kept.** In the app's own SQLite file, or in your Supabase project when `[database]` is set. The privacy notice in the app then names Supabase and the region.
- **Meetups.** Saved under a random ID in the `sid` part of the URL. Anyone with that full URL can see and cancel those meetups, so share the address without it.
- **Rooms.** A room between matched students admits only those two. For a sample partner's room, the invite link contains a random 128-bit ID. Anyone with the link can enter while the second seat is free, so send it only to someone you trust. You can replace the link at any time, which also clears the chat.
- **Chat.** Names and messages are stored on the server and are due for deletion 24 hours after the meetup ends.
- **Video.** Picture and sound go directly between the two browsers and are not recorded. Setting up the call shares each person's IP address with the other device and a Google STUN server.
- **AI help.** Off unless a person agrees when joining a room. Only the text of people who agreed is sent to Anthropic in the United States, without their names. Anthropic may keep it for 30 days. Speech is turned into text only if both people agree, and the browser's maker (such as Google or Apple) may process the sound. Transcripts and reviews are due for deletion with the chat.
- **Notice.** The home page has a privacy notice that refers to Korean and overseas data protection laws. It is a draft and has not been legally reviewed.

## Limits and next steps

- Real student matching was tested with two browsers and a stand-in for the mail server, not yet with real students or real verification emails.
- University names are typed by students. Only the email domain is verified, and the app does not check whether two universities are partners.
- A verified email shows that someone can use a university address. It does not prove identity or age.
- New requests are shown in the app only. There is no email or push message yet.
- There is no operator screen for reviewing reports or lifting a stop.
- Video may not connect on some networks without a TURN server.
- AI features were tested with a fake API server and simulated speech, not yet with the real API or real voices. AI output can be wrong.
- Pronunciation hints are guesses from speech recognition text, not a pronunciation score.
- Browser alerts work only while the app is open. The calendar alert works even when it is closed. Email alerts are not included yet.
- Without the `[database]` setting, data can be lost when the hosting server restarts.
- On Supabase, booking, chat, video and keeping a meetup across an app restart were checked with sample partners. Real student matching, simultaneous requests and an outage were tested only on a local Postgres 16 server.
- A few universities use other domains and are not covered.
- Translations and talk cards have not been checked by native speakers.

## Use of AI

Generative AI (Anthropic Claude, through Claude Code) was used to write the code, styling, SVG drawings, translations, talk cards, fictional profiles, privacy notice and this README. The team provided the proposal, survey, UI mockup and the banner image. While running, the app calls Claude only for the optional AI chat help and conversation review, and only when a key is set. Matching does not use AI.

---

# 한국어 설명

**수업과 수업 사이 비는 30분을, 자매대학 학생과의 대화로 바꾸는 서비스입니다.**

- 시연 주소: https://gonggang-global.streamlit.app
- Cosmo Hacks 2026 College+ 부문 출품작
- 처음 보이는 추천 상대는 가상 예시입니다. 실제 학생 매칭은 인증 메일을 보낼 수 있게 설정했을 때만 열립니다.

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
- **실제 학생 매칭:** 학교 메일을 인증하고 공개에 동의한 학생끼리 신청을 주고받고, 상대가 수락하면 약속이 잡힙니다. 방에는 두 사람만 들어갈 수 있습니다.
- **신고와 차단:** 차단하면 서로 보이지 않고, 같은 메일로 다시 가입해도 풀리지 않습니다. 서로 다른 학생 3명이 신고하면 매칭이 멈춥니다.
- **약속:** 양쪽 현지 시각을 확인하고 채팅이나 화상을 골라 확정합니다. 이미 있는 약속과 겹치면 막습니다.
- **채팅방과 화상방:** 약속마다 방이 생기고, 초대 링크를 받은 한 사람과 대화할 수 있습니다. 화상은 두 브라우저를 직접 연결하며 녹화하지 않습니다.
- **AI 번역과 교정 (선택):** 한국어로 쓰면 상대에게는 상대의 언어로 보이고 원문도 함께 보입니다. 배우는 언어로 쓰다 틀리면 고친 문장과 이유를 쓴 사람에게만 보여 줍니다.
- **대화 복습 (선택):** 채팅이나 화상이 끝나면 대화 요약, 다시 써 볼 문장, 발음을 확인해 볼 말, 오늘의 표현을 보여 줍니다.
- **5분 전 알림:** 캘린더에 추가하면 앱을 닫아도 5분 전에 알려 줍니다. 앱을 열어 두면 화면과 브라우저 알림으로도 알려 줍니다.
- **대화카드:** 6가지 주제와 한국어, 중국어 간체·번체, 일본어, 베트남어, 태국어 표현을 제공합니다.
- **학교 메일 인증:** 대학 주소로 6자리 인증번호를 보냅니다. 메일 설정이 없으면 주소 형식만 확인하는 시연 모드로 동작합니다.
- **프로필 저장:** 동의한 경우에만 저장하고, 다음에 닉네임과 6자리 PIN으로 불러옵니다.
- **4개 언어 화면:** 한국어, 중국어, 영어, 일본어

## 매칭 방식

1. 내 가능 시간(내 나라 시간)과 상대의 현지 시간을 UTC로 바꿉니다.
2. 앞으로 2주 안에 30분 이상 겹치는 다른 나라 상대만 남기고, 지난 시간과 실제 학생이 이미 약속을 잡은 시간은 뺍니다.
3. 관심사 60점 = 60 × (공통 관심사 수 ÷ 내가 고른 관심사 수)
4. 언어 40점 = 수준이 같으면 40, 한 단계 차이면 32, 두 단계 차이면 16
5. 점수가 높은 3명을 추천합니다. AI가 아닌 정해진 계산입니다.

## 실행

macOS에서는 `run.command`를 더블클릭하거나 위의 [Run it yourself](#run-it-yourself) 명령을 실행합니다.

데이터를 계속 보관하려면 Supabase 접속 주소와 비밀번호를 Secrets의 `[database]`에 넣습니다. 방법은 위의 [Permanent storage with Supabase](#permanent-storage-with-supabase-needed-before-opening-to-real-students)에 있습니다.

AI 기능은 Anthropic API 키를 Secrets의 `[ai]`에 넣었을 때만 켜지며, 쓴 만큼 요금이 나갑니다. 설정 방법은 위의 [AI translation, corrections and review](#ai-translation-corrections-and-review-optional)에 있습니다.

## 개인정보와 한계

- PIN은 해시로만 저장하고, 학교 메일 주소는 저장하지 않습니다. 인증한 뒤 프로필을 저장하면 메일 도메인과 주소를 알아볼 수 없게 바꾼 값을 저장해 중복 참여, 차단, 신고 확인에 씁니다. PIN을 5번 틀리면 15분 동안 잠깁니다.
- `sid`가 든 주소를 공유하면 그 약속을 다른 사람이 보고 취소할 수 있습니다.
- `[database]` 설정이 없으면 서버가 다시 시작될 때 저장한 데이터가 지워질 수 있습니다. 설정하면 Supabase 데이터베이스에 저장합니다.
- 실제 Supabase에서는 예시 상대로 예약, 채팅, 화상, 앱 재시작 뒤 약속 유지를 확인했습니다. 실제 학생 매칭, 동시 요청, 연결 끊김은 이 컴퓨터의 Postgres 16으로만 시험했습니다. 무료 요금제는 일주일 동안 쓰지 않으면 멈추고 백업이 없습니다.
- 실제 학생 매칭은 브라우저 두 개와 가짜 메일 발송으로 시험했고, 실제 학생과 실제 인증 메일로는 아직 시험하지 못했습니다.
- 학교 이름은 본인이 적은 것이며 메일 도메인만 확인합니다. 두 학교가 자매대학인지는 확인하지 않습니다. 메일 인증이 신원이나 나이를 증명하지는 않습니다.
- 새 신청은 앱 안에서만 알려 주고, 신고를 검토하는 운영자 화면은 아직 없습니다.
- 채팅 글은 약속이 끝나고 24시간이 지나면 삭제 대상이 됩니다.
- AI 도움은 방에 들어갈 때 동의한 사람의 글만 미국의 Anthropic에 보내며, 이름은 보내지 않습니다. 화상에서는 두 사람이 모두 동의했을 때만 말을 글자로 바꿉니다.
- AI 기능은 가짜 API 서버와 흉내 낸 음성으로만 시험했고, 실제 API와 목소리로는 아직 시험하지 못했습니다. 발음 안내는 음성 인식 결과로 짐작한 것이며 평가 점수가 아닙니다.
- 화상은 네트워크에 따라 연결되지 않을 수 있습니다. 이때는 중계(TURN) 서버가 필요합니다.
- 개인정보 안내는 법률 검토를 받지 않은 초안이고, 번역은 원어민 검수를 거치지 않았습니다.

## 생성형 AI 사용 공개

코드, 화면 스타일, SVG 그림, 번역, 대화카드, 가상 인물, 개인정보 안내, 이 문서는 Anthropic Claude(Claude Code)로 작성했습니다. 기획서, 설문, UI 목업, 배너 그림은 제작자가 제공했습니다. 앱은 실행 중에 AI 번역·교정·복습을 켰을 때만 Claude를 호출하며, 매칭에는 AI를 쓰지 않습니다.
