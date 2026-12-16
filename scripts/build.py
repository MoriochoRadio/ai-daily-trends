#!/usr/bin/env python3
"""data/data.json 을 읽어 '일일 동향 보고서' 양식의 index.html 을 생성한다.

페이지는 매일 아침 봇이 써서 올리는 보고서처럼 짜여 있다: 문서 머리(문서번호·시행일·결재란),
Ⅰ. 수집 현황(목차 겸 표) · 주요 사항, Ⅱ~Ⅵ 소스별 항목(개조식 □ ○ -), 마지막 '끝.'.
각 항목에는 summarize.py 가 붙인 한국어 제목(title_ko)·요약(summary_ko)이 있으면 함께 보여준다.
콘텐츠는 전부 빌드 타임에 렌더링되고, 런타임 JS 는 점진적 향상(검색·소스 필터·테마·맨 위로)만 맡는다.
JS 가 없어도 모든 콘텐츠가 보인다. 디자인 규칙: design-system/ai-daily-trends/MASTER.md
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

# 소스 정의: (id, 섹션 제목, 칩 라벨, 설명, 빈 날 문구)
SOURCES = [
    ("github", "GitHub 트렌딩", "GitHub", "오늘 ★를 가장 많이 받은 AI·ML 저장소 (일간 Trending)",
     "금일 수집 건 없음. GitHub Trending 페이지를 읽지 못했거나 AI 관련 저장소가 없었습니다."),
    ("hn", "Hacker News", "HN", "프론트페이지에 오른 AI 관련 글과 토론",
     "금일 수집 건 없음. 프론트페이지에 AI 관련 글이 없었습니다."),
    ("reddit", "Reddit", "Reddit", "r/LocalLLaMA · r/MachineLearning 화제 글",
     "금일 수집 건 없음. Reddit은 자동 수집 접근을 자주 막아 비는 날이 있습니다."),
    ("youtube", "AI 유튜브", "YouTube", "AI·테크 채널의 최신 영상",
     "금일 새 영상 없음. 모든 채널의 피드를 받지 못했고 이월할 이전 영상도 없습니다."),
    ("social", "SNS", "SNS", "Hacker News에서 화제가 된 X(트위터) 글",
     "금일 화제 글 없음. Hacker News에 공유된 X 글이 없었습니다."),
]
ROMAN = ["Ⅰ", "Ⅱ", "Ⅲ", "Ⅳ", "Ⅴ", "Ⅵ", "Ⅶ"]

# 공개 포트폴리오 페이지라, 키워드 필터를 통과해 들어온 성인물 저장소·글은 화면에서만 뺀다(데이터는 그대로).
NSFW_RE = re.compile(r"hentai|porn|\bnsfw\b|onlyfans|\bxxx\b|\bnud(e|ify)\b|\bsex\b", re.I)

LANG_COLOR = {"Python": "#3776AB", "TypeScript": "#3178C6", "JavaScript": "#D4B400",
              "Shell": "#4EAA25", "Go": "#00ADD8", "Rust": "#B7410E", "Swift": "#F05138",
              "C": "#555555", "C++": "#F34B7D", "Jupyter Notebook": "#DA5B0B"}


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


def svg(path_d, cls="", extra=""):
    c = (' class="%s"' % cls) if cls else ""
    return ('<svg%s aria-hidden="true" focusable="false" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"%s>%s</svg>' % (c, extra, path_d))


ICON_SEARCH = svg('<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>')
ICON_SUN = svg('<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4 12H2M22 12h-2M5.6 5.6 4.2 4.2M19.8 19.8l-1.4-1.4'
               'M5.6 18.4l-1.4 1.4M19.8 4.2l-1.4 1.4"/>', "sun")
ICON_MOON = svg('<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>', "moon")
ICON_UP = svg('<path d="M12 19V5M5 12l7-7 7 7"/>')
ICON_EXT = svg('<path d="M7 17 17 7M9 7h8v8"/>', "ext")
BRAND_MARK = ('<svg class="mark" aria-hidden="true" focusable="false" viewBox="0 0 32 32">'
              '<rect x="5" y="3" width="20" height="26" rx="1.5" fill="var(--paper)" stroke="currentColor" stroke-width="2"/>'
              '<path d="M9 9h12M9 13h12M9 17h7" stroke="currentColor" stroke-width="2"/>'
              '<circle cx="22" cy="23" r="6" fill="none" stroke="var(--seal)" stroke-width="2.2"/></svg>')
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
           "%3Crect x='4' y='2' width='22' height='28' rx='2' fill='%23fff' stroke='%2316181C' stroke-width='2'/%3E"
           "%3Cpath d='M8 9h14M8 13h14M8 17h8' stroke='%2316181C' stroke-width='2'/%3E"
           "%3Ccircle cx='22' cy='23' r='6' fill='%23fff' stroke='%23C62D21' stroke-width='2.4'/%3E%3C/svg%3E")


def orig_line(r):
    """원문 제목을 작게 보여주는 줄 (한국어 제목이 따로 있을 때만). 원문은 영어가 많아 lang=en."""
    tko = r.get("title_ko")
    if tko and tko != r.get("title"):
        return '<p class="orig" lang="en">%s</p>' % esc(r.get("title", ""))
    return ""


def summary_line(summ):
    return ('<p class="sum">%s</p>' % esc(summ)) if summ else ""


def item_title(r, url):
    return ('<h3 class="it-title"><a href="%s" target="_blank" rel="noopener noreferrer">%s</a></h3>'
            % (esc(url), esc(r.get("title_ko") or r.get("title", ""))))


# ---------- 소스별 행 렌더링 ----------
def gh_rows(items):
    out = []
    for i, r in enumerate(items, 1):
        desc = repo_summary(r)
        lang = r.get("lang", "")
        lang_html = ('<span class="lang"><span class="dot" style="background:%s"></span>%s</span>'
                     % (LANG_COLOR.get(lang, "#8A939F"), esc(lang))) if lang else '<span class="lang none">미상</span>'
        stars = to_int(r.get("stars_today", ""))
        out.append(
            '<tr data-item data-search="%s">'
            '<td class="c-rank">%d</td>'
            '<td class="c-repo"><a class="repo" href="%s" target="_blank" rel="noopener noreferrer">%s</a>'
            '<p class="sum">%s</p></td>'
            '<td class="c-lang">%s</td>'
            '<td class="c-star"><span class="sr-only">오늘 받은 별 </span>%s</td></tr>'
            % (srch(r.get("repo", ""), desc, lang), i, esc(r.get("url")),
               esc(r.get("repo", "")).replace("/", "/<wbr>"),
               esc(desc) if desc else '<span class="none">설명 없음</span>',
               lang_html, ("+" + "{:,}".format(stars)) if stars is not None else esc(r.get("stars_today", "-"))))
    return out


def hn_rows(items):
    out = []
    for r in items:
        url, summ, hn_url = r["url"], r.get("summary_ko", ""), r.get("hn_url", "")
        meta = ['<span>%s점</span>' % num(r.get("points", 0)), '<span>댓글 %s</span>' % num(r.get("comments", 0))]
        if host(url) and host(url) != "news.ycombinator.com":
            meta.append('<span class="host">%s</span>' % esc(host(url)))
        if hn_url and hn_url != url:
            meta.append('<a class="meta-link" href="%s" target="_blank" rel="noopener noreferrer">HN 토론 보기</a>'
                        % esc(hn_url))
        out.append('<li class="it" data-item data-search="%s">%s%s%s<p class="meta">%s</p></li>'
                   % (srch(r.get("title", ""), r.get("title_ko", ""), summ, host(url)),
                      item_title(r, url), orig_line(r), summary_line(summ), "".join(meta)))
    return out


def reddit_rows(items):
    out = []
    for r in items:
        summ = r.get("summary_ko", "")
        meta = ['<span class="src">r/%s</span>' % esc(r.get("sub", ""))]
        if "score" in r:
            meta += ['<span>%s점</span>' % num(r.get("score", 0)), '<span>댓글 %s</span>' % num(r.get("comments", 0))]
        elif r.get("author"):
            meta.append('<span>u/%s</span>' % esc(r["author"]))
        out.append('<li class="it" data-item data-search="%s">%s%s%s<p class="meta">%s</p></li>'
                   % (srch(r.get("title", ""), r.get("title_ko", ""), summ, r.get("sub", "")),
                      item_title(r, r["url"]), orig_line(r), summary_line(summ), "".join(meta)))
    return out


CARRIED_TIP = "오늘 이 채널의 피드를 받지 못해, 이전에 수집한 영상을 실제 게시일 그대로 보여 줍니다."


def yt_rows(items):
    out = []
    for r in items:
        summ = r.get("summary_ko", "")
        meta = ['<span class="src">%s</span>' % esc(r.get("channel", ""))]
        if r.get("published"):
            meta.append('<span><time datetime="%s">%s</time> 게시</span>'
                        % (esc(r["published"]), esc(r["published"])))
        # 오늘 RSS 를 못 받아 이전에 받아 둔 영상을 이월한 경우 — 날짜는 실제 게시일 그대로
        carried = r.get("carried")
        if carried:
            meta.append('<span class="carried" title="%s">· 이전 수집분</span>' % esc(CARRIED_TIP))
        out.append('<li class="it%s" data-item data-search="%s">%s%s%s<p class="meta">%s</p></li>'
                   % (" is-carried" if carried else "",
                      srch(r.get("title", ""), r.get("title_ko", ""), summ, r.get("channel", "")),
                      item_title(r, r["url"]), orig_line(r), summary_line(summ), "".join(meta)))
    return out


def social_rows(items):
    out = []
    for r in items:
        summ = r.get("summary_ko", "")
        meta = ['<span class="src">%s</span>' % esc(r.get("handle", ""))]
        if r.get("note"):
            meta.append('<span>%s</span>' % esc(r["note"]))
        out.append('<li class="it" data-item data-search="%s">%s%s%s<p class="meta">%s</p></li>'
                   % (srch(r.get("title", ""), r.get("title_ko", ""), summ, r.get("handle", "")),
                      item_title(r, r["url"]), orig_line(r), summary_line(summ), "".join(meta)))
    return out


def section(idx, sid, title, desc, empty_text, rows, body_html, note=""):
    n = len(rows)
    head = ('<header class="sec-head"><h2 id="%s-h"><span class="num" aria-hidden="true">%s</span>'
            '<span class="sec-title">%s</span></h2><span class="cnt"><span data-count>%d</span>건</span></header>'
            '<p class="sec-desc">%s</p>%s' % (sid, ROMAN[idx], esc(title), n, esc(desc), note))
    if not rows:
        return ('<section class="sec is-empty" id="%s" data-source="%s" data-empty aria-labelledby="%s-h">%s'
                '<p class="empty"><span class="ref" aria-hidden="true">※</span> %s</p></section>'
                % (sid, sid, sid, head, esc(empty_text)))
    return ('<section class="sec" id="%s" data-source="%s" aria-labelledby="%s-h">%s%s</section>'
            % (sid, sid, sid, head, body_html))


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
        "github": ('<div class="tbl-wrap"><table class="t-repo"><caption class="sr-only">GitHub 트렌딩 저장소</caption>'
                   '<thead><tr><th scope="col" class="c-rank">순위</th><th scope="col">저장소 · 요약</th>'
                   '<th scope="col" class="c-lang">언어</th><th scope="col" class="c-star">★/일</th></tr></thead>'
                   '<tbody>%s</tbody></table></div>' % "".join(rows["github"])),
        "hn": '<ol class="items">%s</ol>' % "".join(rows["hn"]),
        "reddit": '<ol class="items">%s</ol>' % "".join(rows["reddit"]),
        "youtube": '<ol class="items cols">%s</ol>' % "".join(rows["youtube"]),
        "social": '<ol class="items">%s</ol>' % "".join(rows["social"]),
    }
    n_carried = sum(1 for r in yt if r.get("carried"))
    notes = {"youtube": ('<p class="sec-note"><span class="ref" aria-hidden="true">※</span> '
                         '<strong>이전 수집분</strong> %d건: %s</p>' % (n_carried, esc(CARRIED_TIP)))
             if n_carried else ""}

    sections = "".join(
        section(i + 1, sid, title, desc, empty, rows[sid], bodies[sid], notes.get(sid, ""))
        for i, (sid, title, _chip, desc, empty) in enumerate(SOURCES))

    # Ⅰ. 수집 현황 표 (목차 겸용)
    status_rows = []
    for i, (sid, title, _chip, _desc, _empty) in enumerate(SOURCES):
        n = len(rows[sid])
        if sid == "youtube" and n_carried:
            remark = "이전 수집분 %d건 포함" % n_carried
        elif n == 0:
            remark = "수집 건 없음"
        else:
            remark = {"github": "AI·ML 저장소", "hn": "프론트페이지", "reddit": "커뮤니티 화제 글",
                      "youtube": "새 영상", "social": "X 글"}[sid]
        status_rows.append(
            '<tr%s><th scope="row"><a href="#%s"><span class="num-s" aria-hidden="true">%s</span>%s</a></th>'
            '<td class="n">%d</td><td class="rm">%s</td></tr>'
            % (' class="zero"' if n == 0 else "", sid, ROMAN[i + 1], esc(title), n, esc(remark)))
    total = sum(len(v) for v in rows.values())

    # 주요 사항
    key_points = []
    if gh:
        top = max(gh, key=lambda r: to_int(r.get("stars_today", "")) or 0)
        key_points.append(
            '<li><span class="kp-label">최다 ★ 저장소</span><a href="%s" target="_blank" rel="noopener noreferrer">%s</a>'
            ' <span class="kp-num">하루 +%s</span><p class="sum">%s</p></li>'
            % (esc(top["url"]), esc(top.get("repo", "")), num(top.get("stars_today", 0)), esc(repo_summary(top))))
    if hn:
        top = max(hn, key=lambda r: to_int(r.get("points", 0)) or 0)
        key_points.append(
            '<li><span class="kp-label">HN 최고 화제</span><a href="%s" target="_blank" rel="noopener noreferrer">%s</a>'
            ' <span class="kp-num">%s점 · 댓글 %s</span>%s</li>'
            % (esc(top["url"]), esc(top.get("title_ko") or top.get("title", "")), num(top.get("points", 0)),
               num(top.get("comments", 0)), summary_line(top.get("summary_ko", ""))))
    fresh = [r for r in yt if not r.get("carried")]
    if fresh:
        top = max(fresh, key=lambda r: r.get("published", ""))
        key_points.append(
            '<li><span class="kp-label">최신 영상</span><a href="%s" target="_blank" rel="noopener noreferrer">%s</a>'
            ' <span class="kp-num">%s</span>%s</li>'
            % (esc(top["url"]), esc(top.get("title_ko") or top.get("title", "")), esc(top.get("channel", "")),
               summary_line(top.get("summary_ko", ""))))
    key_html = ('<h3 class="sub-h">주요 사항</h3><ul class="keys">%s</ul>' % "".join(key_points)) if key_points else ""

    # 소스 필터 칩 (내용이 있는 소스만)
    chips = ['<button type="button" class="chip" data-src="all" aria-pressed="true">전체 <span>%d</span></button>' % total]
    for sid, _t, chip, _d, _e in SOURCES:
        if rows[sid]:
            chips.append('<button type="button" class="chip" data-src="%s" aria-pressed="false">%s <span>%d</span></button>'
                         % (sid, esc(chip), len(rows[sid])))

    # 문서 머리: 시행 시각 · 결재란
    kst = kst_stamp(data.get("generated_at", ""))
    doc_no = "AIDT-%s" % (kst.strftime("%Y%m%d") if kst else "")
    issued = ("%d. %d. %d. %02d:%02d" % (kst.year, kst.month, kst.day, kst.hour, kst.minute)) if kst else ""
    md = ("%d.%d" % (kst.month, kst.day)) if kst else ""
    model = data.get("summary_model") or ""
    seal_rows = [("수집", "수집봇", md, True, "5개 소스 자동 수집"),
                 ("요약", "요약봇" if model else "생략", md if model else "", bool(model),
                  ("한국어 요약: Groq %s" % model) if model else "요약 단계를 건너뛰어 원문으로 표시"),
                 ("발행", "빌드봇", md, True, "index.html 생성·배포")]
    approval = ('<table class="approval"><caption class="sr-only">결재 (자동 처리 단계)</caption><tr>%s</tr><tr>%s</tr></table>'
                % ("".join('<th scope="col">%s</th>' % a for a, *_ in seal_rows),
                   "".join('<td title="%s"><span class="seal%s">%s</span><span class="seal-d">%s</span></td>'
                           % (esc(tip), "" if ok else " off", esc(name), esc(d))
                           for _a, name, d, ok, tip in seal_rows)))
    summary_label = ("Groq %s" % model) if model else "없음(원문 표시)"
    date_label = data.get("date_label", "")

    out = HTML
    for k, v in [("__CSS__", CSS), ("__JS__", JS), ("__HEADJS__", HEAD_JS), ("__DATE__", esc(date_label)),
                 ("__FAVICON__", FAVICON), ("__SITE__", SITE_URL), ("__REPO__", REPO_URL),
                 ("__DOCNO__", esc(doc_no)), ("__ISSUED__", esc(issued)), ("__APPROVAL__", approval),
                 ("__STATUS__", "".join(status_rows)), ("__TOTAL__", str(total)), ("__KEYS__", key_html),
                 ("__CHIPS__", "".join(chips)), ("__SECTIONS__", sections), ("__SUMMARY__", esc(summary_label)),
                 ("__I_SEARCH__", ICON_SEARCH), ("__I_SUN__", ICON_SUN), ("__I_MOON__", ICON_MOON),
                 ("__I_UP__", ICON_UP), ("__MARK__", BRAND_MARK), ("__I_EXT__", ICON_EXT)]:
        out = out.replace(k, v)
    return out


LIGHT = ("--desk:#E3E6EA;--paper:#FFFFFF;--ink:#16181C;--ink-2:#4B525C;--rule:#16181C;--hair:#D3D8DE;"
         "--fill:#F0F2F5;--navy:#1E3E7B;--navy-ink:#FFFFFF;--seal:#C62D21;--seal-off:#8A929C;"
         "--sel:rgba(30,62,123,.18);--shadow:0 1px 2px rgba(22,24,28,.06),0 12px 32px -12px rgba(22,24,28,.22)")
DARK = ("--desk:#0C0E11;--paper:#171A1F;--ink:#E8EAED;--ink-2:#A9B0BA;--rule:#C9CED5;--hair:#2D333B;"
        "--fill:#1F2329;--navy:#9DB9F2;--navy-ink:#0C0E11;--seal:#FF7B6E;--seal-off:#6B737D;"
        "--sel:rgba(157,185,242,.25);--shadow:0 1px 2px rgba(0,0,0,.4),0 16px 40px -16px rgba(0,0,0,.7)")

CSS = """
:root{__LIGHT__;color-scheme:light;
--serif:'Nanum Myeongjo','Noto Serif KR',AppleMyungjo,'Batang',serif;
--sans:'Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic',system-ui,sans-serif;
--s1:4px;--s2:8px;--s3:12px;--s4:16px;--s5:24px;--s6:32px;--s7:48px;--s8:64px}
:root[data-theme="dark"]{__DARK__;color-scheme:dark}
@media(prefers-color-scheme:dark){:root:not([data-theme="light"]){__DARK__;color-scheme:dark}}
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth;scroll-padding-top:72px;-webkit-text-size-adjust:100%}
body{background:var(--desk);color:var(--ink);font-family:var(--sans);font-size:16px;line-height:1.65;
  -webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums;word-break:keep-all;overflow-wrap:anywhere;caret-color:var(--navy)}
