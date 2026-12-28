# GongGang Global (공강 글로벌)

Turn a free 30 minutes between classes into a conversation with a student at a partner university.

"GongGang" (공강) is Korean for the gap between two classes. Built for Cosmo Hacks 2026, College+ division, theme *Tech for Student & Community Life*.

> Demo only. Every person, university and partnership in this app is fictional.

## The problem

Universities sign partnership agreements, but their students often have nowhere to meet. In our small survey of 10 students, 2 had ever talked with a student from a partner university, while 8 said they would join a 30-minute online chat if one were arranged. Ten people cannot represent all students, but the gap was enough to make us try this.

## What it does

1. **Profile**: university, interests, languages with levels, and weekly free time.
2. **Matches**: up to three partner-university students who share at least 30 free minutes with you in the next two weeks, with the reason for each match.
3. **Meeting**: confirm a 30-minute slot, shown in both local times, and get conversation cards in the languages you share.

## Run it

Requires Python 3.9 or later.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run app.py
```

Open http://localhost:8501/?lang=en for English. Click **Fill with demo profile** to follow the demo.

### Web version

`web/index.html` runs the same `app.py` inside the visitor's browser with [stlite](https://github.com/whitphx/stlite), so it needs no server. `vercel.json` publishes it as a static site. The app source is downloaded by the browser, so visitors can read it. To try it locally:

```bash
sh web/build.sh
python3 -m http.server 8600 --directory public
```

Tests:

```bash
.venv/bin/pip install pytest
.venv/bin/python -m pytest
```

## How matching works

- Weekly free time is converted to UTC for each actual date, so daylight saving time and date changes are handled.
- Students at non-partner universities, or with no shared 30 minutes, are left out. Times already booked by either student are hidden.
- Everyone else is scored: `0.6 × interests + 0.4 × language`.
  - Interests: the share of your interests that the other student also has.
  - Language: for the best shared language, the level of the weaker speaker (beginner 1/3, intermediate 2/3, advanced or native 1). No shared language scores 0.
- The conflict check and the save happen in one SQLite transaction, which prevents double booking.

| File | Role |
|---|---|
| `app.py` | Streamlit screens (Korean and English) |
| `gonggang/timeslots.py` | Time zone conversion and overlap search |
| `gonggang/matching.py` | Partner filter and scoring |
| `gonggang/db.py` | SQLite storage and booking |
| `gonggang/cards.py` | Pre-written conversation cards |
| `web/`, `vercel.json` | Browser-only web version |
| `gonggang/seed.py`, `catalog.py` | Fictional students, universities and options |

## Privacy and limits

- Web version: what you enter stays in your own browser and is not sent to a server.
- Version run with `streamlit run`: each visitor gets a separate data file, identified by the `space` value in the URL. Anyone with that URL can open the same data. Files older than 7 days are deleted when a new visitor arrives.
- University email verification is a mock. No email is sent and no address is collected.
- Because data is separate per visitor, real visitors are not matched with each other in this demo. A real service would need student verification, accounts, and reporting and blocking tools.

## Use of AI

Generative AI (Claude Code) was used to write the application code, tests, interface text, conversation cards and this README, based on a proposal prepared by the team. The app itself does not call any AI service.
