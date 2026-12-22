#!/usr/bin/env python3
"""Page check: is each fact we plan to recommend already on the page, and can AI read it?

Run before writing any content action. Standard library only.

  page_check.py run SPEC.json --out RESULTS.json      # fetch every page, locate every fact
  page_check.py questions RESULTS.json                 # grounded-check questions for facts already on a page
  page_check.py report RESULTS.json [--grounded G.json] [--md OUT.md]

SPEC.json
  {
    "brand_terms": ["brand", "brand pump"],
    "pages": [
      {"url": "https://brand.com/p/pump-x", "role": "own", "topic": "Breast pumps",
       "product": "Brand Pump X",
       "facts": [
         {"id": "suction", "label": "Suction (mmHg)", "pattern": "\\\\d{2,3}\\\\s*mm\\\\s*hg",
          "question": "What is the maximum suction of the Brand Pump X in mmHg?"}
       ]}
    ]
  }
  role: own (the brand's page) | retailer (a shop page for the brand's product) | cited (a page AI cites)
  pattern: case-insensitive regex for the fact as a page would state it (number plus unit where possible).
  Every page is also checked for the brand terms, so a cited page reports whether it names the brand.

Where a fact is found (best first):
  visible       in the page text a visitor and a crawler see without running scripts
  reviews_only  visible, but only inside customer reviews (the brand does not state it)
  hidden        inside a collapsed or hidden element (hidden, aria-hidden, display:none, closed <details>,
                inactive tab or accordion panel)
  code_only     only inside <script> data; appears after JavaScript runs, invisible to most AI crawlers
  missing       not on the page at all
  unknown       the page could not be read (blocked, error, redirected elsewhere, or a script-only shell)

Scenario for the action plan:
  missing                      -> "Not on the page": say so plainly and add it.
  hidden / code_only / reviews -> "On the page, but AI can't read it": readability, format, HTML fix.
  visible + grounded not found -> "On the page, but AI doesn't find it": readability fix (spec table,
                                  units, near the top, HTML text, structured data).
  visible + grounded found     -> "AI finds it when asked directly": readability is fine. If the
                                  recommendation answers still skip it, the fix is placement (the
                                  product page, a comparison table) and the third-party pages AI cites.
  unknown                      -> never call it missing; check by hand or in a browser.

GROUNDED.json (filled from a web-search AI, e.g. OpenSEO explore_prompt, Gemini grounding, OpenAI web search)
  {"<url>#<fact id>": {"found": true, "engine": "ChatGPT web search", "date": "2026-12-15",
                       "quote": "...", "cited": ["https://..."]}}
"""
import argparse
import html
import json
import re
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urlparse

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param",
        "source", "track", "wbr"}
CODE = {"script", "template", "noscript"}
SKIP = {"style", "svg"}
HIDDEN_CLASS = re.compile(r"(^|[\s_-])(hidden|collapse|collapsed|accordion-(body|content|panel)|"
                          r"tab-pane|visually-hidden|sr-only|d-none)($|[\s_-])", re.I)
REVIEW_MARK = re.compile(r"review|testimonial|bv-|ratings?-?card|user-?comment", re.I)


class Splitter(HTMLParser):
    """Splits a page into visible, hidden, reviews and script text."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []  # (tag, hidden, code, review, skip)
        self.parts = {"visible": [], "hidden": [], "reviews": [], "code": []}
        self.title = ""
        self._in_title = False
        self.jsonld = []
        self._ld = None
        self.noindex = False

    def _state(self):
        if not self.stack:
            return False, False, False, False
        return self.stack[-1][1:]

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag == "meta" and a.get("name", "").lower() == "robots" and "noindex" in a.get("content", "").lower():
            self.noindex = True
        if tag in VOID:
            return
        hidden, code, review, skip = self._state()
        style = a.get("style", "").replace(" ", "").lower()
        cls = a.get("class", "") + " " + a.get("id", "") + " " + a.get("data-testid", "")
        if ("hidden" in a or a.get("aria-hidden") == "true" or "display:none" in style
                or "visibility:hidden" in style or (tag == "details" and "open" not in a)
                or (HIDDEN_CLASS.search(a.get("class", "")) and "show" not in a.get("class", "").split()
                    and "active" not in a.get("class", "").split())):
            hidden = True
        if tag in CODE:
            code = True
            if tag == "script" and "ld+json" in a.get("type", ""):
                self._ld = []
        if REVIEW_MARK.search(cls):
            review = True
        if tag in SKIP:
            skip = True
        if tag == "title":
            self._in_title = True
        self.stack.append((tag, hidden, code, review, skip))

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if tag == "title":
            self._in_title = False
        if tag == "script" and self._ld is not None:
            self.jsonld.append("".join(self._ld))
            self._ld = None
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        hidden, code, review, skip = self._state()
        if self._ld is not None:
            self._ld.append(data)
        if skip and not code:
            return
        if code:
            self.parts["code"].append(data)
        elif hidden:
            self.parts["hidden"].append(data)
        elif review:
            self.parts["reviews"].append(data)
        else:
            self.parts["visible"].append(data)


BLOCK_MARK = re.compile(r"captcha|robot check|are you a (human|robot)|access denied|verify you are human|"
                        r"continue shopping|enable javascript and cookies|attention required|request blocked", re.I)
JSON_STR = re.compile(r'(?:"(\w{1,40})"\s*:\s*)?"((?:[^"\\]|\\.){20,2000})"')
REVIEW_KEY = re.compile(r"review|comment|nickname|usernick|question|answer", re.I)


def code_text(raw):
    """Human-language strings inside script data, split into (brand copy, review text).
    Skips ids, URLs, file paths and CSS so a pattern can't match '54db' inside a UUID."""
    copy, reviews = [], []
    for key, val in JSON_STR.findall(raw):
        v = val.replace("\\\"", "\"")
        if v.count(" ") < 3 or re.search(r"https?:|/_next/|\.(css|js|png|jpg|svg)\b", v):
            continue
        (reviews if key and REVIEW_KEY.search(key) else copy).append(v)
    return " ".join(copy), " ".join(reviews)