::selection{background:var(--sel);color:inherit}
a{color:inherit;text-underline-offset:3px;text-decoration-thickness:1px}
:focus-visible{outline:2px solid var(--navy);outline-offset:2px;border-radius:2px}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
.hidden{display:none!important}
.skip{position:fixed;left:12px;top:12px;z-index:60;background:var(--navy);color:var(--navy-ink);padding:12px 16px;font-weight:700}
.skip:not(:focus){opacity:0;pointer-events:none;clip-path:inset(50%)}
svg{flex:none}

/* 상단 막대 */
.bar{position:sticky;top:0;z-index:40;background:var(--paper);border-bottom:1px solid var(--hair)}
.bar-in{max-width:1000px;margin:0 auto;padding:0 var(--s5);height:60px;display:flex;align-items:center;gap:var(--s4)}
.brand{display:flex;align-items:center;gap:10px;text-decoration:none;font-weight:700;font-size:15px;white-space:nowrap;min-height:44px;min-width:44px}
.brand .mark{width:26px;height:26px;color:var(--ink)}
.tools{margin-left:auto;display:flex;align-items:center;gap:var(--s2);flex:1;justify-content:flex-end;min-width:0}
.search{display:flex;align-items:center;gap:var(--s2);height:44px;padding:0 12px;border:1px solid var(--hair);background:var(--fill);
  max-width:340px;flex:1;min-width:0;transition:border-color .15s}
