# Action items

An action is ready only when someone could start it tomorrow without asking a question, and when
we will know in two to four weeks whether it worked.

## The action card

```
### A1. <verb> <object> — <the gap it closes>
Targets:   <n> prompts × <engines>  (list prompt texts or tracking_ids)
Evidence:  <answer quote, ≤25 words, engine, date>
           <cited URL(s) next to the rival's name, category, supports_competitor=true>
           <attribute score: you 0 / rival 77 on "long battery life", n answers>
           label: Measured (n = …, window) | Estimated (why)
Change:    <exact page URL or domain> → <exactly what changes: section, fact, table, claim, contact>
Owner:     <content | PR | e-commerce | SEO | dev>     Effort: <S ≤1 day | M ≤1 week | L >1 week>
Metric:    <mention rate | citation rate | attribute score | retailer presence> on the target prompts
Baseline:  <rate with n, window>
Success:   <threshold that beats noise, e.g. 3/14 → ≥8/14 per engine over 14 daily checks>
Re-measure:<date> on the same prompts and engines; confounders to check: a same-date break across all brands, Google update
Credits:   <0 if it uses existing tracking; else the cost of extra checks>
```

Rules:

- One change per card. "Improve content" is not a change; "add a battery-life comparison table
  (minutes per charge, charge time) to /shaver-3000 above the fold" is.
- Quote evidence from `prompts/detail`; never paraphrase an answer into a claim it didn't make.
- Name the page. If no owned page answers the prompt, the change is "create <URL> answering <prompt>".
- Each card says which bucket it serves: you_lag, contested, sentiment_behind, accuracy, access,
  shopping, moat.

## Action plan document (the client one-pager)

When the deliverable is an action plan (doc or page), use this structure. It came from manager
review of a client plan; every point below was a review comment.

0. **Topic.** The topic or problem the user selected, in the first line. Everything in the plan
   relates to it; several topics get one self-contained block each, in this same format.
1. **Problem statement.** What's working (questions/topics won, per engine) and what isn't (lost
   topics, shopping gaps), each with its denominator. Includes whether the brand sells each
   product in the market (live product page and in-stock listing, not a category URL).
2. **Page check.** Per product page, support page and shop page: each fact AI compares, with its
   status (not on the page / on the page but hidden or unreadable / on the page and AI finds it /
   could not read) and the quote, plus each cited third-party page: names us or not, gives the
   fact for rivals or not. Built with `references/page-check.md`.
3. **Actions: common to all platforms.** Owned-page facts, listings, PR that help every engine.
4. **Actions: per platform.** ChatGPT (ads, product cards, its cited sites), Gemini, others.
5. **Data.** Evidence items E1…En; every action links to its evidence and every evidence item says
   which actions it supports. Evidence lists the **exact pages** AI cited (URLs, not just
   domains), and for each whether the fact is there.

Rules for the plan:

- **Aggregate by topic, never one prompt.** Evidence for a topic covers all its prompts and all
  days in the window (unique answers), then quotes one or two answers as examples. One answer on
  one day is an example, not the evidence.
- **Content actions are written as page instructions with the URL**: "Clearly mention the following
  details on the <product> page (<URL>): …", listing each fact and the value to state.
- **Never recommend what is already there.** Each fact in a content action carries its page-check
  status, and the wording follows it:
  - *Not on the page:* "The page does not state X. Add: …" (confident; the check read the page).
  - *On the site, not on this page* (e.g. a support FAQ): "X is on <FAQ URL> but not on the
    product page. Repeat it in the product page's spec table."
  - *On the page but AI can't read it* (collapsed, tab, script-only, reviews only): readability,
    format and HTML changes: plain text, spec table with units, near the top.
  - *AI finds it when asked directly but doesn't use it when recommending:* placement: a
    comparison table against the rivals AI names, and the third-party pages AI cites.
  - *Could not read the page:* say so; never call it missing.
- **No action on a page that redirects, 404s or sells nothing**, and no "we sell this" claim from
  a category URL alone.
- **Spec gap analysis per product spec AI compares** (e.g. noise in dB, suction, read time):
  is the spec on our page, and what value; per SKU, are we better or worse than the rival AI names;
  does the engine find our figure (is our page cited); which rivals get credited for it.
  **Price vs spec:** if we cost more at a similar spec, say so; action = reduce price, or justify
  it on the page with features the rival lacks.
- **Every data row needs an action.** If a figure (e.g. "13 retailers list only rivals") has no
  action, add one naming the retailers, or drop the row.
- **Product-card gap analysis.** Of the answers with product cards, list the ones without us:
  question, whose cards showed instead, the retailer and linked site, the likely reason (not in
  feed, not stocked, no reviews, wrong title), and the action for each.
- **Show both sides of a count.** Cards linking to our site *and* cards linking to rivals' own
  sites (by brand); our cards *and* rivals' cards.
- **Unambiguous labels.** Say what is counted: "Answers with an Acme card: 6 of 12", not
  "Cards showing an Acme product: 6".

## Finding → action playbook

