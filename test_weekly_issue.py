"""Tests for the collector's pure logic (no claude, no files)."""
import re
import unittest

import weekly_issue as w

P = [
    {"ai_reason": "PDF parsing for RAG is painful", "evidence_quote": "spent 3 weeks fighting PDF tables",
     "url": "https://a", "ai_score": 5, "score": 8, "sources": ["SaaS"]},
    {"ai_reason": "founders cannot sell", "evidence_quote": "I keep losing deals",
     "url": "https://b", "ai_score": 4, "score": 9, "sources": ["startups"]},
    {"ai_reason": "founders cannot sell 2", "evidence_quote": "no one replies to my cold emails",
     "url": "https://c", "ai_score": 3, "score": 2, "sources": ["SaaS"]},
]

# the honest-counter contract: the page/digest never claims "same pain × N",
# only "N posts in this topic"
BANNED = re.compile(r"(?i)reported|same pain|same thing|&times;|(\d+)\s*×")


class TestIdentityThemes(unittest.TestCase):
    def test_one_theme_per_pain_with_reason_label(self):
        ts = w.identity_themes(P)
        self.assertEqual(len(ts), 3)
        self.assertEqual(ts[0], {"label": "PDF parsing for RAG is painful", "members": [0]})


class TestIssueData(unittest.TestCase):
    def test_sorts_by_count_then_score_and_caps_top_n(self):
        themes = [{"label": "solo", "members": [0]},
                  {"label": "sales", "members": [1, 2]}]
        issue = w.issue_data(P, themes, top_n=1, week="2026-W27")
        self.assertEqual(len(issue["themes"]), 1)
        self.assertEqual(issue["themes"][0]["label"], "sales")   # bigger section first
        self.assertEqual(issue["themes"][0]["count"], 2)

    def test_every_member_carries_its_own_quote_url_and_pain(self):
        themes = [{"label": "sales", "members": [1, 2]}]
        issue = w.issue_data(P, themes, top_n=5, week="2026-W27")
        ms = issue["themes"][0]["members"]
        self.assertEqual(len(ms), 2)
        # sorted by ai_score desc: pain 1 (4) before pain 2 (3)
        self.assertEqual([m["url"] for m in ms], ["https://b", "https://c"])
        self.assertEqual(ms[0]["quote"], "I keep losing deals")
        self.assertEqual(ms[1]["quote"], "no one replies to my cold emails")
        self.assertEqual(ms[0]["pain"], "founders cannot sell")
        self.assertTrue(all(m.get("source") for m in ms))

    def test_count_equals_member_count(self):
        themes = [{"label": "sales", "members": [1, 2]}]
        issue = w.issue_data(P, themes, top_n=5, week="2026-W27")
        t = issue["themes"][0]
        self.assertEqual(t["count"], len(t["members"]))

    def test_urls_come_from_source_items(self):
        issue = w.issue_data(P, w.identity_themes(P), top_n=5, week="2026-W27")
        urls = {m["url"] for t in issue["themes"] for m in t["members"]}
        self.assertTrue(urls <= {"https://a", "https://b", "https://c"})


class TestRenderTxt(unittest.TestCase):
    def _issue(self):
        themes = [{"label": "client acquisition", "members": [1, 2]},
                  {"label": "PDF parsing", "members": [0]}]
        return w.issue_data(P, themes, top_n=5, week="2026-W27")

    def test_all_quotes_and_urls_present(self):
        txt = w.render_txt(self._issue())
        for q in ("I keep losing deals", "no one replies to my cold emails",
                  "spent 3 weeks fighting PDF tables"):
            self.assertIn(q, txt)
        for u in ("https://a", "https://b", "https://c"):
            self.assertIn(u, txt)

    def test_counter_is_posts_in_topic_not_same_pain(self):
        txt = w.render_txt(self._issue())
        self.assertIn("2 posts", txt)
        self.assertIsNone(BANNED.search(txt), "digest must not claim same-pain counting")

    def test_no_first_person_in_framing(self):
        txt = w.render_txt(self._issue())
        # framing: a service, not first person. Quote/url lines are indented — skip them.
        frame = " ".join(l for l in txt.splitlines() if not l.startswith("   "))
        self.assertIsNone(re.search(r"(?i)\b(i|my|me|we|our)\b", frame),
                          "the issue framing must not contain first person")