.search:focus-within{border-color:var(--navy)}
.search svg{width:17px;height:17px;color:var(--ink-2)}
.search input{flex:1;min-width:0;height:100%;background:none;border:0;outline:none;color:var(--ink);font:inherit;font-size:15px}
.search input::placeholder{color:var(--ink-2);opacity:1}
.search input::-webkit-search-cancel-button{display:none}
.search kbd{font:600 12px/1 var(--sans);color:var(--ink-2);border:1px solid var(--hair);background:var(--paper);padding:3px 7px}
.icon-btn{display:grid;place-items:center;width:44px;height:44px;border:1px solid var(--hair);background:var(--paper);color:var(--ink);cursor:pointer;transition:border-color .15s,color .15s}
.icon-btn:hover{border-color:var(--navy);color:var(--navy)}
.icon-btn svg{width:19px;height:19px}
.icon-btn .moon{display:none}
:root[data-theme="dark"] .icon-btn .sun{display:none}
:root[data-theme="dark"] .icon-btn .moon{display:block}
@media(prefers-color-scheme:dark){:root:not([data-theme="light"]) .icon-btn .sun{display:none}:root:not([data-theme="light"]) .icon-btn .moon{display:block}}

/* 보고서 용지 */
.desk{padding:var(--s6) var(--s5) var(--s8)}
.sheet{max-width:1000px;margin:0 auto;background:var(--paper);box-shadow:var(--shadow);padding:var(--s7) 56px var(--s8)}
.doc-meta{display:flex;flex-wrap:wrap;justify-content:space-between;gap:var(--s1) var(--s4);font-size:13px;color:var(--ink-2);
  padding-bottom:var(--s2);border-bottom:1px solid var(--hair)}
