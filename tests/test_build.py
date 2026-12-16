"""build.render 의 화면 상태 테스트 — 이월 영상 표시, 빈 소스, 요약 없음, 이스케이프. 네트워크 없음.

실행: python -m unittest discover -s tests
"""
import pathlib, re, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import build  # noqa: E402


def base(**over):
    d = {
        "generated_at": "2026-12-15T21:05:00+00:00",
        "date_label": "2026년 12월 16일 (수)",
        "github_trending": [
            {"repo": "acme/agent-kit", "url": "https://github.com/acme/agent-kit", "desc": "",
             "stars_today": 1200, "lang": "Python", "summary_ko": "acme/agent-kit: 에이전트 도구 모음"},
            {"repo": "acme/small", "url": "https://github.com/acme/small", "desc": "tiny", "stars_today": "30", "lang": ""},
        ],
        "hackernews": [{"title": "Big model", "title_ko": "큰 모델", "url": "https://example.com/a",
                        "hn_url": "https://news.ycombinator.com/item?id=1", "points": 300, "comments": 40,
                        "summary_ko": "요약"}],
        "reddit": [],
        "youtube": [
            {"title": "New", "title_ko": "새 영상", "channel": "Chan A", "url": "https://youtube.com/watch?v=a",
             "published": "2026-12-15"},
            {"title": "Old", "title_ko": "옛 영상", "channel": "Chan B", "url": "https://youtube.com/watch?v=b",
             "published": "2026-12-02", "carried": True},
        ],
        "social": [],
        "summary_model": "openai/gpt-oss-120b",
    }
    d.update(over)
    return d


class RenderTest(unittest.TestCase):
    def test_carried_video_keeps_label_and_real_date(self):
        out = build.render(base())
        self.assertIn('<span class="carried" title="', out)
        self.assertIn('datetime="2026-12-02"', out)
        self.assertEqual(out.count('<span class="carried" title="'), 1)   # 새 영상에는 붙지 않는다
        self.assertIn("이전 수집분 1건 포함", out)                # 유튜브 절 안내

    def test_empty_sources_render_intentional_empty_state(self):
        out = build.render(base())
        for sid in ("reddit", "social"):
            m = re.search(r'<section class="sec is-empty" id="%s"[^>]*data-empty' % sid, out)
            self.assertIsNotNone(m, sid)
        self.assertIn("오늘 수집된 글이 없습니다", out)
        # 빈 소스는 필터 칩을 만들지 않는다
        self.assertNotIn('data-src="reddit"', out)
        self.assertIn('data-src="youtube"', out)

    def test_all_sources_empty_still_builds(self):
        out = build.render(base(github_trending=[], hackernews=[], youtube=[], summary_model=None))
        self.assertEqual(out.count("data-empty aria-labelledby"), 5)
        self.assertIn("없음(원문 표시)", out)
        self.assertIn('data-summary="off"', out)                   # 요약 단계 생략 표시

    def test_repo_name_prefix_is_stripped_from_summary(self):
        out = build.render(base())
        self.assertIn("<p class=\"sum\">에이전트 도구 모음</p>", out)

    def test_nsfw_repo_is_not_shown(self):
        gh = base()["github_trending"] + [{"repo": "x/Hentai-Park", "url": "https://github.com/x/Hentai-Park",
                                           "stars_today": 9999, "lang": "TypeScript"}]
        out = build.render(base(github_trending=gh))
        self.assertNotIn("Hentai", out)

    def test_favicon_and_escaping_do_not_break_markup(self):
        hn = [{"title": '<script>alert(1)</script>', "url": 'https://e.com/?a="x"', "points": 1, "comments": 0}]
        out = build.render(base(hackernews=hn))
        self.assertNotIn("<script>alert", out)
        icon = re.search(r'<link rel="icon" href="([^"]*)">', out)
        self.assertIsNotNone(icon)
        self.assertNotIn("<", icon.group(1))                       # data URI 가 속성을 끊지 않는다

    def test_empty_sources_are_folded_after_the_feed(self):
        out = build.render(base())
        # 항목이 있는 소스가 먼저, 빈 소스는 맨 아래 묶음에(매일 비는 소스가 화면 가운데를 차지하지 않게)
        self.assertLess(out.index('id="youtube"'), out.index('id="off"'))
        self.assertLess(out.index('id="off"'), out.index('id="reddit"'))
        self.assertIn("오늘 비어 있는 소스", out)
        self.assertIn('<a href="#reddit">Reddit</a>', out)          # 소스 목록 아래 조용한 안내
        self.assertNotIn('class="src is-zero"', out)                # 0건 소스는 목록 줄로 두지 않는다

    def test_all_empty_day_has_one_clear_message(self):
        out = build.render(base(github_trending=[], hackernews=[], youtube=[], summary_model=None))
        self.assertIn("오늘은 수집된 항목이 없습니다", out)
        self.assertIn("소스별 상태", out)
        self.assertNotIn('data-src="all"', out)                     # 고를 소스가 없으면 탭도 없다
        self.assertNotIn('id="brief"', out)

    def test_lead_picks_say_why_and_skip_carried_and_nsfw(self):
        gh = base()["github_trending"] + [{"repo": "x/Hentai-Park", "url": "https://github.com/x/Hentai-Park",
                                           "stars_today": 9999, "lang": "TypeScript"}]
        out = build.render(base(github_trending=gh))
        lead = out[out.index('id="brief"'):out.index("</section>", out.index('id="brief"'))]
        for why in ("오늘 별 1위", "최고 점수", "가장 새 영상"):
            self.assertIn(why, lead)
        self.assertIn("acme/<wbr>agent-kit", lead)                  # 걸러진 저장소 대신 실제 1위
        self.assertIn("새 영상", lead)
        self.assertNotIn("옛 영상", lead)                           # 이월분은 '가장 새 영상'이 될 수 없다

    def test_hn_comment_count_links_to_discussion(self):
        out = build.render(base())
        self.assertRegex(out, r'<a class="m m-link" href="https://news\.ycombinator\.com/item\?id=1"[^>]*>.*?댓글 40')
        # 글 주소가 곧 토론 주소(Ask HN 등)면 같은 곳으로 가는 링크를 두 번 만들지 않는다
        same = [{"title": "Ask HN: x", "url": "https://news.ycombinator.com/item?id=2",
                 "hn_url": "https://news.ycombinator.com/item?id=2", "points": 5, "comments": 3}]
        out = build.render(base(hackernews=same))
        self.assertEqual(out.count('href="https://news.ycombinator.com/item?id=2"'), 2)   # 제목 + 먼저 볼 만한 것

    def test_stamp_carries_machine_time_for_stale_notice(self):
        out = build.render(base())
        self.assertIn('<time id="stamp" datetime="2026-12-16T06:05+09:00" data-hm="06:05">', out)
        self.assertIn('id="stale" class="stale hidden"', out)        # JS 가 이틀 넘게 멈췄을 때만 보여 준다

    def test_issued_time_is_kst(self):
        out = build.render(base())
        self.assertIn('datetime="2026-12-16T06:05+09:00"', out)
        self.assertIn("12월 16일 06:05", out)
        self.assertIn("12월 16일 수요일", out)


if __name__ == "__main__":
    unittest.main()
