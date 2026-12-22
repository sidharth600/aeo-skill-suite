# Page check: is the fact already there, and can AI read it?

Run this before writing any content action, for every merchant. A plan that tells a client to add
something already on their page, or to fix a page that redirects or no longer sells the product,
loses the client's trust. It came from a client review (Dec 2026).

## Order of work (per selected topic)

1. **Topic.** The user picks the topic or problem (for example "breast pumps", "thermometers").
   If they don't, pick the weakest topic the brand actually sells and say so in the plan's first
   line. Everything below is scoped to that topic.
2. **Does the brand sell it here?** Confirm a live product page *and* a shop listing in the
   market (brand shop, or a major retailer). A category URL in a sitemap is not proof: it may
   redirect (one client's baby-thermometer category redirected to baby monitors). Check the
   brand shop's catalogue (Shopify stores: `/products.json?limit=250&page=N`) and stock
   (`OutOfStock` in product structured data). No live product → no content action; the topic
   becomes "not sold / out of scope, confirm with client".
3. **Pages AI cites for the topic**, exact URLs, per prompt and engine:
   `rw.py pages answers.jsonl --match "<topic regex>" --domain brand.com --brand "Brand,Sub-brand" --spec-out spec.json`
   Splits them into the brand's own pages, shop pages for the brand's products (from product
   cards), and third-party pages, and writes a page-check spec skeleton.
4. **Facts to check.** From the answers, list the facts AI compares for the topic (suction in mmHg,
   noise in dB, read time, price, battery, who it suits). Add them to `spec.json` for:
   - the brand's product pages and listing page for the topic;
   - the brand's support or FAQ pages for those products (figures often live there, not on the
     product page: the brand's suction figure was on a support FAQ);
   - the brand's shop page and the main retailer pages for the brand's products;
   - the third-party pages AI cites (checks whether they name the brand and give the fact).
   Write each fact's `pattern` as the page would state it, number plus unit
   (`\d{2,3}\s*mm\s*hg`), never a bare word that also matches menus or reviews.
5. **Run:** `page_check.py run spec.json --out results.json`, then
   `page_check.py report results.json --md report.md`.
6. **Grounded check** for every fact found in visible text on an own page:
   `page_check.py questions results.json` prints one direct question per fact. Ask each with a
   web-search AI in the market: OpenSEO `explore_prompt` (ChatGPT web search, plus `gemini` for
   Google grounding; small credit cost, say so first), or the OpenAI web-search / Gemini grounding
   APIs if keys exist. Record each result in `grounded.json` (`found`, engine, date, quote, cited
   URLs) and rerun `report --grounded grounded.json`. Also compare with the tracked
   *recommendation* answers: AI can find a fact when asked directly and still not use it when
   recommending. That is a placement problem, not a readability problem.

## How to read the result (the scenarios the plan must use)

| Page check | Grounded check | What the plan says |
|---|---|---|
| missing | — | **Not on the page.** Say so plainly, with the page link, and give the value to add. |
| on another own page only (e.g. support FAQ) | found | **On the site but not on the product page.** Move or repeat it on the product page, linking the source page. |
| hidden (collapsed, tab), code_only (script data), reviews_only | — | **On the page, but AI can't read it.** Readability fix: plain HTML text, spec table with units, near the top, out of accordions; a fact only customers state must be stated by the brand. |
| visible | not found | **On the page, but AI doesn't find it.** Readability fix as above, plus product structured data. |
| visible | found, but recommendation answers skip it | **AI can read it; it isn't used when recommending.** Placement: comparison table against named rivals on the product page; get it onto the third-party pages AI cites. |
| visible | found and used | Working. No action; protect it. |
| unknown (blocked, error, redirect, script-only shell) | — | Never call it missing. Say the page could not be read and check it in a browser. A redirect or a script-only page is itself a finding for the brand's own pages. |

## Rules

- Every content action names the page URL and, per fact, its page-check status and evidence quote.
- Never recommend a page that redirects, 404s or sells nothing; never assume a product is sold
  from a category URL.
- For each third-party page AI cites, say whether it names the brand and whether it gives the
  fact for rivals. "Cited 3 times, lists Spectra with 270 mmHg, no Acme" is the line to write.
- Retailer pages often block bots (Amazon serves a "continue shopping" check). Those are unknown,
  not missing; check one by hand if the action depends on it.
- Keep `spec.json`, `results.json`, `grounded.json` and `report.md` in the run folder; the plan's
  data section cites them.