.doc-head{display:grid;grid-template-columns:1fr auto;gap:var(--s5);align-items:center;margin:var(--s5) 0 var(--s5)}
.title-box{border-top:3px solid var(--rule);border-bottom:3px double var(--rule);padding:var(--s4) 0 var(--s3)}
.doc-title{font-family:var(--serif);font-weight:800;font-size:clamp(1.9rem,4.4vw,2.75rem);line-height:1.2;letter-spacing:-.02em}
.doc-sub{margin-top:var(--s2);font-size:15px;color:var(--ink-2)}
.approval{border-collapse:collapse;text-align:center;font-size:12px}
.approval th,.approval td{border:1px solid var(--rule);width:78px}
.approval th{background:var(--fill);font-weight:500;padding:3px 0;letter-spacing:.3em;text-indent:.3em}
.approval td{height:88px;vertical-align:middle;padding:var(--s1) 0}
.seal{display:inline-grid;place-items:center;width:58px;height:58px;border-radius:50%;border:2px solid var(--seal);color:var(--seal);
  font-family:var(--serif);font-weight:800;font-size:14px;letter-spacing:-.06em;box-shadow:inset 0 0 0 2px var(--paper),inset 0 0 0 3px var(--seal);
  transform:rotate(-8deg)}
.approval td:nth-child(2) .seal{transform:rotate(5deg)}
.approval td:nth-child(3) .seal{transform:rotate(-3deg)}
.seal.off{border-style:dashed;color:var(--seal-off);border-color:var(--seal-off);box-shadow:none;transform:none;font-family:var(--sans);font-weight:500}
.seal-d{display:block;font-size:11px;color:var(--ink-2);margin-top:2px;min-height:1em}
@media(prefers-reduced-motion:no-preference){
  .seal:not(.off){animation:stamp .5s cubic-bezier(.16,1,.3,1) both}
  .approval td:nth-child(2) .seal{animation-delay:.12s}
  .approval td:nth-child(3) .seal{animation-delay:.24s}
}
@keyframes stamp{from{opacity:0;scale:1.35}to{opacity:1;scale:1}}
.fields{display:grid;grid-template-columns:auto 1fr;border-top:1px solid var(--rule);border-bottom:1px solid var(--rule);font-size:14.5px}
.fields dt,.fields dd{padding:var(--s2) var(--s3);border-bottom:1px solid var(--hair)}
.fields dt{background:var(--fill);font-weight:500;letter-spacing:.5em;text-indent:.5em;white-space:nowrap;text-align:center}
.fields dt:nth-last-of-type(1),.fields dd:last-of-type{border-bottom:0}

