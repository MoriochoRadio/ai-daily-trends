#!/usr/bin/env python3
"""data/data.json 을 읽어 그날의 AI 소식 피드(index.html)를 생성한다.

화면은 피드 리더 구조다: 왼쪽(모바일은 위쪽 탭)에 항목이 있는 소스 목록과 건수, 오른쪽에 날짜 · 먼저 볼 만한 것 3건 ·
소스별 목록(GitHub 저장소 순위 + 오늘 받은 별 막대, HN 글 + 점수 · 댓글, 유튜브 썸네일, Reddit · X 글).
그날 비어 있는 소스는 맨 아래 "오늘 비어 있는 소스" 묶음에 이유와 함께 한 줄씩 적는다.
각 항목에는 summarize.py 가 붙인 한국어 제목(title_ko)·요약(summary_ko)이 있으면 함께 보여 주고,
원문 제목은 그 아래 작게 적는다. 콘텐츠는 전부 빌드 타임에 렌더링되고, 런타임 JS 는
점진적 향상(검색 · 소스 골라 보기 · 주소에 상태 남기기 · 갱신 시각 '오늘/어제' 표시와 멈춤 안내 · 테마 · 맨 위로)만 맡는다.
디자인 규칙: design-system/ai-daily-trends/MASTER.md
"""
import datetime
import html
import json
import pathlib
import re
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE_URL = "https://moriochoradio.github.io/ai-daily-trends/"
REPO_URL = "https://github.com/MoriochoRadio/ai-daily-trends"

# 소스 정의: (id, 섹션 제목, 탭 라벨, 설명, 빈 날 제목, 빈 날 이유)
SOURCES = [
    ("github", "GitHub 트렌딩", "GitHub", "일간 Trending에 오른 AI·ML 저장소, 오늘 받은 별 순",
     "오늘 수집된 저장소가 없습니다", "GitHub Trending 페이지를 읽지 못했거나 AI 관련 저장소가 없었습니다."),
    ("hn", "Hacker News", "HN", "프론트페이지에 오른 AI 관련 글, 점수 순",
     "오늘 수집된 글이 없습니다", "프론트페이지에 AI 관련 글이 없었습니다."),
    ("reddit", "Reddit", "Reddit", "r/LocalLLaMA, r/MachineLearning 화제 글",
     "오늘 수집된 글이 없습니다", "Reddit이 자동 수집 접근을 막는 날에는 받아 오지 못합니다."),
    ("youtube", "AI 유튜브", "YouTube", "AI·테크 채널마다 가장 최근 영상 하나씩, 새 영상 먼저",
     "오늘 새 영상이 없습니다", "모든 채널의 피드를 받지 못했고 이월할 이전 영상도 없습니다."),
    ("social", "X(트위터)", "X", "Hacker News에서 화제가 된 X 글",
     "오늘 화제가 된 글이 없습니다", "Hacker News에 공유된 X 글이 없었습니다."),
]
WEEKDAY = ["월", "화", "수", "목", "금", "토", "일"]

# 공개 포트폴리오 페이지라, 키워드 필터를 통과해 들어온 성인물 저장소·글은 화면에서만 뺀다(데이터는 그대로).
NSFW_RE = re.compile(r"hentai|porn|\bnsfw\b|onlyfans|\bxxx\b|\bnud(e|ify)\b|\bsex\b", re.I)

LANG_COLOR = {"Python": "#3776AB", "TypeScript": "#3178C6", "JavaScript": "#D4B400",
              "Shell": "#4EAA25", "Go": "#00ADD8", "Rust": "#B7410E", "Swift": "#F05138",
              "C": "#555555", "C++": "#F34B7D", "Jupyter Notebook": "#DA5B0B"}

YT_ID_RE = re.compile(r"(?:[?&]v=|youtu\.be/|/shorts/|/embed/)([\w-]{11})")
OWNER_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")


def esc(s):
    return html.escape(str(s), quote=True)


def srch(*parts):
    """검색용 data-search 속성값: 항목의 텍스트를 소문자로 합쳐 이스케이프."""
    return esc(" ".join(str(p) for p in parts if p).lower())


def to_int(v):
    s = str(v).replace(",", "").strip()
    return int(s) if s.isdigit() else None


def num(v):
    n = to_int(v)
    return "{:,}".format(n) if n is not None else esc(v)


def is_nsfw(*parts):
    return bool(NSFW_RE.search(" ".join(str(p) for p in parts if p)))


def host(url):
    try:
        h = urllib.parse.urlparse(url).hostname or ""
    except ValueError:
        return ""
    return h[4:] if h.startswith("www.") else h


def kst_stamp(iso):
    """generated_at(UTC ISO) → KST datetime. 실패하면 None."""
    try:
        dt = datetime.datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt.astimezone(datetime.timezone(datetime.timedelta(hours=9)))


def repo_summary(r):
    """요약이 'owner/repo: 설명' 처럼 저장소 이름을 되풀이하면 이름 부분을 떼어 낸다."""
    s = (r.get("summary_ko") or r.get("desc") or "").strip()
    name = r.get("repo", "")
    for pre in (name, name.split("/")[-1]):
        if pre and s.lower().startswith(pre.lower()):
            rest = s[len(pre):].lstrip()
            if rest[:1] in (":", "-", "—", "–"):
                return rest[1:].strip()
    return s


def yt_id(url):
    m = YT_ID_RE.search(url or "")
    return m.group(1) if m else ""


def kdate(iso):
    """'2026-12-15' → '12월 15일' (형식이 다르면 그대로)."""
    m = re.match(r"^\d{4}-(\d{2})-(\d{2})", str(iso))
    return "%d월 %d일" % (int(m.group(1)), int(m.group(2))) if m else str(iso)


def link(url, inner, cls=""):
    c = (' class="%s"' % cls) if cls else ""
    return '<a%s href="%s" target="_blank" rel="noopener noreferrer">%s</a>' % (c, esc(url), inner)


# ---------- 아이콘 (Lucide, 24 격자 · 선 1.75) ----------
def svg(path_d, cls="i"):
    return ('<svg class="%s" aria-hidden="true" focusable="false" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">%s</svg>' % (cls, path_d))


ICON_SEARCH = svg('<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>')
ICON_SUN = svg('<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41'
               'M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>', "i sun")
ICON_MOON = svg('<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>', "i moon")
ICON_UP = svg('<path d="m5 12 7-7 7 7"/><path d="M12 19V5"/>')
ICON_EXT = svg('<path d="M7 7h10v10"/><path d="M7 17 17 7"/>', "i ext")
ICON_STAR = svg('<path d="M11.52 2.3a.53.53 0 0 1 .95 0l2.31 4.68a2.12 2.12 0 0 0 1.6 1.16l5.16.75a.53.53 0 0 1 .3.91'
                'l-3.74 3.64a2.12 2.12 0 0 0-.61 1.87l.88 5.14a.53.53 0 0 1-.77.56l-4.62-2.43a2.12 2.12 0 0 0-1.97 0'
                'L6.4 21.01a.53.53 0 0 1-.77-.56l.88-5.14a2.12 2.12 0 0 0-.61-1.88L2.16 9.8a.53.53 0 0 1 .3-.91'
                'l5.16-.75a2.12 2.12 0 0 0 1.6-1.16z"/>', "i star")
ICON_POINTS = svg('<path d="m18 15-6-6-6 6"/>')
ICON_COMMENT = svg('<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>')
ICON_CLOCK = svg('<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>')
ICON_X = svg('<path d="M18 6 6 18M6 6l12 12"/>')
ICON_WARN = svg('<path d="m21.73 18-8-14a2 2 0 0 0-3.46 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/>'
                '<path d="M12 9v4M12 17h.01"/>')
