<div align="center">

# 🤖 AI Daily Trends

🇰🇷 [한국어](README.md) · 🇬🇧 English

**An automated dashboard that gathers the hottest topics in AI worldwide onto a single screen every morning, with Korean summaries**

It automatically collects from GitHub Trending, Hacker News, Reddit, AI YouTube channels, and trending social posts, adds a **one-line Korean summary** to each item, and refreshes daily at 06:00 KST (Korea Standard Time).

[![Daily AI Trends](https://github.com/MoriochoRadio/ai-daily-trends/actions/workflows/daily.yml/badge.svg)](https://github.com/MoriochoRadio/ai-daily-trends/actions/workflows/daily.yml)
[![Live Site](https://img.shields.io/badge/Live-moriochoradio.github.io-22C55E?logo=githubpages&logoColor=white)](https://moriochoradio.github.io/ai-daily-trends/)
[![License: MIT](https://img.shields.io/badge/License-MIT-334155.svg)](LICENSE)

### 👉 **[See it live — moriochoradio.github.io/ai-daily-trends](https://moriochoradio.github.io/ai-daily-trends/)**

</div>

---

## ✨ Features

- **Fully automated** — collects and summarizes data, then builds and deploys the site every day with no human involvement.
- **🇰🇷 Korean titles + key summaries** — each item's title is shown translated into Korean in large type (with the original alongside in smaller type), plus a one-sentence Korean summary of "what it is and why it matters". (Free LLM — Groq, model auto-selected)
- **AI-focused curation** — keyword filters keep only AI/LLM/agent-related content.
- **🔍 Search, source filters, theme toggle** — instantly search all items by keyword (press `/` to focus), filter by source (GitHub, HN, Reddit, YouTube, social), and switch between dark/light themes (saved in the browser). The search term and chosen source stay in the URL (`?q=…&src=…`), so they survive a refresh or a shared link. The three picks at the top call out today's most-starred repository, the top-scoring HN story and the newest video, and on HN items the comment count is the link to the discussion. These features are **progressive enhancement with lightweight vanilla JS** — with JS disabled, all content still displays.
- **5 sources in one place** — GitHub, Hacker News, Reddit, YouTube, and X (Twitter) on a single screen. No more visiting each site separately.
- **Static site** — the build output is a single dependency-free `index.html`. Fast, and hosted for free.
- **Responsive + accessible** — works from mobile to desktop; respects `prefers-reduced-motion`, keyboard focus, and more.

## 📊 Data Sources

| Source | Collection method | Content |
|------|-----------|------|
| **GitHub Trending** | HTML scraping (daily / python / jupyter) | Today's most-starred AI repositories |
| **Hacker News** | [Algolia HN Search API](https://hn.algolia.com/api) | Key AI discussions from the front page |
| **Reddit** | Public RSS feeds (`r/LocalLLaMA`, `r/MachineLearning`) | Trending community posts |
| **YouTube** | Channel RSS feeds (curated AI/tech channels) | Latest videos from international channels (Two Minute Papers, Lex Fridman, Karpathy, Fireship, etc.) plus Korean channels (Andeul Engineering, Jocoding, TeddyNote, Bbanghyung's Developing Country) |
| **Trending Social** | X/Twitter links extracted from HN | Trending threads from influencers and researchers |

> **Korean summaries:** Every collected item gets a one-sentence Korean summary from the [Groq](https://console.groq.com) free tier (`GROQ_API_KEY` secret). Free models are retired every few months, so the model name is not hard-coded: each run picks a live model from Groq's model list. If summarization fails, the site still builds with the original text (graceful), and a final `health` job fails — so GitHub emails the owner — **only when a human needs to act** (rejected key, no usable model, three days in a row without summaries, or three days in a row with every YouTube channel failing).
>
> **Reddit note:** Reddit blocks unauthenticated JSON endpoints and shared CI IPs (403/429), so collection was stabilized with browser headers + public RSS + retries/backoff. If one subreddit is blocked, round-robin merging lets the other sources fill the gap.
>
> **YouTube note:** channel RSS feeds often return 404/5xx even for healthy channels (the same feed flips between 200 and 404), so only the failed channels are retried in rounds (about 95 s of waiting at most), and a channel that still fails keeps its previously fetched video, shown with its real publish date and marked as carried over. A bad day no longer empties the section; an alert fires only when every channel fails three days in a row (feed URL/format change suspected). Channels live in `YT_CHANNELS` in `collect.py` as `(channel_id, display name, @handle)`; verify the ID via the canonical URL of the `youtube.com/@handle` page.

## 🎨 Design System

The page is laid out like a **feed reader**. On wide screens the source list with item counts sits on the left (click a source to show only it) and the day's feed on the right; on phones the source list becomes a tab row at the top. It follows the "headline first, source quietly" approach of news aggregators such as Hacker News, GeekNews, GitHub Trending, Techmeme and hckrnws. Rules live in [`design-system/ai-daily-trends/MASTER.md`](design-system/ai-daily-trends/MASTER.md).

| Item | Choice |
|------|------|
| **Structure** | Date heading → three picks worth reading first (side by side) → sources that have items: GitHub (rank + today's-stars bar) · HN (points · comments) · YouTube (thumbnails) etc. → sources that are empty today |
| **Colors** | Neutral surfaces + one cobalt `#2F5BD3` (selection, the #1 repo's star bar, link hover) · light and dark |
| **Typography** | `Pretendard Variable` only, `tabular-nums` for figures |
| **States** | update time shown as today/yesterday with a notice when collection has stalled for two days, carried-over videos marked "이전 수집분", empty sources folded into one line each at the bottom with the reason, a skipped summary step shows "요약 없음(원문 표시)", no-results search state, visited titles dimmed |

## 🏗️ How It Works

```
            ┌────────────────────── GitHub Actions (daily at 06:00 KST) ──────────────────────┐
            │                                                                                  │
  collect.py ──► summarize.py ──► data/data.json ──► build.py ──► index.html ──► Pages deploy
 (5-source collection) (Korean summaries) (collected/summarized data) (rendering) (static site) (auto publish)
```

1. **`collect.py`** — collects AI-related content from the 5 sources and saves it to `data/data.json`
2. **`summarize.py`** — adds a Korean key summary (`summary_ko`) to each item via Groq (model auto-selected)
3. **`build.py`** — renders `data.json` into an `index.html` styled with the design system
4. **GitHub Actions** — runs the steps above daily, commits the results, and deploys to Pages

## 🧭 Why It's Built This Way — Technical Choices Q&A

**Q. Why a serverless static site?**
A. For a dashboard whose data changes once a day, per-request rendering is waste. Producing a single finished `index.html` at build time means zero server/DB cost, instant loading, and effectively a single point of failure: GitHub Pages.

**Q. Why GitHub Actions?**
A. Cron scheduling, the execution environment, and deployment (Pages) are all handled in one place for free, and results are committed, so the data history is tracked too. Concurrency serializes runs in case a delayed scheduled run overlaps a manual one, and transient Pages outages are absorbed by deploy retries.

**Q. Why Groq, and why isn't the model pinned?**
A. It started on GitHub Models (gpt-4o-mini, callable with just `GITHUB_TOKEN`), which shut down on 2026-07-30; the Groq replacement `llama-3.3-70b-versatile` was then retired on 2026-08-16, and summaries silently stayed empty for 44 days. Because free models disappear like this, the model is not hard-coded: every run picks from Groq's model list in preference order and falls through to the next candidate on model errors. The free tier is plenty for one-sentence summaries, and the site still builds with the original text if it fails.

**Q. Why only the Python standard library?**
A. RSS/JSON parsing and HTML rendering are perfectly doable with `urllib`, `re`, and `json`. Removing dependencies eliminates the install step in CI, and locally you only need Python. For a pipeline that runs every day, fewer breakable parts is the right trade.

**Q. Why no frontend framework?**
A. The content is already complete at build time, so a runtime framework has nothing to do. Extras like search, filters, and themes are layered on as progressive enhancement with lightweight vanilla JS, so all content still displays with JS disabled.

**Q. Why RSS for Reddit instead of the API?**
A. Because Reddit blocks unauthenticated JSON endpoints and shared CI IPs (403/429). Collection was stabilized with public RSS + browser headers + retries/backoff, and if one subreddit is blocked, round-robin merging lets the other sources fill the gap.

## 📁 Project Structure

```
.
├── index.html                       # Built website (auto-generated)
├── data/data.json                   # Collected data
├── scripts/
│   ├── collect.py                   # Data collection (GitHub · HN · Reddit · YouTube · social)
│   ├── summarize.py                 # Adds Korean key summaries (Groq, model auto-selected)
│   └── build.py                     # Renders data.json → index.html
├── tests/                           # Network-free unit tests (unittest)
├── design-system/
│   └── ai-daily-trends/MASTER.md    # Applied design system (source of truth)
└── .github/workflows/daily.yml      # Daily automated collection · build · deploy
```

## 💻 Running Locally

> All you need is Python 3.x. There are no external library dependencies.

```bash
python3 scripts/collect.py     # Collect the latest data (requires internet)
python3 scripts/summarize.py   # Add Korean summaries (optional — needs GROQ_API_KEY, see below)
python3 scripts/build.py       # Generate index.html
# Open the generated index.html in a browser
python3 -m unittest discover -s tests   # Tests (no network needed)
```

- **The summarization step is optional.** Without a key it's skipped automatically and the build uses the original text. To see summaries locally, set the `GROQ_API_KEY` environment variable (and `GROQ_MODEL` to pin a specific model).
- In a network-restricted environment, skip collection and just run `python3 scripts/build.py` against the existing `data/data.json`.

## 🚀 Deployment (Already Automated)

This repository is already deployed via **GitHub Actions + GitHub Pages**.

- Data refreshes and the site redeploys automatically every day at **06:00 KST**.
- To refresh immediately: **Actions tab → Daily AI Trends → Run workflow**

To run your own fork:

1. Fork/clone the repository and push it to your GitHub
2. Set **Settings → Pages → Source** to **GitHub Actions**
3. Done — it refreshes automatically every day from then on

## 🛠️ Tech Stack

- **Language:** Python 3 (standard library only — `urllib`, `re`, `json`)
- **Frontend:** Pure HTML/CSS + lightweight vanilla JS (generated at build time · no external runtime dependencies · search/filters/theme as progressive enhancement)
- **Summarization LLM:** [Groq](https://console.groq.com) free tier — model auto-selected on each run (`GROQ_API_KEY`)
- **CI/CD:** GitHub Actions
- **Hosting:** GitHub Pages
- **Design:** feed-reader layout (see `design-system/`, redesigned 2026-12 · previous versions at tags `pre-redesign-2026-12-16`, `pre-redesign2-2026-12-16`)

> **Note:** The first version (2026-06) used a spec generated by the [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) skill (slate dark + green, Bento Grid); it is preserved at tag `pre-redesign-2026-12-16`.

## 📄 License

[MIT](LICENSE) — free to use, modify, and distribute.

---

<div align="center">
<sub>Auto-refreshed daily · Data sources: GitHub Trending, Hacker News, Reddit, X</sub>
</div>