/* 절 머리 */
.sec,.overview{margin-top:var(--s8)}
.overview{margin-top:var(--s7)}
.sec-head{display:flex;align-items:flex-end;gap:var(--s3);border-bottom:2px solid var(--rule);padding-bottom:var(--s2)}
.sec-head h2{display:flex;align-items:center;gap:var(--s3);font-family:var(--serif);font-weight:800;font-size:1.6rem;line-height:1.25;letter-spacing:-.01em}
.num{display:inline-grid;place-items:center;min-width:38px;height:38px;padding:0 6px;background:var(--navy);color:var(--navy-ink);
  font-family:var(--serif);font-weight:800;font-size:1.15rem}
.cnt{margin-left:auto;font-size:14px;color:var(--ink-2);white-space:nowrap;padding-bottom:4px}
.cnt [data-count]{font-weight:700;color:var(--ink)}
.sec-desc{font-size:14px;color:var(--ink-2);margin-top:var(--s2)}
.sec-note{font-size:14px;margin-top:var(--s3);padding:var(--s2) var(--s3);background:var(--fill);color:var(--ink)}
.ref{font-family:var(--serif);font-weight:800;margin-right:2px}
.sub-h{font-family:var(--serif);font-weight:800;font-size:1.15rem;margin:var(--s6) 0 var(--s2)}
.sub-h::before{content:"□";font-family:var(--sans);font-weight:400;margin-right:8px}