SRC_ICON = {
    "all": svg('<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>'),
    "github": svg('<path d="M15 22v-4a4.8 4.8 0 0 0-1-3.5c3 0 6-2 6-5.5.08-1.25-.27-2.48-1-3.5.28-1.15.28-2.35 0-3.5'
                  ' 0 0-1 0-3 1.5-2.64-.5-5.36-.5-8 0C6 2 5 2 5 2c-.3 1.15-.3 2.35 0 3.5A5.4 5.4 0 0 0 4 9c0 3.5 3 5.5'
                  ' 6 5.5-.39.49-.68 1.05-.85 1.65S8.93 17.38 9 18v4"/><path d="M9 18c-4.51 2-5-2-7-2"/>'),
    "hn": svg('<rect x="3" y="3" width="18" height="18" rx="3"/><path d="m8 7 4 6 4-6M12 13v4"/>'),
    "reddit": svg('<path d="M14 9a2 2 0 0 1-2 2H6l-4 4V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2z"/>'
                  '<path d="M18 9h2a2 2 0 0 1 2 2v11l-4-4h-6a2 2 0 0 1-2-2v-1"/>'),
    "youtube": svg('<path d="M2.5 17a24 24 0 0 1 0-10 2 2 0 0 1 1.4-1.4 49.6 49.6 0 0 1 16.2 0A2 2 0 0 1 21.5 7'
                   'a24 24 0 0 1 0 10 2 2 0 0 1-1.4 1.4 49.6 49.6 0 0 1-16.2 0A2 2 0 0 1 2.5 17"/><path d="m10 15 5-3-5-3z"/>'),
    "social": svg('<circle cx="12" cy="12" r="4"/><path d="M16 8v5a3 3 0 0 0 6 0v-1a10 10 0 1 0-4 8"/>'),
}
# 로고: 길이가 줄어드는 막대 셋 — 이 사이트의 '오늘 받은 별' 순위 막대에서 가져왔다.
BRAND_MARK = ('<svg class="mark" aria-hidden="true" focusable="false" viewBox="0 0 24 24">'
              '<rect width="24" height="24" rx="6" fill="var(--accent)"/>'
              '<path d="M6.5 7.5h11M6.5 12h7.5M6.5 16.5h4" stroke="var(--accent-ink)" stroke-width="2.4" stroke-linecap="round"/></svg>')
# data URI 안에는 '<' 를 그대로 두지 않는다(속성이 끊기지 않게).
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E"
           "%3Crect width='24' height='24' rx='6' fill='%232F5BD3'/%3E"
           "%3Cpath d='M6.5 7.5h11M6.5 12h7.5M6.5 16.5h4' stroke='%23fff' stroke-width='2.4' stroke-linecap='round'/%3E%3C/svg%3E")



# ---------- 항목 조각 ----------
def orig_line(r, cls="orig"):
    """원문 제목(한국어 제목이 따로 있을 때만). 원문은 영어가 많아 lang=en."""
    tko = r.get("title_ko")
    if tko and tko != r.get("title"):
        return '<p class="%s" lang="en">%s</p>' % (cls, esc(r.get("title", "")))
    return ""


def summary_line(summ):
    return ('<p class="sum">%s</p>' % esc(summ)) if summ else ""


def title_text(r):
    return r.get("title_ko") or r.get("title", "")


def meta(parts):
    return '<div class="meta">%s</div>' % "".join(parts) if parts else ""


def m_icon(icon, text, label=""):
    sr = ('<span class="sr-only">%s </span>' % esc(label)) if label else ""
    return '<span class="m">%s%s%s</span>' % (icon, sr, text)


# ---------- 소스별 목록 ----------
def gh_rows(items):
    stars = [to_int(r.get("stars_today", "")) or 0 for r in items]
    top = max(stars) if stars else 0
    out = []
    for i, r in enumerate(items, 1):
        desc = repo_summary(r)
        name = r.get("repo", "")
        owner, _, repo = name.partition("/")
        lang = r.get("lang", "")
        n = to_int(r.get("stars_today", ""))
        pct = max(2, round(100 * n / top)) if (n and top) else 0
        avatar = ('<img class="av" src="https://github.com/%s.png?size=72" alt="" width="36" height="36" '
                  'loading="lazy" decoding="async">' % esc(owner)) if OWNER_RE.match(owner) else '<span class="av"></span>'
        name_html = (('<span class="own">%s /</span> <span class="nm">%s</span>' % (esc(owner), esc(repo)))
                     if repo else '<span class="nm">%s</span>' % esc(name))
        lang_html = ('<span class="m lang"><span class="dot" style="background:%s"></span>%s</span>'
                     % (LANG_COLOR.get(lang, "#8A8A93"), esc(lang))) if lang else ""
        star_txt = ("+{:,}".format(n)) if n is not None else esc(r.get("stars_today", "-"))
        out.append(
            '<li class="repo row%s" data-item data-search="%s">'
            '<span class="rank" aria-hidden="true">%d</span>%s'
            '<div class="body"><h3 class="repo-name">%s</h3>%s</div>%s'
            '<div class="stars"><span class="sn">%s<span class="sr-only">오늘 받은 별 </span>%s</span>'
            '<span class="sbar" aria-hidden="true"><i style="width:%d%%"></i></span></div></li>'
            % (" is-top" if (n and n == top) else "", srch(name, desc, r.get("desc", ""), lang), i, avatar,
               link(r.get("url"), name_html, "main"),
               ('<p class="sum">%s</p>' % esc(desc)) if desc else '<p class="sum none">설명 없음</p>',
               meta([lang_html] if lang_html else []), ICON_STAR, star_txt, pct))
    return out


def post_row(r, url, meta_parts, extra_search="", fig=""):
    """글 한 줄. fig 가 있으면(HN) 넓은 화면에서 오른쪽 숫자 칸으로, 좁은 화면에서 글 아래 줄로 간다."""
    h = host(url)
    show_host = bool(h) and h not in ("news.ycombinator.com",)
    host_html = ('<span class="host">%s</span>' % esc(h)) if show_host else ""
    host_m = ('<span class="m host-m">%s</span>' % esc(h)) if show_host else ""
    if fig:
        fig = host_m + fig
    elif host_m:
        meta_parts = [host_m] + list(meta_parts)
    return ('<li class="post row%s" data-item data-search="%s"><div class="body"><h3 class="it-title">%s%s</h3>%s%s%s</div>%s</li>'
            % (" has-fig" if fig else "",
               srch(r.get("title", ""), r.get("title_ko", ""), r.get("summary_ko", ""), h, extra_search),
               link(url, esc(title_text(r)), "main"), host_html, orig_line(r), summary_line(r.get("summary_ko", "")),
               meta(meta_parts), ('<div class="fig">%s</div>' % fig) if fig else ""))


def hn_fig(r, url):
    """점수 + 댓글 수. 댓글 수가 HN 토론으로 가는 링크다(글 주소와 토론 주소가 같으면 글자만)."""
    hn_url = r.get("hn_url", "")
    pts = '<span class="m pts">%s<span class="sr-only">점수 </span>%s점</span>' % (ICON_POINTS, num(r.get("points", 0)))
    cm = '%s댓글 %s' % (ICON_COMMENT, num(r.get("comments", 0)))
    if hn_url and hn_url != url:
        cm = ('<a class="m m-link" href="%s" target="_blank" rel="noopener noreferrer" title="Hacker News 토론 보기">%s'
              '<span class="sr-only"> · Hacker News 토론 보기</span></a>' % (esc(hn_url), cm))
    else:
        cm = '<span class="m">%s</span>' % cm
    return pts + cm


def hn_rows(items):
    return [post_row(r, r["url"], [], fig=hn_fig(r, r["url"])) for r in items]


def reddit_rows(items):
    out = []
    for r in items:
        parts = ['<span class="m who">r/%s</span>' % esc(r.get("sub", ""))]
        if "score" in r:
            parts += [m_icon(ICON_POINTS, "%s점" % num(r.get("score", 0))),
                      m_icon(ICON_COMMENT, num(r.get("comments", 0)), "댓글")]
        elif r.get("author"):
            parts.append('<span class="m">u/%s</span>' % esc(r["author"]))
        out.append(post_row(r, r["url"], parts, r.get("sub", "")))
    return out