def norm(s):
    s = html.unescape(s)
    s = s.replace("\\u0026", "&").replace("\\\"", "\"").replace("\\n", " ")
    return re.sub(r"\s+", " ", s)


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*",
                                               "Accept-Language": "en-IN,en;q=0.9"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")
            return r.status, r.geturl(), body, None
    except urllib.error.HTTPError as e:
        return e.code, url, "", f"HTTP {e.code}"
    except Exception as e:  # network, TLS, timeout
        return None, url, "", f"{type(e).__name__}: {e}"


def snippet(text, m, width=90):
    return text[max(0, m.start() - width): m.end() + width].strip()


def redirected_elsewhere(asked, final):
    a, f = urlparse(asked), urlparse(final)
    if a.netloc.replace("www.", "") != f.netloc.replace("www.", ""):
        return True
    ap = a.path.rstrip("/").split("/")
    fp = f.path.rstrip("/").split("/")
    # same page with a suffix such as /latest or a locale is fine; a different last segment is not
    return bool(ap and fp and ap[-1] and ap[-1] not in fp)


def product_ld(blocks):
    out = []
    for b in blocks:
        try:
            data = json.loads(b)
        except Exception:
            continue
        items = data if isinstance(data, list) else data.get("@graph", [data]) if isinstance(data, dict) else []
        for it in items:
            if isinstance(it, dict) and "Product" in str(it.get("@type")):
                offers = it.get("offers") or {}
                if isinstance(offers, list):
                    offers = offers[0] if offers else {}
                out.append({"name": it.get("name"), "price": offers.get("price"),
                            "currency": offers.get("priceCurrency"),
                            "availability": offers.get("availability"), "gtin": it.get("gtin13") or it.get("gtin")})
    return out


def check_page(page, brand_terms):
    status, final, body, err = fetch(page["url"])
    res = {k: page.get(k) for k in ("url", "role", "topic", "product")}
    res.update({"status": status, "final_url": final, "error": err, "facts": []})
    readable = bool(body) and status == 200
    if readable and redirected_elsewhere(page["url"], final):
        res["error"] = f"redirects to {final}"
        readable = False
    sp = Splitter()
    if body:
        try:
            sp.feed(body)
        except Exception as e:
            res["error"] = f"parse error {e}"
    text = {k: norm(" ".join(v)) for k, v in sp.parts.items()}
    copy, rev = code_text(" ".join(sp.parts["code"]))
    text["code"], text["code_reviews"] = norm(copy), norm(rev)
    res["title"] = norm(sp.title).strip()
    res["noindex"] = sp.noindex
    res["visible_chars"] = len(text["visible"])
    res["product_jsonld"] = product_ld(sp.jsonld)
    if readable and res["visible_chars"] < 3000 and BLOCK_MARK.search(text["visible"] + " " + res["title"]):
        res["error"] = "blocked: the site served a bot check, not the page"
        readable = False
    elif readable and res["visible_chars"] < 1500:
        res["error"] = "script-only page: content appears only after JavaScript runs"
        res["script_shell"] = True
    res["readable"] = readable
    terms = [t for t in brand_terms or []]
    if terms:
        rx = re.compile("|".join(re.escape(t) for t in terms), re.I)
        res["brand_visible_mentions"] = len(rx.findall(text["visible"])) if readable else None
    for f in page.get("facts", []):
        rx = re.compile(f["pattern"], re.I)
        where, ev = "missing", ""
        for layer, label in (("visible", "visible"), ("reviews", "reviews_only"),
                             ("hidden", "hidden"), ("code", "code_only"), ("code_reviews", "reviews_only")):
            m = rx.search(text[layer])
            if m:
                where, ev = label, snippet(text[layer], m)
                break
        if not readable:  # blocked, error or redirected: whatever matched isn't this page
            where, ev = "unknown", ""
        if res.get("script_shell") and where == "missing":
            where = "unknown"
        res["facts"].append({"id": f["id"], "label": f.get("label", f["id"]), "where": where,
                             "evidence": ev, "question": f.get("question")})
    return res


