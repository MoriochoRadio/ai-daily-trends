<img src="docs/readme/banner_en.png" width="100%" alt="ai-daily-trends — a daily AI news feed, gathered and put into Korean. Solo automation project, Jun – Dec 2026, built with an AI coding tool (Claude). Site updated on 189 of 194 days, days without summaries went from 44 to 0 over the 82 editions since the fix, 32 automated tests. The right side shows the 2026-12-23 edition">

<div align="center">

[![Daily AI Trends](https://github.com/MoriochoRadio/ai-daily-trends/actions/workflows/daily.yml/badge.svg)](https://github.com/MoriochoRadio/ai-daily-trends/actions/workflows/daily.yml) ![Python](https://img.shields.io/badge/Python-standard_library-3776AB?logo=python&logoColor=white) ![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-once_a_day-2088FF?logo=githubactions&logoColor=white) ![GitHub Pages](https://img.shields.io/badge/GitHub_Pages-static_site-222222?logo=githubpages&logoColor=white) ![Groq](https://img.shields.io/badge/Groq-Korean_summaries-F55036)

**Live site → [moriochoradio.github.io/ai-daily-trends](https://moriochoradio.github.io/ai-daily-trends/)**

[한국어](README.md) | **English**

</div>

> [!IMPORTANT]
> A personal automation project built with an AI coding tool (Claude). Collecting, translating, summarizing and publishing are all automatic and no person picks or edits the items, so the Korean titles and summaries can be wrong and the original should be checked through the link on each item. What I did and what AI did are listed [below](#work-split-with-ai).

## At a glance

<table>
<tr><th width="130" align="left">Intent</th><td>Skim the day's AI news, scattered across several sites, on one screen with Korean titles and one-line summaries</td></tr>
<tr><th align="left">Period · Team</th><td>Jun – Dec 2026 · solo · personal automation project (first commit 2026-06-13, published automatically once a day since)</td></tr>
<tr><th align="left">Stack</th><td>Python 3 (standard library only) · GitHub Actions · GitHub Pages · Groq API (LLM service that writes the Korean titles · summaries) · HTML/CSS · JavaScript (no framework)</td></tr>
<tr><th align="left">My role</th><td><b>Set the topic and requirements, ran and checked the code made by the AI coding tool (Claude) before committing it, registered the key for the summary service (Groq) and set up GitHub Pages deployment</b></td></tr>
<tr><th align="left">Key results</th><td>Site updated on <b>189</b> of 194 days (2026-06-13 to 12-23)<br>After fixing 44 days with no Korean summaries, <b>all 82 editions</b> have every item summarized (2026-10-01 to 12-23)<br><b>32</b> automated tests pass · all 109 workflow runs since the last failure succeeded (2026-09-11 to 12-23)</td></tr>
</table>

<p align="center">
<a href="#1-why-i-built-it">Why I built it</a> ·
<a href="#2-what-it-does">What it does</a> ·
<a href="#3-how-i-built-it">How I built it</a> ·
<a href="#4-results-and-limits">Results and limits</a> ·
<a href="#5-review">Review</a> ·
<a href="#code-and-running-it">Code and running it</a>
</p>

## 1. Why I built it

AI news is posted across GitHub Trending, Hacker News, Reddit, YouTube and X, and most titles are in English. This repository gathers the day's items once a day, adds a Korean title and a one-line summary, and publishes them as a single page.

| Problem | Today | This project |
|---|---|---|
| **Scattered&nbsp;sources** | Five places have to be opened separately to see the day's items | Groups them by source on one screen, with 3 picks to read first on top |
| **English&nbsp;titles** | Titles and bodies are mostly in English | Adds a Korean title and a one-line summary, keeping the original title and link |
| **Daily&nbsp;repetition** | A person repeats the same check every day | GitHub Actions runs on a schedule, and publishes the originals as they are on days when summarizing fails |

## 2. What it does

Once a day GitHub Actions collects AI-related items from five places (GitHub Trending · Hacker News · 2 subreddits · 13 AI YouTube channels · X posts shared on Hacker News). It puts the titles into Korean, adds a one-line summary, builds a single `index.html` and publishes it to GitHub Pages.

<img src="docs/readme/screens_en.png" width="100%" alt="Four real screens of the 2026-12-23 edition (captured 2026-12-24, the site is in Korean). 1 Wide screen: source list on the left (all 29 · GitHub Trending 12 · Hacker News 8 · AI YouTube 9) with today's empty sources (Reddit · X), and on the right the date heading, 3 picks to read first and the GitHub Trending list. 2 Phone: the same screen with the source list turned into tabs on top. 3 One item: Korean title, original title, one-line summary, points and comment count. 4 Empty sources: the box at the bottom giving the reason Reddit and X have 0 items. The summary of the top repository in 1 and 2, openhackai/OpenHack (&quot;an AI hackathon platform&quot;), was made from the name alone and differs from the description on GitHub (a penetration-testing tool)">

| User | What they can do |
|---|---|
| **Someone skimming the day's news** | Read the 3 picks and the per-source lists with Korean titles · summaries, and jump to the original |
| **Someone looking for a topic** | Search titles · summaries with the `/` key, show one source only (the state stays in the address) |
| **Someone running the repository** | See which sources have 0 items and why, with a health check set to fail the workflow only when a person has to step in |

## 3. How I built it

GitHub Actions runs three scripts in order once a day (collect · summarize · build the page), commits the result and publishes it to GitHub Pages. It uses only the Python standard library with no third-party packages, and has no server or database.

```mermaid
flowchart LR
    R[Topic · requirements<br/>5 sources · Korean summaries] --> C
    K[Key · deployment setup<br/>Groq · GitHub Pages] --> S
    A[Scheduled run<br/>GitHub Actions] --> C[Collect<br/>collect.py]
    C --> S[Korean titles · summaries<br/>summarize.py · Groq]
    S --> B[Build the page<br/>build.py]
    B --> P[Commit · deploy<br/>GitHub Pages]
    K --> P
    P --> H[Health check<br/>health job]
    classDef mine fill:#FFFFFF,stroke:#C8322B,stroke-width:3px,color:#C8322B
    classDef plain fill:#FFFFFF,stroke:#9AA0A8,stroke-width:1px,color:#2B3038
    class R,K mine
    class A,C,S,B,P,H plain
```

<p align="center"><sub>Thick red border = parts I decided or set up myself · gray = automated steps built with the AI coding tool</sub></p>

### Work split with AI

| | Work |
|---|---|
| **AI&nbsp;coding&nbsp;tools** | Code for collecting · summarizing · building the page, the workflow, tests, the screen rules document, diagnosing and fixing breakages (26 of the 27 non-bot commits carry `Co-Authored-By: Claude`; the other one is a merge commit) |
| **Me** | Set the topic and requirements, ran and checked the AI-made code before committing it, issued the Groq key and registered it as a repository secret (a hidden setting value), set up GitHub Pages deployment |

<img src="docs/readme/history_en.png" width="100%" alt="The 194 days of publishing (2026-06-13 to 12-23) drawn as one cell per date. In the scheduled run row only 4 of 192 runs are red (07-04 to 06, 09-10). The Korean summaries row is empty for the 14 days of 07-31 to 08-13 and the 44 days of 08-18 to the morning of 09-30 (42 editions), and full after that. The YouTube videos row has 0 to 5 per day for the 21 days of 10-27 to 11-16 and 9 every day for the 35 days from 11-17. The Reddit posts row is at 0 from 11-18. Below, the fix dates are marked: 08-14 (moved to Groq), 09-30 (automatic model choice · health check), 11-16 (channel IDs fixed · retry · carry-over)">

<p align="center"><sub>Even on days when the top row (run result) is a success, the rows below (what was actually filled in) can be empty · counted through the 2026-12-23 edition and run</sub></p>

<table>
<tr><th width="90" align="left">Situation</th><td>When the free summary model in use was retired, there were no Korean summaries for 44 days, from 2026-08-18 to the morning of 09-30. Because the page is published with the originals even when summarizing fails, 43 of the 44 scheduled runs in that period ended as a success.</td></tr>
<tr><th align="left">Action</th><td>It was fixed with the AI coding tool as follows. The model name is no longer fixed and each run looks up the models available and picks one, the number of days summaries have been empty is written to <code>data/health.json</code>, and a health-check step (the <code>health</code> job) was added that fails on 3 days in a row without summaries · a rejected key · no usable model (on 2026-11-16, all YouTube channels failing 3 days in a row was added as a condition).</td></tr>
<tr><th align="left">Result</th><td><b>All 82 editions</b> from 2026-10-01 to 12-23 have a summary on every item. The <code>health</code> job has not yet actually failed and sent a notice, so whether the notice arrives is unconfirmed.</td></tr>
</table>

## 4. Results and limits

| Item | Result |
|---|---|
| Site updates | **189** of 194 days (2026-06-13 to 12-23). The 5 missing days: 2 deploy failures · 1 commit failure · 2 scheduled runs that started late and rolled over to the next date |
| Workflow runs | 188 of 192 scheduled runs succeeded · all 18 manual runs succeeded (through the 2026-12-23 run). All 109 runs since the last failure (2026-09-10) succeeded |
| Korean summaries | Days with none: 07-03 alone · the 14 days of 07-31 to 08-13 · the 44 days of 08-18 to the morning of 09-30 (calendar days; all 42 editions in between had none) → since the fix, **all 82 editions** have every item summarized |
| YouTube videos | 8 of the 13 channels had been entered with another channel's ID; after correcting them, retrying only the channels that failed and reusing a video fetched within the last 7 days for channels that still fail (carry-over), all 35 editions have 9 videos (0 to 5 per day in the 21 days before) |
| Automated tests | **32** pass (page 12 · collection retries · carry-over · health record 20), run without network access |

> [!WARNING]
> **Limits** — No person checks the collected items or the Korean summaries. For GitHub repositories the description text has never been collected (the reading rule no longer matches GitHub's page), so summaries are made from the name alone (the top item in the banner and the screens above, openhackai/OpenHack, is summarized as "an AI hackathon platform", while its description on GitHub, as read on 2026-12-24, is a penetration-testing tool). Whether an item is about AI is decided only by whether one of 20 words appears in the text, which also lets through things like the 'ai' in 'paint'; Reddit has had 0 items in all 34 editions from 2026-11-18 to 12-23 with no check that reports it; and the schedule is 05:23 (Korea time) while the median actual start of the last 30 runs through 2026-12-23 is 11:40. 'Run succeeded' in the table above means the workflow ran to the end, not that every source and summary was filled in.

## 5. Review

The design that kept publishing even when summarizing failed hid that same failure for 44 days, and since then **whether the run succeeded and whether the content was filled in are recorded separately**. As of 2026-12-23 the same kind of gap remains in the repository descriptions (never collected) and Reddit (0 items in 34 editions).

**If I did it again**, I would put a check that inspects per-source counts and empty descriptions · summaries before publishing on every source from the start.

## Code and running it

| Location | Contents |
|---|---|
| [`scripts/collect.py`](scripts/collect.py) | Collects from the five places → `data/data.json` |
| [`scripts/summarize.py`](scripts/summarize.py) | Korean titles · summaries (Groq, skipped when there is no key) |
| [`scripts/build.py`](scripts/build.py) | `data/data.json` → a single `index.html` (CSS · JS included) |
| [`tests/`](tests/) | 32 tests for the page · collection retries · carry-over · health record |
| [`.github/workflows/daily.yml`](.github/workflows/daily.yml) | Scheduled run · commit · deploy · health check |
| [`data/`](data/) · [`index.html`](index.html) | Collected data · health record · the published page, rewritten by the workflow every day |

```bash
python3 scripts/collect.py              # collect (needs internet)
python3 scripts/summarize.py            # Korean titles · summaries (skipped without GROQ_API_KEY)
python3 scripts/build.py                # build index.html
python3 -m unittest discover -s tests   # tests (no network needed)
```

Only Python 3 is needed and there are no packages to install (on Windows use `py -3` instead of `python3`). A Groq key (`GROQ_API_KEY`) is needed only for the Korean titles · summaries.

## More

| Document | Contents |
|---|---|
| [Full&nbsp;project&nbsp;notes](docs/프로젝트_기록.md) | The entire previous README (how each source is collected · technical choices Q&A · how to run a fork, in Korean) |
| [Screen&nbsp;rules](design-system/ai-daily-trends/MASTER.md) | Rules for color · type · structure · states, with a checklist (in Korean) |
| [Three&nbsp;earlier&nbsp;screens](https://github.com/MoriochoRadio/ai-daily-trends/tags) | 3 tags that keep the state before each screen rework on 2026-12-16 to 17 |

<sub>Data sources: GitHub Trending · Hacker News (Algolia API) · Reddit RSS · YouTube channel RSS · X posts shared on Hacker News · Korean titles and summaries are made by an LLM and can be wrong · MIT License</sub>
