"""Offline tests for rw.py: no API key, no network, no credits.

Run from the repo root:  python3 -m unittest discover -s tests
sync.sh runs them before it rebuilds the zips, so a broken report never ships.
The answers below are made up (brand "Acme", rival "Bolt"); they only copy the shape of a saved `collect` file.
"""
import importlib.util
import re
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RW = os.environ.get("RW_PY") or os.path.join(ROOT, "plugins/rankwatch/skills/rankwatch-aeo/scripts/rw.py")

_spec = importlib.util.spec_from_file_location("rw", RW)
rw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rw)


def cite(rank, url, domain, title="", owned=False, brands=()):
    return {"citation_rank": rank, "url": url, "domain": domain, "title": title, "is_owned": owned,
            "supports_you": owned, "brands_supported": list(brands)}


def brand(name, domain, target=False, rank=1, pos=None):
    return {"entity_kind": "brand", "display_name": name, "brand_name": name, "domain": domain,
            "is_target": target, "entity_role": "target" if target else "competitor", "mention_rank": rank,
            "positive_attributes": pos or {}, "negative_attributes": {}}


def answer(prompt, named, engine_id=5, day="2026-12-16", topic="Bottles", text=None, cites=()):
    ents = [brand("Bolt", "bolt.example", rank=1 if not named else 2, pos={"durable": 1})]
    if named:
        ents.insert(0, brand("Acme", "acme.example", target=True, rank=1, pos={"easy to clean": 1}))
    body = text or ("Acme is easy to clean and Bolt is durable." if named else "Bolt is durable.")
    return {"prompt": prompt, "engine_id": engine_id, "topic_name": topic, "tags": [],
            "snapshot": {"run_date": day, "brand_mentioned": named, "mention_rank": 1 if named else None},
            "run": {"run_id": prompt + day, "run_date": day, "model_name": "test", "answer_markdown": body,
                    "entities": ents, "citations": list(cites)},
            "_engine": {5: "ChatGPT · India", 12: "Gemini · India"}[engine_id], "_day": day}


def fixture():
    shared = cite(1, "https://www.semrush.com/blog/best-bottles/", "www.semrush.com", "Best bottles 2026", brands=["Bolt"])
    copy = cite(2, "https://semrush.downloader.la/blog/best-bottles/", "semrush.downloader.la", "Best bottles", brands=["Bolt"])
    own = cite(3, "https://acme.example/products/bottle-1", "acme.example", "Acme bottle", owned=True, brands=["Acme"])
    forum = cite(4, "https://www.reddit.com/r/parenting/comments/abc/bottles/", "www.reddit.com", "Which bottle?")
    return [
        answer("best anti-colic bottle in india", True, cites=[shared, own]),
        answer("best anti-colic bottle in india", True, engine_id=12, cites=[shared, own]),
        answer("bottle for a breastfed baby", False, cites=[shared, forum, copy]),
        answer("bottle for a breastfed baby", False, engine_id=12, day="2026-12-17", cites=[shared, forum]),
        answer("acme vs bolt bottle", True, topic="Brand", cites=[own]),
        answer("cheap glass bottle", False, topic="Price",
               text="Sponsored by Bolt: Bolt glass bottle, now 20% off.", cites=[forum]),
    ]


class PageType(unittest.TestCase):
    CASES = [
        ("https://acme.example/report.pdf", "", "PDF"),
        ("https://www.youtube.com/watch?v=abc", "", "video"),
        ("https://www.reddit.com/r/parenting/comments/abc/x/", "", "forum"),
        ("https://apps.apple.com/in/app/acme/id123", "", "app listing"),
        ("https://help.acme.example/articles/123", "", "help article"),
        ("https://acme.example/pricing", "", "pricing"),
        ("https://www.amazon.in/Acme-Bottle/dp/B0ABC12345", "", "product page"),
        # a shop page whose title says "Reviews" is still a product page
        ("https://www.flipkart.com/acme-bottle/p/itm0123456789", "Acme Bottle Reviews, Ratings", "product page"),
        ("https://shop.example/index.php?route=product/special", "", "category or deals"),
        ("https://acme.example/", "", "homepage"),
        ("https://acme.example/in", "", "homepage"),
        ("https://acme.example/acme-vs-bolt", "", "comparison"),
        # "best ... compared" is a list, not a head-to-head comparison
        ("https://mag.example/bottles", "Best baby bottles: 7 compared", "list or review"),
        # a year at the end is not a product number
        ("https://mag.example/blog/top-10-tools-2024.html", "", "list or review"),
        ("https://en.wikipedia.org/wiki/Baby_bottle", "", "reference"),
        ("https://www.nhs.uk/conditions/colic/", "", "reference"),
        ("https://acme.example/blog/how-to-clean-a-bottle", "", "blog post"),
        ("https://shop.example/glass-bottle-12345.html", "", "product page"),
        ("https://shop.example/collections/bottles", "", "category or deals"),
        ("https://acme.example/features/tracking", "", "feature page"),
        ("https://acme.example/about-us", "", "other"),
    ]

    def test_cases(self):
        for url, title, want in self.CASES:
            with self.subTest(url=url):
                self.assertEqual(rw.page_type(url, title), want)