/* Ⅰ. 수집 현황 */
.status{width:100%;border-collapse:collapse;margin-top:var(--s4);font-size:15px}
.status th,.status td{border-bottom:1px solid var(--hair);padding:var(--s2) var(--s3);text-align:left}
.status thead th{background:var(--fill);font-weight:500;font-size:13px;color:var(--ink-2);border-top:1px solid var(--rule);border-bottom:1px solid var(--rule)}
.status tbody th{font-weight:500}
.status tbody th a{display:flex;align-items:center;gap:10px;min-height:40px;text-decoration:none}
.status tbody th a:hover{color:var(--navy);text-decoration:underline}
.num-s{display:inline-grid;place-items:center;width:24px;height:24px;border:1px solid var(--navy);color:var(--navy);font-family:var(--serif);font-weight:800;font-size:12px}
.status .n{text-align:right;font-weight:700;width:5em}
.status .rm{color:var(--ink-2);font-size:14px;width:46%}
.status tr.zero .n,.status tr.zero th{color:var(--ink-2)}
.status tfoot th,.status tfoot td{border-top:1px solid var(--rule);border-bottom:2px solid var(--rule);font-weight:700;background:var(--fill)}
.status tfoot th{letter-spacing:.5em}
.status .c-n{text-align:right}
.keys{list-style:none;display:grid;gap:var(--s4)}
.keys li{padding-left:22px;position:relative}
.keys li::before{content:"○";position:absolute;left:0;top:0;color:var(--ink-2)}
.keys a{font-weight:700;text-decoration:underline;text-decoration-color:var(--hair)}
.keys a:hover{color:var(--navy);text-decoration-color:currentColor}
.kp-label{display:inline-block;font-size:13px;font-weight:500;color:var(--navy);margin-right:var(--s2)}
.kp-num{font-size:14px;color:var(--ink-2);white-space:nowrap}
.keys .sum{margin-top:2px}

/* 필터 */
.filter{display:flex;align-items:center;gap:var(--s3);margin-top:var(--s7);padding:var(--s3) 0;border-top:1px solid var(--hair);border-bottom:1px solid var(--hair)}
.filter-l{font-size:13px;color:var(--ink-2);white-space:nowrap}
.chips{display:flex;flex-wrap:wrap;gap:var(--s2)}
.chip{font:inherit;font-size:14px;font-weight:500;min-height:44px;padding:0 14px;border:1px solid var(--hair);background:var(--paper);color:var(--ink);cursor:pointer;white-space:nowrap;transition:border-color .15s,background-color .15s,color .15s}
.chip span{color:var(--ink-2);font-weight:400;margin-left:2px}
.chip:hover{border-color:var(--navy)}
.chip[aria-pressed="true"]{background:var(--navy);border-color:var(--navy);color:var(--navy-ink)}
.chip[aria-pressed="true"] span{color:inherit;opacity:.8}

/* 항목 (개조식) */
.items{list-style:none;margin-top:var(--s2)}
.it{position:relative;padding:var(--s4) 0 var(--s4) 26px;border-bottom:1px solid var(--hair)}
.it::before{content:"○";position:absolute;left:0;top:var(--s4);color:var(--ink-2);line-height:1.65}
.it-title{font-size:17px;font-weight:700;line-height:1.5}
.it-title a{text-decoration:none}
.it-title a:hover{color:var(--navy);text-decoration:underline}
.orig{font-size:13px;color:var(--ink-2);line-height:1.45;margin-top:2px}
.sum{font-size:15px;line-height:1.65;margin-top:var(--s2);padding-left:14px;position:relative;max-width:68ch}
.sum::before{content:"-";position:absolute;left:0;color:var(--ink-2)}
.meta{display:flex;flex-wrap:wrap;align-items:center;gap:var(--s1) 14px;margin-top:var(--s2);font-size:13px;color:var(--ink-2)}
.meta .src{color:var(--ink);font-weight:500}
.meta .host{overflow-wrap:anywhere}
.meta-link{display:inline-flex;align-items:center;min-height:32px;color:var(--navy);font-weight:500;text-decoration:underline}
.meta-link:hover{text-decoration-thickness:2px}
.carried{color:var(--ink);font-weight:500;cursor:help;text-decoration:underline dotted var(--ink-2);text-underline-offset:3px}
.is-carried .it-title{color:var(--ink-2)}
@media(min-width:900px){.items.cols{display:grid;grid-template-columns:1fr 1fr;column-gap:var(--s6)}}

/* GitHub 표 */
.tbl-wrap{margin-top:var(--s3)}
.t-repo{width:100%;border-collapse:collapse}
.t-repo thead th{background:var(--fill);font-size:13px;font-weight:500;color:var(--ink-2);text-align:left;padding:var(--s2) var(--s3);border-bottom:1px solid var(--rule)}
.t-repo td{padding:var(--s3);border-bottom:1px solid var(--hair);vertical-align:top}
.t-repo .c-rank{width:3.2em;text-align:center;font-weight:700}
.t-repo td.c-rank{font-family:var(--serif);font-weight:800;font-size:17px;padding-top:13px}
.t-repo .c-lang{width:10.5em;font-size:13px;white-space:nowrap}
.t-repo .c-star{width:6.5em;text-align:right;font-weight:700;white-space:nowrap}
.t-repo td.c-lang,.t-repo td.c-star{padding-top:15px}
.repo{font-weight:700;font-size:16px;text-decoration:none;overflow-wrap:anywhere}
.repo:hover{color:var(--navy);text-decoration:underline}
.t-repo .sum{margin-top:2px;padding-left:0;font-size:14.5px}
.t-repo .sum::before{content:none}
.lang{display:inline-flex;align-items:center;gap:6px;color:var(--ink-2)}
.lang .dot{width:9px;height:9px;flex:none}
.none{color:var(--ink-2)}
@media(max-width:640px){
  .t-repo thead{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)}
  .t-repo,.t-repo tbody{display:block}
  .t-repo tr{display:grid;grid-template-columns:2.2em 1fr auto;column-gap:var(--s2);padding:var(--s3) 0;border-bottom:1px solid var(--hair)}
  .t-repo td{border:0;padding:0}
  .t-repo td.c-rank{grid-row:1 / span 2;text-align:left;width:auto;padding-top:0;font-size:16px}
  .t-repo td.c-repo{grid-column:2 / 4}
  .t-repo td.c-lang{grid-column:2;width:auto;padding-top:6px}
  .t-repo td.c-star{grid-column:3;width:auto;padding-top:6px;font-size:14px}
}