class TestValidateThemes(unittest.TestCase):
    def test_dedups_ids_across_themes_and_drops_out_of_range(self):
        raw = [{"theme": "sales", "members": [1, 2, 2, 99]},
               {"theme": "dup", "members": [1]},
               "garbage"]
        themes, uncovered = w.validate_themes(raw, n=3)
        self.assertEqual(themes, [{"label": "sales", "members": [1, 2]}])
        self.assertEqual(uncovered, [0])

    def test_generic_bucket_label_dropped_to_identity(self):
        # W28 leak: "Growth & Scaling Challenges" was a catch-all bucket hiding a job ad and a happy review
        raw = [{"theme": "Growth & Scaling Challenges", "members": [0, 1]}]
        themes, uncovered = w.validate_themes(raw, 2)
        self.assertEqual(themes, [])
        self.assertEqual(uncovered, [0, 1])   # members fall back to their own sections

    def test_concrete_topic_label_kept(self):
        raw = [{"theme": "client acquisition", "members": [0, 1]}]
        themes, uncovered = w.validate_themes(raw, 2)
        self.assertEqual(len(themes), 1)
        self.assertEqual(uncovered, [])

    def test_theme_prompt_asks_for_topics_not_same_pain(self):
        p = w.build_theme_prompt([{"ai_reason": "x", "evidence_quote": "y"}])
        self.assertIn("TOPIC", p)                 # sections are topics…
        self.assertNotIn("THE SAME", p)           # …not "the same pain" claims
        self.assertIn("catch-all", p)             # vague bucket labels still banned

    def test_empty_or_unlabeled_groups_dropped(self):
        themes, uncovered = w.validate_themes([{"theme": "", "members": [0]}], n=1)
        self.assertEqual(themes, [])
        self.assertEqual(uncovered, [0])


class TestBuildThemesFallback(unittest.TestCase):
    def test_runner_failure_falls_back_to_identity(self):
        def boom(prompt, model=None):
            raise RuntimeError("claude unavailable")
        ts = w.build_themes(P, use_ai=True, runner=boom)
        self.assertEqual(ts, w.identity_themes(P))


class TestRenderHtml(unittest.TestCase):
    def _issue(self, quote='he said <b>"ship"</b> & it broke'):
        themes = [{"label": "client acquisition", "count": 2, "members": [
            {"pain": "founders cannot sell", "quote": quote,
             "url": "https://x", "source": "🔴 r/SaaS", "ai_score": 5},
            {"pain": "cold email is dead", "quote": "no one replies to my cold emails",
             "url": "https://y", "source": "🟠 HN", "ai_score": 4}]}]
        return {"week": "2026-W27", "pains_total": 2, "themes": themes}

    def test_quote_present_and_escaped_no_js(self):
        page = w.render_html(self._issue())
        self.assertIn("&lt;b&gt;", page)                 # dangerous html is escaped
        self.assertNotIn('<b>"ship"', page)              # no raw html from the data
        self.assertNotIn("<script", page.lower())        # no JS (the phone rule)
        self.assertNotIn("http-equiv", page.lower())     # no meta-refresh
        self.assertIn("<details", page)                  # legend is a native details (no JS)
        self.assertIn("how to read this page", page)     # collapsed legend is in place

    def test_every_pain_in_section_has_quote_and_link(self):
        page = w.render_html(self._issue(quote="real pain here"))
        self.assertIn("real pain here", page)
        self.assertIn("no one replies to my cold emails", page)
        self.assertIn("https://x", page)
        self.assertIn("https://y", page)

    def test_counter_is_posts_never_same_pain(self):
        page = w.render_html(self._issue(quote="real pain here"))
        self.assertIn("2 posts", page)
        self.assertIsNone(BANNED.search(page), "page must not claim same-pain counting")

    def test_single_post_section_has_no_counter(self):
        issue = self._issue(quote="real pain here")
        issue["themes"][0]["count"] = 1
        issue["themes"][0]["members"] = issue["themes"][0]["members"][:1]
        page = w.render_html(issue)
        self.assertNotIn("1 posts", page)
        self.assertNotIn("1 post", page)                 # a single post needs no counter

    def test_back_link_to_hub(self):
        page = w.render_html(self._issue(quote="real pain here"))
        self.assertIn('href="/"', page)                  # way back to the :8772 hub

    def test_source_emoji_stripped(self):
        page = w.render_html(self._issue(quote="real pain here"))
        self.assertIn("r/SaaS", page)
        self.assertNotIn("🔴", page)                      # colored dot stripped in the N2 skin


class TestSafeUrl(unittest.TestCase):
    def test_javascript_scheme_blocked(self):
        self.assertEqual(w.safe_url("javascript:alert(1)"), "#")

    def test_https_passes(self):
        u = "https://news.ycombinator.com/item?id=1"
        self.assertEqual(w.safe_url(u), u)

    def test_non_string_blocked(self):
        self.assertEqual(w.safe_url(None), "#")


class TestMissingInput(unittest.TestCase):
    def test_no_scoring_yet_says_what_to_run(self):
        with self.assertRaises(SystemExit) as e:
            w.main(["--in", "/no/such/reddit-pain-ai.json"])
        self.assertIn("reddit_ai_score.py", str(e.exception))


if __name__ == "__main__":
    unittest.main()