SCENARIO = {
    "missing": "Not on the page: add it",
    "reviews_only": "Only in customer reviews: the brand should state it",
    "hidden": "On the page but hidden (collapsed or tab): move it into visible text",
    "code_only": "Only in script data: render it as HTML text",
    "unknown": "Could not read the page: check by hand, don't call it missing",
}


def scenario(fact, grounded, role="own"):
    w = fact["where"]
    if role == "cited":  # a third-party page: report presence only, no fix on someone else's page
        return {"visible": "Yes, in the page text", "missing": "No", "unknown": "Could not read the page"}.get(
            w, f"Only {w.replace('_', ' ')}")
    if w != "visible":
        return SCENARIO[w]
    if grounded is None:
        return "On the page: grounded check pending"
    if grounded.get("found"):
        return ("On the page and AI finds it when asked directly: readability is fine; if recommendation "
                "answers still skip it, the fix is placement (product page, comparison table) and third-party pages")
    return "On the page but AI doesn't find it: readability fix (spec table, units, near the top, HTML text, structured data)"


def cmd_run(a):
    spec = json.load(open(a.spec))
    out = []
    for p in spec["pages"]:
        r = check_page(p, spec.get("brand_terms"))
        out.append(r)
        flag = "" if r["readable"] else f"  [{r['error']}]"
        print(f"{r['status']} {r['url'][:90]}{flag}", file=sys.stderr)
    json.dump({"brand_terms": spec.get("brand_terms"), "pages": out}, open(a.out, "w"), indent=1, ensure_ascii=False)
    print(f"wrote {a.out}", file=sys.stderr)


def cmd_questions(a):
    res = json.load(open(a.results))
    for p in res["pages"]:
        if p["role"] == "cited":
            continue
        for f in p["facts"]:
            if f["where"] == "visible":
                q = f.get("question") or f"What is the {f['label']} of the {p.get('product') or 'product'}?"
                print(f"{p['url']}#{f['id']}\t{q}")


def cmd_report(a):
    res = json.load(open(a.results))
    g = json.load(open(a.grounded)) if a.grounded else {}
    lines = []
    for p in res["pages"]:
        head = f"### {p.get('product') or p.get('title') or p['url']} ({p['role']}, {p.get('topic') or ''})"
        lines.append(head)
        lines.append(f"{p['url']}")
        if not p["readable"]:
            lines.append(f"- Page not readable: {p['error']}")
        if p.get("noindex"):
            lines.append("- Page carries robots noindex")
        if p.get("brand_visible_mentions") is not None and p["role"] == "cited":
            lines.append(f"- Brand named in visible text: {p['brand_visible_mentions']} times")
        if p["role"] in ("own", "retailer") and p["readable"]:
            ld = p.get("product_jsonld") or []
            lines.append("- Product structured data: " + (
                ", ".join(f"price {x.get('price')} {x.get('currency') or ''}, {str(x.get('availability') or '').split('/')[-1]}"
                          for x in ld) if ld else "none found"))
        for f in p["facts"]:
            key = f"{p['url']}#{f['id']}"
            lines.append(f"- **{f['label']}**: {scenario(f, g.get(key), p['role'])}"
                         + (f' ("{f["evidence"][:160]}")' if f["evidence"] else ""))
            if key in g:
                x = g[key]
                lines.append(f"  - grounded: {'found' if x.get('found') else 'not found'} by {x.get('engine')}"
                             f" on {x.get('date')}" + (f'; "{x.get("quote", "")[:140]}"' if x.get("quote") else ""))
        lines.append("")
    txt = "\n".join(lines)
    if a.md:
        open(a.md, "w").write(txt)
    print(txt)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("run"); c.add_argument("spec"); c.add_argument("--out", required=True); c.set_defaults(fn=cmd_run)
    c = sp.add_parser("questions"); c.add_argument("results"); c.set_defaults(fn=cmd_questions)
    c = sp.add_parser("report"); c.add_argument("results"); c.add_argument("--grounded"); c.add_argument("--md")
    c.set_defaults(fn=cmd_report)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