class Engines(unittest.TestCase):
    def test_old_files_saved_only_the_place(self):
        r = {"_engine": "India", "engine_id": 5}
        self.assertEqual(rw.engine_label(r), "ChatGPT · India")
        self.assertEqual(rw.engine_name(r), "ChatGPT")

    def test_place_first_label(self):
        self.assertEqual(rw.engine_name({"_engine": "Brazil · Gemini"}), "Gemini")

    def test_unknown_engine_id(self):
        self.assertEqual(rw.engine_label({"engine_id": 99}), "engine 99")


class Loading(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def write(self, name, text):
        p = os.path.join(self.dir, name)
        with open(p, "w") as f:
            f.write(text)
        return p

    def test_damaged_last_line_is_skipped(self):
        good = json.dumps(fixture()[0])
        recs = rw.load(self.write("t.jsonl", good + "\n" + '{"prompt": "half a li'))
        self.assertEqual(len(recs), 1)

    def test_missing_fields_get_defaults(self):
        recs = rw.load(self.write("m.jsonl", json.dumps({"prompt": "x", "engine_id": 12}) + "\n"))
        self.assertEqual(recs[0]["_engine"], "Gemini")
        self.assertEqual(recs[0]["_day"], "unknown day")
        self.assertEqual(recs[0]["run"], {})

    def test_json_array(self):
        self.assertEqual(len(rw.load(self.write("a.json", json.dumps(fixture())))), 6)

    def test_all_damaged_exits_with_a_message(self):
        with self.assertRaises(SystemExit) as e:
            rw.load(self.write("b.jsonl", "{bad\n"))
        self.assertIn("Re-run", str(e.exception))


class Commands(unittest.TestCase):
    """Every report command runs on a saved file without a traceback."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.file = os.path.join(cls.dir, "answers.jsonl")
        with open(cls.file, "w") as f:
            f.write("\n".join(json.dumps(r) for r in fixture()) + "\n")
        cls.empty = os.path.join(cls.dir, "empty.jsonl")
        open(cls.empty, "w").close()

    def run_rw(self, *args):
        env = dict(os.environ, RANKWATCH_API_KEY="", HOME=self.dir)  # never reaches a saved key
        p = subprocess.run([sys.executable, RW, *args], capture_output=True, text=True, env=env, timeout=60)
        self.assertNotIn("Traceback", p.stderr, p.stderr)
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout

    def test_every_report(self):
        for f in (self.file, self.empty):
            for args in (["checks"], ["baseline"], ["zero"], ["gap"], ["ads"], ["sources"],
                         ["sources", "--by-page"], ["sources", "--by-page", "--without-you"],
                         ["sources", "--by-page", "--domain-match", "semrush"], ["perception"],
                         ["answers", "--limit", "1"], ["answers", "--prompt", "bottle", "--limit", "1"],
                         ["pages", "--match", "bottle", "--domain", "acme.example", "--brand", "Acme"]):
                with self.subTest(file=os.path.basename(f), args=args):
                    self.run_rw(args[0], f, *args[1:])

    def test_by_page_flags_the_copy_and_counts_lost_answers(self):
        out = self.run_rw("sources", self.file, "--by-page")
        line = next(l for l in out.splitlines() if "semrush.com/blog/best-bottles" in l)
        self.assertTrue(line.strip().startswith("4 | 2 |"), line)  # in 4 answers, 2 of them without Acme
        self.assertIn("possible copy of semrush.com", out)

    def test_without_you_keeps_only_lost_answers(self):
        out = self.run_rw("sources", self.file, "--by-page", "--without-you")
        self.assertIn("only the 3 answers that don't name you", out)
        self.assertNotIn("acme.example/products", out)

    def test_bad_regex_is_a_message_not_a_traceback(self):
        env = dict(os.environ, RANKWATCH_API_KEY="", HOME=self.dir)
        p = subprocess.run([sys.executable, RW, "sources", self.file, "--by-page", "--domain-match", "("],
                           capture_output=True, text=True, env=env, timeout=60)
        self.assertNotIn("Traceback", p.stderr)
        self.assertNotEqual(p.returncode, 0)


class Safety(unittest.TestCase):
    """The plugin reaches RankWatch only through its REST API with an API key."""

    def test_every_call_uses_the_public_rest_api(self):
        with open(RW) as f:
            src = f.read()
        self.assertIn('PREFIX = "/api/v1/public"', src)
        # Every request to the RankWatch server goes through BASE + PREFIX.
        self.assertEqual(re.findall(r"BASE \+ (?!PREFIX)", src), [])


class FirstProjectMessages(unittest.TestCase):
    """The setup messages come from rw.py, so they read the same on every run."""

    def test_domain_cleanup(self):
        for raw, want in [("someone@Acme.com", "acme.com"), ("http://acme.com/", "acme.com"),
                          ("Acme.Agency", "acme.agency"), ("https://www.acme.co.in/shop?x=1", "acme.co.in"),
                          ("acme.com:8080", "acme.com"), ("  www.acme.io. ", "acme.io")]:
            self.assertEqual(rw.normalize_domain(raw), want, raw)

    def test_credits_two_decimals(self):
        self.assertEqual(rw.fmt_credits(76.6), "76.60")
        self.assertEqual(rw.fmt_credits(76.594), "76.59")

    def test_quote_always_states_the_slot(self):
        last = rw.quote_message(10, 76.6, 1, 3)
        self.assertIn("about **5 to 7 credits**", last)
        self.assertIn("**76.60 credits**", last)
        self.assertIn("your last free project slot", last)
        self.assertIn("1 of your 2 free project slots", rw.quote_message(10, 50, 2, 3))

    def test_home_lists_newest_first_and_slots(self):
        snap = {"org": "Acme", "credits": 76.6, "slots_free": 1, "slots_limit": 3, "can_write": True,
                "projects": [{"name": "New", "domain": "acme.com", "engines": ["ChatGPT"], "ready": True, "progress": 100},
                             {"name": "Old", "domain": "acme.com", "engines": ["ChatGPT", "Gemini"], "ready": False,
                              "progress": 40}]}
        msg = rw.home_message(snap)
        self.assertLess(msg.index("**New**"), msg.index("**Old**"))
        self.assertIn("**76.60 credits**", msg)
        self.assertIn("answers coming in (40%)", msg)
        self.assertIn("this would be your last", msg)
        self.assertIn("To set up your project I need:", rw.home_message(dict(snap, projects=[])))
        self.assertIn("all 3 slots are in use", rw.home_message(dict(snap, slots_free=0)))

    def test_website_check(self):
        ok = {"someone@acme.com": "acme.com", "www.acme-events.com": "acme-events.com",
              "http://bolt.example/": "bolt.example", "brand.myshopify.com": "brand.myshopify.com",
              "münchen.de": "xn--mnchen-3ya.de"}
        for raw, want in ok.items():
            self.assertEqual(rw.check_website(raw), (want, None), raw)
        for raw, words in [("https://instagram.com/brand", "an Instagram page"), ("linktr.ee/brand", "link-in-bio"),
                           ("www.amazon.in/stores/Brand", "marketplace page"), ("sites.google.com/view/b", "a Google page"),
                           ("bit.ly/x", "short link"), ("someone@gmail.com", "email provider"),
                           ("Acme Home", "doesn't look like a website"), ("brand.com, brand.in", "one website"),
                           ("", "What's your website")]:
            dom, ask = rw.check_website(raw)
            self.assertIsNotNone(ask, raw)
            self.assertIn(words, ask, raw)
        # A bare platform domain may be the user's own company: ask once, then accept with --own-site.
        self.assertIn("Just to check", rw.check_website("flipkart.com")[1])
        self.assertEqual(rw.check_website("flipkart.com", own_site=True), ("flipkart.com", None))

    def test_quote_refuses_too_few_credits_and_too_many_questions(self):
        short = rw.quote_message(10, 2.5, 1, 3, cap=10)
        self.assertIn("Not enough credits", short)
        self.assertIn("cut it to **3 questions**", short)
        self.assertNotIn("Shall I create it", short)
        self.assertIn("even 1 question", rw.quote_message(10, 0, 1, 3, cap=10))
        many = rw.quote_message(11, 76, 1, 3, cap=10)
        self.assertIn("10 at most", many)
        self.assertNotIn("Shall I create it", many)
        self.assertIn("Shall I create it", rw.quote_message(10, 7, 1, 3, cap=10))
        one = rw.quote_message(1, 76, 2, 3, cap=10)
        self.assertIn("this 1 question runs", one)
        self.assertIn("under **1 credit**", one)
        for credits in (0.4, 1, 2.5, 6, 6.5, 50):   # the cut-down offer always fits the credits
            m = rw.affordable(credits)
            self.assertLessEqual(rw.cost_range(m)[1] if m else 0, credits)

    def test_subdomain_asks_whole_site_or_part(self):
        dom, ask = rw.check_website("League.acme-events.com")
        self.assertIn("just **league.acme-events.com**, or your whole site **acme-events.com**", ask)
        self.assertIn("whole site **brand.co.in**", rw.check_website("shop.brand.co.in")[1])
        self.assertEqual(rw.check_website("League.acme-events.com", own_site=True), ("league.acme-events.com", None))
        self.assertEqual(rw.check_website("www.brand.co.in"), ("brand.co.in", None))
        self.assertEqual(rw.check_website("brand.myshopify.com"), ("brand.myshopify.com", None))

    def test_details_ask_covers_services(self):
        self.assertIn('"wealth management"', rw.DETAILS_ASK)
        self.assertIn("One product or service", rw.DETAILS_ASK)

    def test_rate_limit_allows_a_short_burst(self):
        import time
        rw._bucket[0], rw._bucket[1] = float(rw.BURST), time.monotonic()
        t = time.monotonic()
        for _ in range(rw.BURST):
            rw._wait_turn()
        self.assertLess(time.monotonic() - t, 0.5)
        t = time.monotonic()
        rw._wait_turn()   # the next one waits for a refill
        self.assertGreater(time.monotonic() - t, 60.0 / rw.RPM * 0.8)


class BrandMatch(unittest.TestCase):
    def test_whole_name_not_first_word(self):
        for name, mine, want in [("Boltwatch", ["bolt home"], False), ("Home Digital", ["bolt home"], False),
                                 ("BoltHome", ["bolt home"], True), ("Bolt Home Store", ["bolt home"], True),
                                 ("Leading Edge Academy", ["lead global academy"], False),
                                 ("The Book Shop", ["the sunny store"], False), ("Acme Labs Inc", ["acme labs"], True),
                                 ("Bolt", ["acme bolt"], True), ("Volt Company", ["acme"], False)]:
            self.assertEqual(rw.is_you(name, mine), want, name)


class CatalogCheck(unittest.TestCase):
    """The page check must never report 'no page found' when it could not read the sitemap."""

    def run_check(self, body, terms):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "sitemap.xml")
            with open(path, "w") as f:
                f.write(body)
            return subprocess.run([sys.executable, RW, "catalog-check", "file://" + path, "--terms", terms],
                                  capture_output=True, text=True)

    def test_web_page_instead_of_sitemap(self):
        r = self.run_check("<!doctype html><html><body>Welcome</body></html>", "internships")
        self.assertEqual(r.returncode, 2)
        self.assertIn("COULD NOT READ THE SITEMAP", r.stdout)
        self.assertNotIn("no page found", r.stdout)

    def test_cdata_links_and_related_pages(self):
        xml = ("<?xml version='1.0'?><urlset>"
               "<url><loc><![CDATA[https://acme.example/house-cleaning]]></loc></url>"
               "<url><loc>https://acme.example/kitchen-cleaning</loc></url>"
               "<url><loc>https://acme.example/feature/rank-tracking</loc></url></urlset>")
        r = self.run_check(xml, "home cleaning,rank tracker,pest control")
        self.assertIn("3 URLs in sitemap", r.stdout)
        self.assertIn("home cleaning: no exact page; 2 related pages", r.stdout)
        self.assertIn("rank tracker: no exact page; 1 related pages", r.stdout)
        self.assertIn("pest control: no page found", r.stdout)


if __name__ == "__main__":
    unittest.main()