CARRIED_TIP = "오늘 이 채널의 피드를 받지 못해, 이전에 수집한 영상을 실제 게시일 그대로 보여 줍니다."


def yt_rows(items):
    out = []
    for r in items:
        url, vid, carried = r["url"], yt_id(r["url"]), r.get("carried")
        thumb = ('<img src="https://i.ytimg.com/vi/%s/mqdefault.jpg" alt="" width="320" height="180" loading="lazy" '
                 'decoding="async">' % esc(vid)) if vid else SRC_ICON["youtube"]
        parts = ['<span class="m who">%s</span>' % esc(r.get("channel", ""))]
        if r.get("published"):
            parts.append('<span class="m"><time datetime="%s">%s</time></span>'
                         % (esc(r["published"]), esc(kdate(r["published"]))))
        # 오늘 RSS 를 못 받아 이전에 받아 둔 영상을 이월한 경우 — 날짜는 실제 게시일 그대로
        if carried:
            parts.append('<span class="carried" title="%s">이전 수집분</span>' % esc(CARRIED_TIP))
        out.append(
            '<li class="video row%s" data-item data-search="%s">'
            '<a class="thumb" href="%s" target="_blank" rel="noopener noreferrer" tabindex="-1" aria-hidden="true">%s</a>'
            '<div class="v-body"><h3 class="it-title">%s</h3>%s%s%s</div></li>'
            % (" is-carried" if carried else "",
               srch(r.get("title", ""), r.get("title_ko", ""), r.get("summary_ko", ""), r.get("channel", "")),
               esc(url), thumb, link(url, esc(title_text(r)), "main"), orig_line(r), meta(parts),
               summary_line(r.get("summary_ko", ""))))
    return out


def social_rows(items):
    out = []
    for r in items:
        parts = ['<span class="m who">%s</span>' % esc(r.get("handle", ""))]
        if r.get("note"):
            parts.append('<span class="m">%s</span>' % esc(r["note"]))
        out.append(post_row(r, r["url"], parts, r.get("handle", "")))
    return out


def section(sid, title, desc, empty_title, empty_reason, rows, body_html, note=""):
    """항목이 있는 소스는 큰 절로, 빈 소스는 맨 아래 '오늘 비어 있는 소스' 묶음에 들어갈 한 줄로."""
    if not rows:
        return ('<section class="sec is-empty" id="%s" data-source="%s" data-empty aria-labelledby="%s-h">'
                '<h3 id="%s-h">%s<span>%s</span></h3>'
                '<div class="empty"><p class="empty-t">%s</p><p>%s</p></div></section>'
                % (sid, sid, sid, sid, SRC_ICON[sid], esc(title), esc(empty_title), esc(empty_reason)))
    return ('<section class="sec" id="%s" data-source="%s" aria-labelledby="%s-h">'
            '<header class="sec-head"><h2 id="%s-h">%s<span>%s</span></h2>'
            '<span class="cnt"><span data-count>%d</span>건</span></header>'
            '<p class="sec-desc">%s</p>%s%s</section>'
            % (sid, sid, sid, sid, SRC_ICON[sid], esc(title), len(rows), esc(desc), note, body_html))


def pick_html(sid, label, why, url, title, summ, fig):
    return ('<li class="pick"><p class="b-src">%s<span>%s</span><b>%s</b></p>%s%s<p class="b-fig">%s</p></li>'
            % (SRC_ICON[sid], esc(label), esc(why), link(url, esc(title).replace("/", "/<wbr>") if sid == "github" else esc(title), "b-title"),
               ('<p class="b-sum">%s</p>' % esc(summ)) if summ else "", fig))


def render(data):
    """data.json 사전 → 완성된 index.html 문자열."""
    def clean(key, *fields):
        return [r for r in data.get(key, []) or []
                if r.get("url") and not is_nsfw(*(r.get(f, "") for f in fields))]

    gh = clean("github_trending", "repo", "desc")
    hn = clean("hackernews", "title", "url")
    rd = clean("reddit", "title")
    yt = clean("youtube", "title", "channel")
    so = clean("social", "title")

    rows = {"github": gh_rows(gh), "hn": hn_rows(hn), "reddit": reddit_rows(rd),
            "youtube": yt_rows(yt), "social": social_rows(so)}
    bodies = {
        "github": '<ol class="list repos">%s</ol>' % "".join(rows["github"]),
        "hn": '<ul class="list">%s</ul>' % "".join(rows["hn"]),
        "reddit": '<ul class="list">%s</ul>' % "".join(rows["reddit"]),
        "youtube": '<ul class="videos">%s</ul>' % "".join(rows["youtube"]),
        "social": '<ul class="list">%s</ul>' % "".join(rows["social"]),
    }
    n_carried = sum(1 for r in yt if r.get("carried"))
    notes = {"youtube": ('<p class="sec-note"><span class="carried">이전 수집분 %d건 포함</span> %s</p>'
                         % (n_carried, esc(CARRIED_TIP))) if n_carried else ""}

    total = sum(len(v) for v in rows.values())
    n_src = sum(1 for v in rows.values() if v)

    # 항목이 있는 소스가 먼저, 빈 소스는 맨 아래에 한 묶음으로(매일 비는 소스가 화면 가운데를 차지하지 않게)
    full, off = [], []
    for sid, title, _tab, desc, et, er in SOURCES:
        (full if rows[sid] else off).append(
            section(sid, title, desc, et, er, rows[sid], bodies[sid], notes.get(sid, "")))
    sections = "".join(full)
    if not total:
        sections += ('<div class="empty all"><p class="empty-t">오늘은 수집된 항목이 없습니다</p>'
                     '<p>어느 소스에서도 받아 오지 못했습니다. 자동 수집은 매일 아침 다시 돕니다.</p></div>')
    if off:
        sections += ('<div class="off" id="off"><h2 class="off-h">%s</h2>%s</div>'
                     % ("소스별 상태" if not total else "오늘 비어 있는 소스", "".join(off)))

    # 소스 목록(넓은 화면은 왼쪽 세로 목록, 좁은 화면은 위쪽 탭) — 항목이 있는 소스만 골라 보기 버튼을 만든다
    nav = ['<li><button type="button" class="src" data-src="all" aria-pressed="true">%s<span class="src-l">전체</span>'
           '<span class="src-n">%d</span></button></li>' % (SRC_ICON["all"], total)] if total else []
    off_links = []
    for sid, title, tab, _d, _et, _er in SOURCES:
        n = len(rows[sid])
        if n:
            label = ('<span class="src-l"><span class="wide">%s</span><span class="narrow">%s</span></span>'
                     % (esc(title), esc(tab)))
            nav.append('<li><button type="button" class="src" data-src="%s" aria-pressed="false">%s%s'
                       '<span class="src-n">%d</span></button></li>' % (sid, SRC_ICON[sid], label, n))
        else:
            off_links.append('<a href="#%s">%s</a>' % (sid, esc(tab)))
    side_off = ('<p class="side-off"><span>오늘 비어 있는 소스</span>%s</p>' % "".join(off_links)) if (off_links and total) else ""

    # 먼저 볼 만한 것 — 별 최다 저장소 · HN 최고 점수 · 가장 최근 영상(이월분 제외)
    picks = []
    if gh:
        top = max(gh, key=lambda r: to_int(r.get("stars_today", "")) or 0)
        picks.append(pick_html("github", "GitHub", "오늘 별 1위", top["url"], top.get("repo", ""), repo_summary(top),
                               '<span class="m">%s<span class="sr-only">오늘 받은 별 </span>+%s</span>'
                               % (ICON_STAR, num(top.get("stars_today", 0)))))
    if hn:
        top = max(hn, key=lambda r: to_int(r.get("points", 0)) or 0)
        picks.append(pick_html("hn", "Hacker News", "최고 점수", top["url"], title_text(top), top.get("summary_ko", ""),
                               '<span class="m">%s%s점</span><span class="m">%s댓글 %s</span>'
                               % (ICON_POINTS, num(top.get("points", 0)), ICON_COMMENT, num(top.get("comments", 0)))))
    fresh = [r for r in yt if not r.get("carried")]
    if fresh:
        top = max(fresh, key=lambda r: r.get("published", ""))
        when = ('<span class="m">%s</span>' % esc(kdate(top["published"]))) if top.get("published") else ""
        picks.append(pick_html("youtube", "YouTube", "가장 새 영상", top["url"], title_text(top), top.get("summary_ko", ""),
                               '<span class="m">%s</span>%s' % (esc(top.get("channel", "")), when)))
    brief = ""
    if picks:
        brief = ('<section class="brief" id="brief" aria-labelledby="brief-h"><h2 id="brief-h">먼저 볼 만한 것</h2>'
                 '<ol>%s</ol></section>' % "".join(picks))

    kst = kst_stamp(data.get("generated_at", ""))
    date_label = data.get("date_label", "")
    if kst:
        day_title = "%d월 %d일 %s요일" % (kst.month, kst.day, WEEKDAY[kst.weekday()])
        hm = "%02d:%02d" % (kst.hour, kst.minute)
        # 실제 갱신 시각. 화면에서는 JS 가 '오늘 06:05' · '어제 06:05' 로 바꾸고, 이틀 넘게 멈추면 안내를 띄운다.
        updated = ('<span>%s<time id="stamp" datetime="%s" data-hm="%s">%s %s</time> 갱신</span>'
                   % (ICON_CLOCK, kst.strftime("%Y-%m-%dT%H:%M+09:00"), hm, "%d월 %d일" % (kst.month, kst.day), hm))
        foot_when = "%s %s" % (date_label or day_title, hm)
    else:
        day_title, updated, foot_when = (date_label or "오늘의 AI 소식"), "", date_label
    model = data.get("summary_model") or ""
    summary_label = ("%s (Groq)" % model) if model else "없음(원문 표시)"
    counts = ("소스 %d곳, %d건" % (n_src, total)) if total else "수집된 항목 없음"
    no_sum = "" if (model or not total) else "<span>오늘은 한국어 요약 없이 원문 제목으로 보여 줍니다</span>"

    out = HTML
    for k, v in [("__CSS__", CSS), ("__JS__", JS), ("__HEADJS__", HEAD_JS), ("__DATE__", esc(date_label)),
                 ("__FAVICON__", FAVICON), ("__SITE__", SITE_URL), ("__REPO__", REPO_URL),
                 ("__DAYTITLE__", esc(day_title)), ("__UPDATED__", updated), ("__FOOTWHEN__", esc(foot_when)),
                 ("__COUNTS__", counts), ("__NOSUM__", no_sum),
                 ("__SUMSTATE__", "on" if model else "off"),
                 ("__NAV__", "".join(nav)), ("__SIDECLS__", "side" if total else "side no-src"), ("__SIDEOFF__", side_off), ("__BRIEF__", brief), ("__SECTIONS__", sections),
                 ("__SUMMARY__", esc(summary_label)), ("__I_WARN__", ICON_WARN), ("__I_X__", ICON_X),
                 ("__I_SEARCH__", ICON_SEARCH), ("__I_SUN__", ICON_SUN), ("__I_MOON__", ICON_MOON),
                 ("__I_UP__", ICON_UP), ("__MARK__", BRAND_MARK), ("__I_EXT__", ICON_EXT)]:
        out = out.replace(k, v)
    return out