/* 빈 상태 · 맺음 */
.empty{margin-top:var(--s3);padding:var(--s4);border:1px dashed var(--hair);color:var(--ink-2);font-size:15px}
.empty .ref{color:var(--ink)}
.no-results{margin-top:var(--s7);text-align:center}
.linkish{font:inherit;color:var(--navy);background:none;border:0;text-decoration:underline;cursor:pointer;min-height:44px;padding:0 4px}
.end{margin-top:var(--s7);text-align:right;font-family:var(--serif);font-weight:800;font-size:1.15rem}
.colophon{max-width:1000px;margin:var(--s5) auto 0;font-size:13px;color:var(--ink-2);display:flex;flex-wrap:wrap;justify-content:space-between;gap:var(--s2) var(--s5)}
.colophon a{color:var(--ink);font-weight:500}
.ext{width:12px;height:12px;vertical-align:-1px;margin-left:2px}

.to-top{position:fixed;right:20px;bottom:20px;z-index:45;width:48px;height:48px;display:grid;place-items:center;background:var(--paper);color:var(--ink);
  border:1px solid var(--rule);box-shadow:var(--shadow);cursor:pointer;opacity:0;pointer-events:none;transition:opacity .2s,transform .2s;transform:translateY(8px)}
.to-top.show{opacity:1;pointer-events:auto;transform:none}
.to-top:hover{color:var(--navy);border-color:var(--navy)}
.to-top svg{width:20px;height:20px}

::-webkit-scrollbar{width:12px;height:12px}
::-webkit-scrollbar-track{background:var(--desk)}
::-webkit-scrollbar-thumb{background:var(--hair);border:3px solid var(--desk)}