| Finding (where it comes from) | Action type | The precise change |
|---|---|---|
| AI crawler blocked or content not in raw HTML (`check_ai_access.py`) | Access | The exact robots.txt line or CDN rule to change; server-render the named template |
| you_lag + rival-only review/list domain cited on ≥2 prompts (`gap`, `sources`) | Off-site: get listed | Domain, article URL, author or update date, what to offer (sample, data, spec sheet) |
| you_lag + no owned page for the prompt's intent | Owned: create | New URL, H1 = the buyer question, the 3–5 facts the cited rival pages state |
| you_lag + owned page exists but not in Google top 20 for the search behind it (`keywords/detail`, SERP fetch) | SEO first | The query, current rank, the ranking pages' common features; fix ranking before rewriting |
| contested (both named, rival first) | Differentiate | The attribute where the rival scores higher; add a specific, provable claim for it on the cited page |
| sentiment_behind | Perception | The negative attribute and its source citation; correct the source or add the counter-fact on the page AI cites |
| Rival wins a quality you can truthfully claim (`perception`) | Owned: state the fact | Page, quality, the number or spec to publish, where on the page |
| Negative attribute that is false | Accuracy | Source URL saying it; ask that publisher for a correction; update your own page and profiles |
| Wrong fact in a branded answer (`answers --branded`) | Accuracy | Excerpt, engine, the cited page; the correction and who owns that page |
| Rival-only community thread cited (`communities`) | Community | Thread URL; a genuine, disclosed answer from a named employee or expert, no seeding |
| Moat domain (supports only you) | Protect | Domain; check it is current; add to a quarterly review list |
| Owned page cited (often PDFs/manuals) | Protect + improve | Make an HTML version; keep specs current |
| Retailer lists rivals, not you (`shopping`) | Shopping | Retailer, the product, listing to create or fix (title, specs, price, availability, reviews) |
| AI shows a wrong or higher price (`prompts/detail` retailers) | Shopping | Retailer, SKU, shown vs actual price; fix the feed or listing |
| Lost prompt for a product the brand does not sell (`gap --catalog` = no) | Scope | Drop the prompt or keep it as a market watch; never build content for a product you don't sell |
| Lost prompt for a product the brand sells, whole topic weak (`baseline` by topic) | Topic plan | Category page + retailer listings + the sources that topic cites; topic first, prompts second |
| Your ad on an organic loss, ad off-topic (`ads`) | Paid | Prompt, current ad, the product ad that matches the question; owner: paid team |
| Rival or retailer ads where you're absent (`ads`) | Paid + Shopping | Sponsor, prompt; match with your ad or get your product into that retailer's ad |
| Retailer ad features your product (`ads`) | Co-op | Retailer, product; co-funded placement on the prompts you lose |
| Unlocked brand appears in many answers | Scope | Add it to the competitor set before the next baseline |
| Prompts never naming you, one persona (`zero`) | Persona plan | One card per persona: the need in the buyer's words, the page that answers it, the sources to reach, the ad to align |
| Persona named for one need, never for a sibling need (`zero` WON + ZERO) | Feature claim | Confirm the product has the feature; if yes, state it on the product page and in the cited comparisons; if no, hand to product |
| Persona's zero prompts are all products you don't sell (`zero` excluded) | Scope | Product-team question; no marketing action |
| Persona has < 3 prompts | Measurement | Add 3–5 tagged prompts for it (credits) before committing budget |
| Context answers for the wrong country or repeats daily (`checks`) | Data quality | Leave it out of rates; raise with RankWatch with the context id and examples |
| Brand can't sell in a tracked market (`checks --domain`, bans) | Scope | Drop the market or keep it as a labelled control |

## Persona strategy (before the cards)

When the audit finds prompts that never name the brand, lead the plan with personas, not prompts:

```
### P1 <persona> — <the need in their words>
Zero prompts: <n> (texts) · won sibling prompts: <n> · sells: yes/partial/no · persona value
Named instead: <brands> · Sources to reach: <reachable cited domains> · Ads on these answers
Why this rank: <the score parts and any judgment adjustment, said plainly>
Cards: A1, A2 … (each card below names its persona)
Next measurement: 3–5 tagged prompts for this persona, credits, re-measure date
```

Rank with `rw.py zero`, then adjust with judgment and say why (for example: one prompt but your
own ad already runs off-topic there, so the fix is cheap). Exclude personas whose prompts are all
products the brand doesn't sell.

## Prioritize

Score each candidate, then keep the top three to five:

```
priority = lost_prompts_touched × engines_affected × evidence_strength × (1 / effort)
evidence_strength: 3 = same source/attribute on many answers, 2 = a few, 1 = one answer
effort: S = 1, M = 2, L = 4
```

Access blocks and false negative claims jump the queue regardless of score.

## The precision loop

Precision comes from narrowing, not from more dashboards:

1. **Baseline wide, act narrow.** Baseline all prompts weekly; move only the 5–10 prompts the top
   cards target to DAILY checks for the measurement window (cost: those prompts × engines × rate ×
   days; state it and get approval).
2. **Evidence per card, not per report.** Pull `prompts/detail` for every target prompt on every
   engine and attach the quote and citation to the card.
3. **Ship and log.** Record the date each card shipped and its tracking_ids.
4. **Re-measure equal windows** (14 days before vs 14 days after) on the target prompts, with
   untargeted prompts as a rough control.
5. **Decide per card:** worked (beat the threshold), no effect (stop, try the next card), or
   confounded (engine or Google change in the window; extend).
6. **Recycle:** a card that worked becomes a pattern for similar prompts; re-run the gap and take
   the next cards.