# 무채색(아주 옅은 청회색 기운) + 코발트 하나. 보조 글자는 바탕 위 4.5:1 이상.
LIGHT = ("--bg:#FFFFFF;--bg-2:#F6F7F9;--raised:#ECEEF2;--line:rgba(20,22,28,.09);--line-2:rgba(20,22,28,.16);"
         "--text:#16181D;--text-2:#4A4F5A;--text-3:#636975;--accent:#2F5BD3;--accent-ink:#FFFFFF;"
         "--accent-soft:rgba(47,91,211,.09);--bar:rgba(20,22,28,.22);--track:rgba(20,22,28,.07);"
         "--visited:#6E6787;--warn:#A85A00;"
         "--thumb:#E6E8EC;--shadow:0 1px 2px rgba(20,22,28,.06),0 8px 24px rgba(20,22,28,.08)")
DARK = ("--bg:#121316;--bg-2:#18191D;--raised:#222429;--line:rgba(236,238,243,.08);--line-2:rgba(236,238,243,.15);"
        "--text:#ECEEF3;--text-2:#AEB3BD;--text-3:#8F95A0;--accent:#8EAAF5;--accent-ink:#0E1013;"
        "--accent-soft:rgba(142,170,245,.13);--bar:rgba(236,238,243,.30);--track:rgba(236,238,243,.08);"
        "--visited:#9D97B8;--warn:#E0A458;"
        "--thumb:#202227;--shadow:0 1px 2px rgba(0,0,0,.4),0 8px 24px rgba(0,0,0,.45)")