@media(max-width:760px){
  .bar-in{padding:0 var(--s4);gap:var(--s3)}
  .brand .name{display:none}
  .search kbd{display:none}
  .desk{padding:0 0 var(--s7)}
  .sheet{box-shadow:none;padding:var(--s5) var(--s4) var(--s7)}
  .doc-head{grid-template-columns:1fr;gap:var(--s4)}
  .approval{justify-self:end}
  .approval th,.approval td{width:68px}
  .approval td{height:76px}
  .seal{width:48px;height:48px;font-size:12px}
  .sec-head h2{font-size:1.35rem}
  .num{min-width:32px;height:32px;font-size:1rem}
  .sec,.overview{margin-top:var(--s7)}
  .fields{font-size:14px}
  .fields dt{letter-spacing:.2em;text-indent:.2em}
  .filter{align-items:flex-start;flex-direction:column;gap:var(--s2)}
  .colophon{padding:0 var(--s4)}
  .status .rm{display:none}
}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important;scroll-behavior:auto!important}}
@media print{.bar,.filter,.to-top{display:none}.desk{padding:0}.sheet{box-shadow:none}}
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

  var q=document.getElementById('q');
  var secs=Array.prototype.slice.call(document.querySelectorAll('.sec'));
  var chips=Array.prototype.slice.call(document.querySelectorAll('.chip'));
  var noRes=document.getElementById('noResults');
  var activeSrc='all';
  function apply(){
    var term=(q&&q.value?q.value:'').trim().toLowerCase();
    var filtering=!!term||activeSrc!=='all';
    var any=false;
    secs.forEach(function(sec){
      var srcOk=activeSrc==='all'||sec.getAttribute('data-source')===activeSrc;
      if(sec.hasAttribute('data-empty')){ sec.classList.toggle('hidden',filtering); return; }
      var items=sec.querySelectorAll('[data-item]'), vis=0;
      Array.prototype.forEach.call(items,function(it){
        var show=srcOk&&(!term||(it.getAttribute('data-search')||'').indexOf(term)>-1);
        it.classList.toggle('hidden',!show); if(show)vis++;
      });
      sec.classList.toggle('hidden',!(srcOk&&vis>0));
      var b=sec.querySelector('[data-count]'); if(b)b.textContent=vis;
      if(srcOk&&vis>0)any=true;
    });
    if(noRes)noRes.classList.toggle('hidden',any||!filtering);
  }
  if(q){
    q.addEventListener('input',apply);
    q.addEventListener('keydown',function(e){ if(e.key==='Escape'){q.value='';apply();q.blur();} });
  }
  function pick(c){
    chips.forEach(function(x){x.setAttribute('aria-pressed',x===c?'true':'false');});
    activeSrc=c.getAttribute('data-src')||'all'; apply();
  }
  chips.forEach(function(c){ c.addEventListener('click',function(){ pick(c); }); });
  var clr=document.getElementById('clearSearch');
  if(clr){ clr.addEventListener('click',function(){ if(q){q.value='';} if(chips[0]){pick(chips[0]);} else {apply();} if(q){q.focus();} }); }
  document.addEventListener('keydown',function(e){
    var t=e.target, typing=t&&(t.tagName==='INPUT'||t.tagName==='TEXTAREA'||t.isContentEditable);
    if(e.key==='/'&&!typing&&!e.ctrlKey&&!e.metaKey&&!e.altKey){ e.preventDefault(); if(q){q.focus();} }
  });
  var top=document.getElementById('toTop');
  if(top){
    var onScroll=function(){ top.classList.toggle('show',window.scrollY>900); };
    window.addEventListener('scroll',onScroll,{passive:true}); onScroll();
    top.addEventListener('click',function(){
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
<meta name="description" content="매일 자동으로 쓰는 AI 동향 보고서 — GitHub Trending, Hacker News, Reddit, AI 유튜브, 화제의 SNS를 한국어 요약과 함께 한 장에.">
<meta name="theme-color" content="#FFFFFF" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#171A1F" media="(prefers-color-scheme: dark)">
<link rel="canonical" href="__SITE__">
<link rel="icon" href="__FAVICON__">
<meta property="og:type" content="website">
<meta property="og:site_name" content="AI 데일리 트렌드">
<meta property="og:title" content="AI 데일리 트렌드 — 오늘의 AI 동향 보고">
<meta property="og:description" content="GitHub·Hacker News·Reddit·AI 유튜브·SNS의 AI 핵심 이슈를 매일 자동 수집·한국어 요약해 한 장에.">
<meta property="og:url" content="__SITE__">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="AI 데일리 트렌드">
<meta name="twitter:description" content="GitHub·HN·Reddit·AI 유튜브·SNS의 AI 핵심 이슈를 매일 한국어 요약과 함께.">
<script>__HEADJS__</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Nanum+Myeongjo:wght@800&family=Noto+Sans+KR:wght@400;500;700&display=swap" rel="stylesheet">
<style>__CSS__</style>
</head>
<body>
<a class="skip" href="#main">본문 바로가기</a>
<header class="bar" id="top"><div class="bar-in">
  <a class="brand" href="#top">__MARK__<span class="name">AI 데일리 트렌드</span></a>
  <div class="tools">
    <label class="search">__I_SEARCH__<span class="sr-only">제목·요약 검색</span>
      <input id="q" type="search" placeholder="제목·요약 검색" autocomplete="off" enterkeyhint="search"><kbd aria-hidden="true">/</kbd></label>
    <button id="theme" class="icon-btn" type="button" aria-label="화면 밝기 전환">__I_SUN____I_MOON__</button>
  </div>
</div></header>
<main id="main" class="desk">
<article class="sheet" aria-labelledby="doc-title">
  <div class="doc-meta"><span>문서번호 __DOCNO__</span><span>시행 <time>__ISSUED__</time> (KST)</span></div>
  <div class="doc-head">
    <div class="title-box">
      <h1 class="doc-title" id="doc-title">AI 동향 일일 보고</h1>
      <p class="doc-sub">__DATE__ · GitHub · Hacker News · Reddit · YouTube · SNS</p>
    </div>
    __APPROVAL__
  </div>
  <dl class="fields">
    <dt>수신</dt><dd>오늘의 AI 소식을 챙기는 개발자</dd>
    <dt>내용</dt><dd>다섯 곳에서 AI 관련 글만 골라 모으고, 제목을 한국어로 옮겨 한 줄 요약을 붙였습니다. 원문 제목은 작게 함께 적었습니다.</dd>
    <dt>주기</dt><dd>매일 1회 자동 수집 · 요약 · 발행 (사람 손을 거치지 않음)</dd>
  </dl>

  <section class="overview" id="overview" aria-labelledby="overview-h">
    <header class="sec-head"><h2 id="overview-h"><span class="num" aria-hidden="true">Ⅰ</span><span class="sec-title">수집 현황</span></h2>
      <span class="cnt"><span>__TOTAL__</span>건</span></header>
    <table class="status">
      <caption class="sr-only">소스별 수집 건수 (각 소스로 바로 가기)</caption>
      <thead><tr><th scope="col">구분</th><th scope="col" class="c-n">건수</th><th scope="col" class="rm">비고</th></tr></thead>
      <tbody>__STATUS__</tbody>
      <tfoot><tr><th scope="row">계</th><td class="n">__TOTAL__</td><td class="rm"></td></tr></tfoot>
    </table>
    __KEYS__
  </section>

  <div class="filter"><span class="filter-l" id="filter-l">골라 보기</span>
    <div class="chips" role="group" aria-labelledby="filter-l">__CHIPS__</div></div>

  __SECTIONS__

  <p id="noResults" class="empty no-results hidden" role="status"><span class="ref" aria-hidden="true">※</span> 찾는 항목이 없습니다. 다른 낱말로 찾아 보거나 <button type="button" class="linkish" id="clearSearch">검색 지우기</button></p>
  <p class="end">끝.</p>
</article>
<footer class="colophon">
  <span>마지막 갱신 __DATE__ · 출처 GitHub, Hacker News, Reddit, YouTube, X · 요약 __SUMMARY__</span>
  <a href="__REPO__" target="_blank" rel="noopener noreferrer">소스 코드__I_EXT__</a>
</footer>
</main>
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