CSS = """
:root{__LIGHT__;color-scheme:light;
--font:'Pretendard Variable',Pretendard,-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Malgun Gothic',system-ui,sans-serif;
--ease:cubic-bezier(.22,1,.36,1);--bar-h:56px}
:root[data-theme="dark"]{__DARK__;color-scheme:dark}
@media(prefers-color-scheme:dark){:root:not([data-theme="light"]){__DARK__;color-scheme:dark}}
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
html{scroll-padding-top:calc(var(--bar-h) + 16px);-webkit-text-size-adjust:100%}
body{background:var(--bg);color:var(--text);font-family:var(--font);font-size:16px;line-height:1.6;
  -webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums;word-break:keep-all;overflow-wrap:anywhere;
  -webkit-tap-highlight-color:transparent}
::selection{background:var(--accent-soft)}
a{color:inherit;text-decoration:none}
ol,ul{list-style:none}
img{display:block;max-width:100%}
button{touch-action:manipulation}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:4px}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
.hidden{display:none!important}
.skip{position:fixed;left:12px;top:8px;z-index:60;background:var(--text);color:var(--bg);padding:10px 16px;border-radius:8px;font-weight:600}
.skip:not(:focus){opacity:0;pointer-events:none;clip-path:inset(50%)}
.i{width:16px;height:16px;flex:none}

/* 상단 막대 */
.bar{position:sticky;top:0;z-index:40;background:var(--bg);border-bottom:1px solid var(--line)}
.bar-in{max-width:1200px;margin:0 auto;padding:0 32px;height:var(--bar-h);display:flex;align-items:center;gap:16px}
.brand{display:flex;align-items:center;gap:10px;min-width:44px;min-height:44px;font-size:16px;font-weight:600;letter-spacing:-.01em;white-space:nowrap}
.brand .mark{width:24px;height:24px;flex:none}
.tools{margin-left:auto;display:flex;align-items:center;gap:8px;flex:1;justify-content:flex-end;min-width:0}
.search{display:flex;align-items:center;gap:8px;height:40px;padding:0 8px 0 12px;border-radius:10px;background:var(--bg-2);
  border:1px solid var(--line);width:100%;max-width:320px;min-width:0;cursor:text;transition:border-color .15s var(--ease),background-color .15s var(--ease)}
.search:focus-within{border-color:var(--accent);background:var(--bg)}
.search>.i{color:var(--text-3)}
.search input{flex:1;min-width:0;height:100%;background:none;border:0;outline:none;color:var(--text);font:inherit;font-size:15px}
.search input::placeholder{color:var(--text-3);opacity:1}
.search input::-webkit-search-cancel-button{display:none}
.search kbd{font:500 12px/1 var(--font);color:var(--text-3);border:1px solid var(--line-2);border-bottom-width:2px;border-radius:5px;padding:3px 7px;background:var(--bg)}
.search:focus-within kbd,.search.has-q kbd{display:none}
.q-clear{flex:none;display:grid;place-items:center;width:28px;height:28px;margin-right:-2px;border:0;border-radius:7px;background:none;color:var(--text-3);cursor:pointer;
  transition:background-color .15s var(--ease),color .15s var(--ease)}
.q-clear:hover{background:var(--raised);color:var(--text)}
.icon-btn{flex:none;display:grid;place-items:center;width:40px;height:40px;border-radius:10px;border:1px solid var(--line);background:var(--bg);color:var(--text-2);cursor:pointer;
  transition:background-color .15s var(--ease),color .15s var(--ease)}
.icon-btn:hover{background:var(--bg-2);color:var(--text)}
.icon-btn .i{width:18px;height:18px}
.icon-btn .moon{display:none}
:root[data-theme="dark"] .icon-btn .sun{display:none}
:root[data-theme="dark"] .icon-btn .moon{display:block}
@media(prefers-color-scheme:dark){:root:not([data-theme="light"]) .icon-btn .sun{display:none}:root:not([data-theme="light"]) .icon-btn .moon{display:block}}

/* 뼈대: 소스 목록 + 피드 */
.shell{max-width:1200px;margin:0 auto;padding:0 32px;display:grid;grid-template-columns:200px minmax(0,1fr);gap:56px}
.side{position:sticky;top:var(--bar-h);align-self:start;padding-top:40px}
.src-list{display:grid;gap:2px}
.src{display:flex;align-items:center;gap:10px;width:100%;height:36px;padding:0 10px;border:0;border-radius:8px;background:none;
  color:var(--text-2);font:inherit;font-size:15px;text-align:left;cursor:pointer;transition:background-color .15s var(--ease),color .15s var(--ease)}
.src .i{color:var(--text-3)}
.src:hover{background:var(--bg-2);color:var(--text)}
.src[aria-pressed="true"]{background:var(--raised);color:var(--text);font-weight:600}
.src[aria-pressed="true"] .i{color:var(--accent)}
.src-l{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.src-l .narrow{display:none}
.src-n{font-size:13px;color:var(--text-3);font-weight:500}
.src.is-none:not([aria-pressed="true"]) .src-l{color:var(--text-3)}
.side-off{margin-top:20px;padding:0 10px;display:flex;flex-wrap:wrap;gap:2px 10px;font-size:13px;line-height:1.55;color:var(--text-3)}
.side-off span{flex-basis:100%}
.side-off a{color:var(--text-2);text-decoration:underline;text-decoration-color:var(--line-2);text-underline-offset:3px}
.side-off a:hover{color:var(--accent);text-decoration-color:currentColor}
.side-note{margin-top:20px;padding:16px 10px 0;border-top:1px solid var(--line);font-size:13px;line-height:1.55;color:var(--text-3)}
.no-src .side-note{margin-top:0;padding-top:0;border-top:0}

.feed{min-width:0;padding:40px 0 80px}
.day h1{font-size:30px;line-height:1.25;font-weight:600;letter-spacing:-.02em;text-wrap:balance}
.day-meta{display:flex;flex-wrap:wrap;gap:4px 16px;margin-top:8px;font-size:14px;color:var(--text-3)}
.day-meta span{display:inline-flex;align-items:center;gap:6px}
.day-meta time{color:var(--text-2)}
.stale{display:flex;gap:10px;margin-top:16px;padding:12px 16px;border-radius:10px;background:var(--bg-2);font-size:14px;line-height:1.55;color:var(--text-2)}
.stale .i{margin-top:3px;color:var(--warn)}
.stale strong{font-weight:600;color:var(--text)}
.found{display:flex;align-items:center;flex-wrap:wrap;gap:0 12px;margin-top:24px;font-size:15px;color:var(--text-2)}
.found strong{font-weight:600;color:var(--text)}
.found+.sec,.found+.hidden+.sec{margin-top:20px}
.linkish{font:inherit;font-weight:600;color:var(--accent);background:none;border:0;cursor:pointer;min-height:44px;padding:0;text-decoration:underline;text-underline-offset:3px}

/* 먼저 볼 만한 것: 소스마다 하나씩, 나란히 */
.brief{margin-top:28px}
.brief h2{font-size:14px;line-height:20px;font-weight:600;color:var(--text-2)}
.brief ol{margin-top:10px;display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);background:var(--bg-2);border:1px solid var(--line);border-radius:14px}
.pick{position:relative;display:flex;flex-direction:column;min-width:0;padding:16px 20px 14px}
.pick+.pick{border-left:1px solid var(--line)}
.b-src{display:flex;align-items:center;gap:6px;font-size:13px;line-height:20px;color:var(--text-3);white-space:nowrap}
.b-src b{font-weight:500;color:var(--text-2)}
.b-title{margin-top:8px;font-size:16px;line-height:1.45;font-weight:600;letter-spacing:-.005em;overflow-wrap:break-word;text-wrap:pretty;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;transition:color .15s var(--ease)}
.b-title::after{content:"";position:absolute;inset:0;border-radius:0}
.pick:first-child .b-title::after{border-radius:13px 0 0 13px}
.pick:last-child .b-title::after{border-radius:0 13px 13px 0}
.pick:only-child .b-title::after{border-radius:13px}
.b-title:focus-visible{outline:none}
.b-title:focus-visible::after{outline:2px solid var(--accent);outline-offset:-2px}
.b-title:visited{color:var(--visited)}
.pick:hover .b-title{color:var(--accent)}
.b-sum{margin-top:4px;font-size:14px;line-height:1.55;color:var(--text-2);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.b-fig{display:flex;flex-wrap:wrap;align-items:center;gap:2px 12px;margin-top:auto;padding-top:12px;font-size:13px;line-height:20px;color:var(--text-2)}
.b-fig .i{color:var(--text-3)}

/* 소스 절 */
.sec{margin-top:56px}
.sec-head{display:flex;align-items:center;gap:10px}
.sec-head h2{display:flex;align-items:center;gap:10px;font-size:20px;line-height:1.3;font-weight:600;letter-spacing:-.01em}
.sec-head h2 .i{width:20px;height:20px;color:var(--text-3)}
.cnt{font-size:14px;color:var(--text-3);padding-top:2px}
.sec-desc{margin-top:4px;font-size:14px;color:var(--text-3);text-wrap:pretty}
.sec-note{margin-top:12px;font-size:13px;line-height:1.55;color:var(--text-2)}
.sec-note .carried{margin-right:6px}
.list{margin-top:12px;border-top:1px solid var(--line)}
.row{position:relative}

/* 글(HN · Reddit · X) */
.post{padding:16px 0;border-bottom:1px solid var(--line)}
.post.has-fig{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:0 32px}
.it-title{font-size:17px;line-height:1.45;font-weight:600;letter-spacing:-.005em;text-wrap:pretty}
.host{margin-left:8px;font-size:13px;font-weight:400;letter-spacing:0;color:var(--text-3);white-space:nowrap}
.m.host-m{display:none}
.orig{margin-top:2px;font-size:13px;line-height:1.45;color:var(--text-3)}
.sum{margin-top:6px;font-size:15px;line-height:1.6;color:var(--text-2);max-width:68ch;text-wrap:pretty}
.none{color:var(--text-3)}
.meta{display:flex;flex-wrap:wrap;align-items:center;gap:4px 16px;margin-top:8px;font-size:13px;color:var(--text-3)}
.m{display:inline-flex;align-items:center;gap:4px}
.m .i{width:14px;height:14px}
.m.who{color:var(--text-2);font-weight:500}
.fig{display:flex;flex-direction:column;align-items:flex-end;gap:2px;padding-top:2px;font-size:13px;color:var(--text-3);white-space:nowrap}
.fig .pts{font-size:15px;line-height:22px;font-weight:600;color:var(--text)}
.fig .i{display:none}
.m-link{position:relative;z-index:1;min-height:24px;color:var(--text-2);text-decoration:underline;text-decoration-color:var(--line-2);text-underline-offset:3px}
.m-link:hover{color:var(--accent);text-decoration-color:currentColor}
.carried{position:relative;z-index:1;display:inline-flex;align-items:center;height:20px;padding:0 6px;border-radius:5px;background:var(--raised);color:var(--text-2);font-size:12px;font-weight:500;cursor:help}
a.main{transition:color .15s var(--ease)}
a.main:visited,a.main:visited .nm,a.main:visited .own{color:var(--visited)}
a.main:hover,a.main:hover .nm{color:var(--accent)}

/* GitHub 저장소 순위 */
.repo{display:grid;grid-template-columns:20px 36px minmax(0,1fr) 128px;grid-template-areas:"rank av body stars" "rank av meta stars";gap:0 14px;padding:16px 0;border-bottom:1px solid var(--line)}
.rank{grid-area:rank;font-size:14px;font-weight:500;color:var(--text-3);text-align:right;line-height:26px}
.av{grid-area:av;width:36px;height:36px;margin-top:2px;border-radius:9px;background:var(--raised);box-shadow:0 0 0 1px var(--line)}
.repo .body{grid-area:body;min-width:0}
.repo-name{font-size:17px;line-height:1.5;font-weight:400;letter-spacing:-.005em}
.own{color:var(--text-2)}
.nm{font-weight:600}
.repo .sum{margin-top:2px}
.repo .meta{grid-area:meta;margin-top:6px}
.lang .dot{width:8px;height:8px;border-radius:50%}
.stars{grid-area:stars;display:flex;flex-direction:column;align-items:flex-end;gap:8px;padding-top:2px}
.sn{display:inline-flex;align-items:center;gap:4px;font-size:15px;font-weight:600;line-height:22px}
.sn .star{width:14px;height:14px;color:var(--text-3)}
.stars .sbar{width:100%;height:4px;border-radius:2px;background:var(--track);overflow:hidden}
.stars .sbar i{display:block;height:100%;border-radius:2px;background:var(--bar)}
.repo.is-top .stars .sbar i{background:var(--accent)}
.repo.is-top .sn .star{color:var(--accent)}

/* 유튜브 */
.videos{margin-top:16px;display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:32px 20px}
.thumb{display:grid;place-items:center;aspect-ratio:16/9;border-radius:10px;overflow:hidden;background:var(--thumb);color:var(--text-3);box-shadow:0 0 0 1px var(--line)}
.thumb img{width:100%;height:100%;object-fit:cover}
.thumb .i{width:28px;height:28px}
.v-body{margin-top:12px;min-width:0}
.video .it-title{font-size:15px;line-height:1.45;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.video .orig{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.video .meta{margin-top:6px;gap:4px 10px}
.video .sum{margin-top:6px;font-size:14px;line-height:1.55;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.video.is-carried .thumb img{opacity:.6}

/* 빈 상태 */
.empty.all,.no-results{margin-top:40px;padding:24px;border-radius:12px;background:var(--bg-2);font-size:14px;color:var(--text-2)}
.empty.all .empty-t,.no-results .empty-t{font-size:16px;font-weight:600;color:var(--text);margin-bottom:2px}
.off{margin-top:56px}
.off-h{font-size:14px;line-height:20px;font-weight:600;color:var(--text-2);padding-bottom:10px;border-bottom:1px solid var(--line)}
.sec.is-empty{margin-top:0;display:grid;grid-template-columns:144px minmax(0,1fr);gap:2px 16px;padding:12px 0;border-bottom:1px solid var(--line);font-size:14px;line-height:22px}
.sec.is-empty h3{display:flex;align-items:center;gap:8px;height:22px;font-size:14px;font-weight:500;color:var(--text-2)}
.sec.is-empty h3 .i{color:var(--text-3)}
.sec.is-empty .empty{display:flex;flex-wrap:wrap;gap:0 10px;color:var(--text-3)}
.sec.is-empty .empty-t{color:var(--text-2)}

/* 꼬리말 */
.foot{margin-top:72px;padding-top:24px;border-top:1px solid var(--line);font-size:13px;line-height:1.6;color:var(--text-3);display:grid;gap:8px}
.off:not(.hidden)+.no-results+.foot{margin-top:32px;border-top:0;padding-top:0}
.foot p{max-width:68ch}
.foot-links{display:flex;flex-wrap:wrap;gap:4px 20px}
.foot a{display:inline-flex;align-items:center;gap:2px;color:var(--text-2);font-weight:500;text-decoration:underline;text-decoration-color:var(--line-2);text-underline-offset:3px}
.foot a:hover{color:var(--accent)}
.ext{width:13px;height:13px}

.to-top{position:fixed;right:24px;bottom:24px;z-index:45;width:44px;height:44px;display:grid;place-items:center;border-radius:12px;background:var(--bg);color:var(--text);
  border:1px solid var(--line-2);box-shadow:var(--shadow);cursor:pointer;opacity:0;pointer-events:none;transform:translateY(8px);
  transition:opacity .2s var(--ease),transform .2s var(--ease)}
.to-top.show{opacity:1;pointer-events:auto;transform:none}
.to-top .i{width:18px;height:18px}

/* 손가락으로 누르는 화면: 줄 전체가 원문 링크 */
@media(max-width:899px),(pointer:coarse){
  a.main::after{content:"";position:absolute;inset:0}
  a.main:focus-visible{outline:none}
  a.main:focus-visible::after{outline:2px solid var(--accent);outline-offset:-2px;border-radius:6px}
}
/* 태블릿 이하: 상단 막대는 흘러가고 소스 탭만 위에 붙는다 */
@media(max-width:899px){
  html{scroll-padding-top:60px}
  .bar{position:static}
  .shell{grid-template-columns:minmax(0,1fr);gap:0;padding:0}
  .side{position:sticky;top:0;z-index:30;margin:0;padding:0;background:var(--bg);border-bottom:1px solid var(--line)}
  .src-list{display:flex;gap:4px;overflow-x:auto;padding:0 24px;scrollbar-width:none}
  .src-list::-webkit-scrollbar{display:none}
  .src{width:auto;height:44px;padding:0 8px;border-radius:0;gap:6px;white-space:nowrap;position:relative}
  .src .i{display:none}
  .src:hover{background:none}
  .src[aria-pressed="true"]{background:none}
  .src[aria-pressed="true"]::after{content:"";position:absolute;left:8px;right:8px;bottom:0;height:2px;border-radius:2px;background:var(--text)}
  .src:focus-visible{outline-offset:-2px}
  .src-l .wide{display:none}
  .src-l .narrow{display:inline}
  .side-note,.side-off,.side.no-src{display:none}
  .feed{padding:28px 32px 64px}
}
@media(min-width:641px) and (max-width:1199px){.b-title{-webkit-line-clamp:3}}
@media(max-width:640px){
  .bar-in{padding:0 16px;gap:12px}
  .brand .name{display:none}
  .search{height:44px;max-width:none;padding-right:4px}
  .search kbd{display:none}
  .q-clear{width:36px;height:36px;margin-right:0}
  .icon-btn{width:44px;height:44px}
  .src-list{padding:0 8px}
  .feed{padding:20px 16px 56px}
  .day h1{font-size:24px}
  .brief{margin-top:20px}
  .brief ol{grid-auto-flow:row}
  .pick{display:grid;grid-template-columns:minmax(0,1fr) auto;grid-template-areas:"src fig" "title title" "sum sum";gap:0 12px;padding:14px 16px}
  .pick+.pick{border-left:0;border-top:1px solid var(--line)}
  .b-src{grid-area:src}.b-title{grid-area:title;margin-top:6px}.b-sum{grid-area:sum}
  .b-fig{grid-area:fig;margin:0;padding:0;flex-wrap:nowrap}
  .b-fig .m+.m{display:none}
  .pick .b-title::after{border-radius:0}
  .pick:first-child .b-title::after{border-radius:13px 13px 0 0}
  .pick:last-child .b-title::after{border-radius:0 0 13px 13px}
  .pick:only-child .b-title::after{border-radius:13px}
  .pick:active{background:var(--raised)}
  .pick:first-child:active{border-radius:13px 13px 0 0}
  .pick:last-child:active{border-radius:0 0 13px 13px}
  .sec{margin-top:44px}
  .it-title,.repo-name{font-size:16px}
  .list{margin-left:-16px;margin-right:-16px}
  .post,.repo,.video{padding-left:16px;padding-right:16px}
  .row:active{background:var(--bg-2)}
  .post.has-fig{display:block}
  .host{display:none}
  .m.host-m{display:inline-flex}
  .fig .i{display:block;color:var(--text-3)}
  .fig{flex-direction:row;align-items:center;gap:16px;margin-top:8px;padding-top:0}
  .fig .pts{font-size:13px;line-height:inherit;font-weight:400;color:var(--text-3)}
  .m-link{display:inline-flex;align-items:center;min-height:44px;margin:-12px 0}
  .foot a{min-height:44px}
  .repo{grid-template-columns:36px minmax(0,1fr) auto;grid-template-areas:"av body body" "av meta stars";gap:0 12px}
  .rank{display:none}
  .stars{flex-direction:row;align-items:center;gap:8px;margin-top:6px;padding-top:0}
  .stars .sbar{width:56px}
  .videos{grid-template-columns:minmax(0,1fr);gap:0;margin:12px -16px 0;border-top:1px solid var(--line)}
  .video{display:grid;grid-template-columns:132px minmax(0,1fr);gap:12px;padding-top:14px;padding-bottom:14px;border-bottom:1px solid var(--line)}
  .thumb{border-radius:8px;align-self:start}
  .v-body{margin-top:0}
  .video .orig{display:none}
  .video .sum{-webkit-line-clamp:2}
  .sec.is-empty{grid-template-columns:minmax(0,1fr)}
  .off{margin-top:44px}
  .empty.all,.no-results{padding:20px 16px}
  .to-top{right:16px;bottom:16px}
}
@media(max-width:380px){.video{grid-template-columns:112px minmax(0,1fr)}}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{transition:none!important;scroll-behavior:auto!important}}
@media print{.bar,.side,.to-top,.found{display:none}.shell{display:block}}
""".replace("__LIGHT__", LIGHT).replace("__DARK__", DARK)

HEAD_JS = ("(function(){try{var t=localStorage.getItem('aidt-theme');"
           "if(t==='light'||t==='dark')document.documentElement.setAttribute('data-theme',t);}catch(e){}})();")

JS = """
(function(){
  var root=document.documentElement;
  var TKEY='aidt-theme';
  var mq=window.matchMedia?window.matchMedia('(prefers-color-scheme: dark)'):null;
  function current(){ var t=root.getAttribute('data-theme'); return t?t:(mq&&mq.matches?'dark':'light'); }
  var tbtn=document.getElementById('theme');
  function label(){ if(tbtn){ tbtn.setAttribute('aria-label', current()==='dark'?'밝은 화면으로 전환':'어두운 화면으로 전환'); } }
  label();
  if(mq&&mq.addEventListener){ mq.addEventListener('change',label); }
  if(tbtn){ tbtn.addEventListener('click',function(){
    var next=current()==='dark'?'light':'dark';
    root.setAttribute('data-theme',next);
    try{localStorage.setItem(TKEY,next);}catch(e){}
    label();
  }); }

  // 갱신 시각을 '오늘 · 어제'로 바꿔 적고, 이틀 넘게 멈춰 있으면 알린다(날짜는 한국 시간 기준).
  var stamp=document.getElementById('stamp'), stale=document.getElementById('stale');
  if(stamp){ try{
    var made=new Date(stamp.getAttribute('datetime'));
    var kday=function(d){ return Math.floor((d.getTime()+9*36e5)/864e5); };
    var days=kday(new Date())-kday(made), hm=stamp.getAttribute('data-hm')||'';
    if(!isNaN(days)&&days>=0){
      var full=stamp.textContent;
      stamp.setAttribute('title',full);
      if(days===0){ stamp.textContent='오늘 '+hm; }
      else if(days===1){ stamp.textContent='어제 '+hm; }
      else { stamp.textContent=days+'일 전('+full+')'; }
      if(stale&&(Date.now()-made.getTime())>=48*36e5){
        var st=document.getElementById('staleText');
        if(st){ st.textContent=days+'일째 새로 모으지 못했습니다.'; }
        stale.classList.remove('hidden');
      }
    }
  }catch(e){} }

  var q=document.getElementById('q');
  var box=q?q.parentNode:null;
  var qClear=document.getElementById('qClear');
  var secs=Array.prototype.slice.call(document.querySelectorAll('.sec'));
  var btns=Array.prototype.slice.call(document.querySelectorAll('button.src'));
  var noRes=document.getElementById('noResults');
  var found=document.getElementById('found');
  var brief=document.getElementById('brief');
  var off=document.getElementById('off');
  var feed=document.getElementById('main');
  var side=document.querySelector('.side'), bar=document.querySelector('.bar');
  var activeSrc='all', elsewhere=false;
  var base={};
  btns.forEach(function(b){ var n=b.querySelector('.src-n'); base[b.getAttribute('data-src')]=n?n.textContent:''; });

  function remember(term){
    if(!window.history||!history.replaceState||!window.URLSearchParams){ return; }
    try{
      var p=new URLSearchParams(location.search);
      if(term){ p.set('q',term); } else { p.delete('q'); }
      if(activeSrc!=='all'){ p.set('src',activeSrc); } else { p.delete('src'); }
      var s=p.toString();
      history.replaceState(null,'',location.pathname+(s?'?'+s:'')+location.hash);
    }catch(e){}
  }
  function apply(){
    var raw=(q&&q.value?q.value:'').trim();
    var words=raw.toLowerCase().split(/\\s+/).filter(Boolean);
    var filtering=words.length>0||activeSrc!=='all';
    var shown=0, per={}, all=0;
    if(brief){ brief.classList.toggle('hidden',filtering); }
    if(off){ off.classList.toggle('hidden',filtering); }
    secs.forEach(function(sec){
      if(sec.hasAttribute('data-empty')){ return; }
      var src=sec.getAttribute('data-source');
      var srcOk=activeSrc==='all'||src===activeSrc;
      var items=sec.querySelectorAll('[data-item]'), hit=0;
      Array.prototype.forEach.call(items,function(it){
        var text=it.getAttribute('data-search')||'';
        var ok=words.every(function(w){ return text.indexOf(w)>-1; });
        if(ok){ hit++; }
        it.classList.toggle('hidden',!(ok&&srcOk));
      });
      per[src]=hit; all+=hit;
      sec.classList.toggle('hidden',!(srcOk&&hit>0));
      var b=sec.querySelector('[data-count]'); if(b){ b.textContent=hit; }
      if(srcOk){ shown+=hit; }
    });
    // 검색 중에는 소스 목록의 건수도 검색에 맞는 건수로
    btns.forEach(function(b){
      var id=b.getAttribute('data-src'), n=b.querySelector('.src-n');
      var v=words.length?(id==='all'?all:(per[id]||0)):base[id];
      if(n){ n.textContent=v; }
      b.classList.toggle('is-none',words.length>0&&String(v)==='0');
    });
    if(box){ box.classList.toggle('has-q',raw.length>0); }
    if(qClear){ qClear.classList.toggle('hidden',raw.length===0); }
    if(found){
      found.classList.toggle('hidden',!(words.length&&shown>0));
      var ft=document.getElementById('foundTerm'), fn=document.getElementById('foundN');
      if(ft){ ft.textContent='‘'+raw+'’'; } if(fn){ fn.textContent=shown; }
    }
    if(noRes){ noRes.classList.toggle('hidden',shown>0||!filtering); }
    var nt=document.getElementById('noResTerm');
    if(nt){ nt.textContent=raw?'‘'+raw+'’에 맞는 항목이 없습니다':'찾는 항목이 없습니다'; }
    var hint=document.getElementById('noResHint');
    var cs=document.getElementById('clearSearch');
    elsewhere=!!raw&&activeSrc!=='all'&&all>0;
    if(hint){ hint.textContent=elsewhere?'다른 소스에는 '+all+'건이 있습니다. ':(raw?'다른 낱말로 찾아 보세요. ':''); }
    if(cs){ cs.textContent=elsewhere?'전체에서 보기':(raw?'검색 지우기':'전체 보기'); }
    remember(raw);
  }
  function pick(c){
    btns.forEach(function(x){x.setAttribute('aria-pressed',x===c?'true':'false');});
    activeSrc=c.getAttribute('data-src')||'all'; apply();
  }
  function reset(){ if(q){ q.value=''; } if(btns[0]){ pick(btns[0]); } else { apply(); } }
  if(q){
    q.addEventListener('input',apply);
    q.addEventListener('keydown',function(e){ if(e.key==='Escape'){ q.value=''; apply(); q.blur(); } });
  }
  if(qClear){ qClear.addEventListener('click',function(e){ e.preventDefault(); if(q){ q.value=''; apply(); q.focus(); } }); }
  btns.forEach(function(c){ c.addEventListener('click',function(){
    pick(c);
    // 아래로 내려가 있었다면 고른 목록의 첫머리로(위에 붙어 있는 막대 높이만큼 비우고)
    if(feed){
      var narrow=bar&&getComputedStyle(bar).position!=='sticky';
      var top=feed.getBoundingClientRect().top+window.scrollY-(narrow?(side?side.offsetHeight:0):(bar?bar.offsetHeight:0));
      if(window.scrollY>top){ window.scrollTo(0,top); }
    }
  }); });
  ['clearSearch','foundClear'].forEach(function(id){
    var b=document.getElementById(id);
    if(b){ b.addEventListener('click',function(){
      if(id==='clearSearch'&&elsewhere&&btns[0]){ pick(btns[0]); btns[0].focus(); return; }
      reset(); if(q){ q.focus(); }
    }); }
  });
  // 주소에 남은 검색어 · 소스를 되살린다(새로 고침 · 공유)
  try{
    var p0=new URLSearchParams(location.search), s0=p0.get('src'), q0=p0.get('q');
    if(q&&q0){ q.value=q0; }
    var b0=null; btns.forEach(function(b){ if(b.getAttribute('data-src')===s0){ b0=b; } });
    if(b0){ pick(b0); } else if(q0){ apply(); }
  }catch(e){}

  document.addEventListener('keydown',function(e){
    var t=e.target, typing=t&&(t.tagName==='INPUT'||t.tagName==='TEXTAREA'||t.isContentEditable);
    if(e.key==='/'&&!typing&&!e.ctrlKey&&!e.metaKey&&!e.altKey){ e.preventDefault(); if(q){ q.focus(); q.select(); } }
  });
  var up=document.getElementById('toTop');
  if(up){
    var onScroll=function(){ up.classList.toggle('show',window.scrollY>900); };
    window.addEventListener('scroll',onScroll,{passive:true}); onScroll();
    up.addEventListener('click',function(){
      var reduce=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      window.scrollTo({top:0,behavior:reduce?'auto':'smooth'});
      var b=document.querySelector('.brand'); if(b){b.focus({preventScroll:true});}
    });
  }
})();
"""

HTML = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI 데일리 트렌드 · __DATE__</title>
<meta name="description" content="GitHub Trending, Hacker News, Reddit, AI 유튜브, X에서 그날의 AI 소식을 모아 한국어 제목과 한 줄 요약으로 매일 아침 정리합니다.">
<meta name="theme-color" content="#FFFFFF" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#121316" media="(prefers-color-scheme: dark)">
<link rel="canonical" href="__SITE__">
<link rel="icon" href="__FAVICON__">
<link rel="apple-touch-icon" href="__SITE__assets/icon-180.png">
<meta property="og:type" content="website">
<meta property="og:site_name" content="AI 데일리 트렌드">
<meta property="og:title" content="AI 데일리 트렌드 · 오늘의 AI 소식">
<meta property="og:description" content="GitHub·Hacker News·Reddit·AI 유튜브·X의 AI 소식을 매일 아침 한국어 요약과 함께.">
<meta property="og:url" content="__SITE__">
<meta property="og:image" content="__SITE__assets/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="AI 데일리 트렌드 — 매일 아침 한국어로 훑는 AI 소식">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="AI 데일리 트렌드">
<meta name="twitter:description" content="GitHub·HN·Reddit·AI 유튜브·X의 AI 소식을 매일 한국어 요약과 함께.">
<meta name="twitter:image" content="__SITE__assets/og.png">
<script>__HEADJS__</script>
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="dns-prefetch" href="https://avatars.githubusercontent.com">
<link rel="dns-prefetch" href="https://i.ytimg.com">
<style>__CSS__</style>
</head>
<body>
<a class="skip" href="#main">본문 바로가기</a>
<header class="bar" id="top"><div class="bar-in">
  <a class="brand" href="./" aria-label="AI 데일리 트렌드 처음으로">__MARK__<span class="name">AI 데일리 트렌드</span></a>
  <div class="tools">
    <label class="search">__I_SEARCH__<span class="sr-only">제목·요약 검색</span>
      <input id="q" type="search" placeholder="제목·요약 검색" autocomplete="off" spellcheck="false" enterkeyhint="search">
      <button type="button" id="qClear" class="q-clear hidden" aria-label="검색어 지우기">__I_X__</button><kbd aria-hidden="true">/</kbd></label>
    <button id="theme" class="icon-btn" type="button" aria-label="화면 밝기 전환">__I_SUN____I_MOON__</button>
  </div>
</div></header>
<div class="shell">
  <nav class="__SIDECLS__" aria-label="소스별로 보기">
    <ul class="src-list">__NAV__</ul>
    __SIDEOFF__
    <p class="side-note">매일 아침 자동으로 모으고, 제목을 한국어로 옮겨 한 줄 요약을 붙입니다.</p>
  </nav>
  <main id="main" class="feed" data-summary="__SUMSTATE__">
    <header class="day">
      <h1>__DAYTITLE__ AI 소식</h1>
      <p class="day-meta">__UPDATED__<span>__COUNTS__</span>__NOSUM__</p>
      <p id="stale" class="stale hidden" role="status">__I_WARN__<span><strong id="staleText">새로 모으지 못하고 있습니다.</strong> 자동 수집이 멈춘 것 같습니다. 아래는 마지막으로 모은 날의 소식입니다.</span></p>
    </header>
    <div id="found" class="found hidden"><p role="status"><strong id="foundTerm"></strong> 검색 결과 <span id="foundN">0</span>건</p>
      <button type="button" class="linkish" id="foundClear">검색 지우기</button></div>
    __BRIEF__
    __SECTIONS__
    <div id="noResults" class="no-results hidden" role="status"><p class="empty-t" id="noResTerm">찾는 항목이 없습니다</p>
      <p><span id="noResHint">다른 낱말로 찾아 보세요. </span><button type="button" class="linkish" id="clearSearch">검색 지우기</button></p></div>
    <footer class="foot">
      <p>GitHub Actions가 매일 아침 GitHub Trending, Hacker News, Reddit, AI 유튜브 채널, HN에 공유된 X 글에서 AI 관련 항목만 모읍니다. 제목은 한국어로 옮기고 원문 제목을 그 아래 작게 적었습니다. 사람이 고르거나 고치지 않습니다.</p>
      <p>마지막 갱신 __FOOTWHEN__, 한국어 요약 __SUMMARY__</p>
      <p class="foot-links"><a href="data/data.json">원본 데이터(JSON)</a><a href="__REPO__" target="_blank" rel="noopener noreferrer">소스 코드__I_EXT__</a></p>
    </footer>
  </main>
</div>
<button id="toTop" class="to-top" type="button" aria-label="맨 위로 이동">__I_UP__</button>
<script>__JS__</script>
</body>
</html>"""


def main():
    data = json.loads((ROOT / "data" / "data.json").read_text(encoding="utf-8"))
    out = render(data)
    (ROOT / "index.html").write_text(out, encoding="utf-8")
    print("Built index.html (%d bytes)" % len(out))


if __name__ == "__main__":
    main()
