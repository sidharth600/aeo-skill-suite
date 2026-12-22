<p align="center">
  <img src="docs/images/banner.svg" alt="RankWatch AEO Skill Suite: get your brand named in ChatGPT, Gemini, Claude, Perplexity and Google AI Mode answers" width="100%"/>
</p>

<h1 align="center">RankWatch AEO Skill Suite: AEO / GEO for Claude Code, Codex and Cursor</h1>

<p align="center">
  <b>See how ChatGPT, Gemini, Claude, Perplexity and Google AI Mode talk about your brand,<br/>
  which exact pages they cite instead of you, and what to change so they recommend you.</b>
</p>

<p align="center">
  <a href="https://go.rankwatch.com/signup?utm_source=github&utm_medium=readme&utm_campaign=aeo-skill-suite"><img src="https://img.shields.io/badge/Free%20trial-Sign%20up-d97757?style=for-the-badge" alt="Free trial: sign up"/></a>
  <a href="#start-here-about-3-minutes"><img src="https://img.shields.io/badge/Setup-3%20minutes-2ea44f?style=for-the-badge" alt="Setup in 3 minutes"/></a>
  <a href="#claude-code"><img src="https://img.shields.io/badge/Claude%20Code-plugin-cc785c?style=for-the-badge" alt="Claude Code plugin"/></a>
  <a href="#codex"><img src="https://img.shields.io/badge/Codex-plugin-111111?style=for-the-badge" alt="Codex plugin"/></a>
  <a href="#cursor-and-other-assistants"><img src="https://img.shields.io/badge/Cursor-supported-3b82f6?style=for-the-badge" alt="Cursor supported"/></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue?style=for-the-badge" alt="MIT license"/></a>
</p>

<p align="center">
  <a href="#see-it-in-action">See it in action</a> ·
  <a href="#what-you-get">What you get</a> ·
  <a href="#how-it-compares">How it compares</a> ·
  <a href="#start-here-about-3-minutes">Start here</a> ·
  <a href="https://www.rankwatch.com/?utm_source=github&utm_medium=readme&utm_campaign=aeo-skill-suite">RankWatch</a>
</p>

> [!TIP]
> **New to RankWatch?** New accounts start on a free trial with credits, enough for a first project.
> [Create your free account →](https://go.rankwatch.com/signup?utm_source=github&utm_medium=readme&utm_campaign=aeo-skill-suite) then come back and say **"Set up RankWatch"**
> to your assistant. It opens the right page and picks up your API key for you.

## Why

When someone asks an AI assistant *"what's the best breast pump for working moms?"*, the answer names a
few brands, links a few pages and shows a few shops. That answer is the new first page of search.
Most brands have no idea whether they're in it, who is named instead, or which pages the AI trusts.

RankWatch AEO Skill Suite measures it with your own buyer questions on [RankWatch](https://www.rankwatch.com/?utm_source=github&utm_medium=readme&utm_campaign=aeo-skill-suite), then
drills down the way an SEO expert would: **which questions you lose → who is named instead → which
sites → the exact pages → what those pages say → your best and next-best action, with exact steps.**

## See it in action

**Every answer drills down to the exact pages, then the best and next-best action:**

![A drill-down answer listing the pages AI cites when the brand is missing, with a best action, next best action and three next questions](docs/images/03-drill-down.png)

| Sign in once, with nothing pasted into the chat | Positive progress while answers come in |
|---|---|
| ![Claude Code opens RankWatch, the user creates an API key and clicks Copy, and the assistant signs in from the clipboard](docs/images/01-sign-in.png) | ![Progress bars for ChatGPT and Gemini filling to 100 percent, then a summary of how often the brand is named](docs/images/02-progress.png) |
| **Page-level citation report: every cited page, its type and engines** | **A P1–P5 wrap-up when the chat winds down** |
| ![rw.py sources --by-page --without-you output: each cited page with answers, engines and page type, plus a summary by page type](docs/images/04-pages.png) | ![The assistant ends an exploring chat with P1 and P2 action items, next steps and an offer to build a client action plan](docs/images/05-wrap-up.png) |

<sub>Screenshots use a real test project (14 baby-care and grooming questions in India, checked on ChatGPT
and Gemini on 15 Dec 2026), with the brand's own name replaced by "Acme". Long page addresses are shortened.</sub>

## What you get

- **AI visibility rate** per engine and per question: how often you're named, out of how many answers.
- **Who AI names instead**, by buyer persona and question.
- **Cited sources and exact pages** (`--by-page`): every page the answers rely on, its type (list or
  review, product page, PDF, reference, forum, help article, pricing, comparison…), which engines cite
  it, and copies of a page on other sites.
- **What the page says**: the passage the answer repeats, and the qualities it credits your rival with.
- **AI shopping gaps**: which shops show your rivals and not you.
- **Wrong facts and access problems**: pages AI can't read, AI crawlers your site blocks.
- **Exact next steps**: best and next-best action with the page, the sections to add, the owner and a
  date to measure again. A P1–P5 summary at the end of a chat, or a client-ready action plan.
- **Credits under control**: anything that spends credits states the cost and waits for your yes.

## How it compares

| | Dashboard-only AI visibility tools | **RankWatch AEO Skill Suite** |
|---|---|---|
| Where you work | A separate web app | Inside Claude Code, Codex or Cursor, in plain words |
| What you get | Charts and scores | Exact pages, what they say, and step-by-step actions |
| Depth | Stops at the domain | Drills down to the page and the passage the AI repeats |
| Setup | Accounts, connectors, configuration | Three clicks in your browser; no MCP server, no pasted keys |
| Data | Varies | RankWatch REST API, with counts you can check |

## Who it's for

- **SEO and content teams** who need to know which pages to write or fix for AI answers.
- **Agencies** running AEO / GEO audits and client action plans.
- **Brand and e-commerce teams** checking AI shopping answers and retailer gaps.
- **Founders** who want to know, in five minutes, whether ChatGPT recommends them.

---

## About this plugin

RankWatch AEO Skill Suite shows you how AI assistants talk about your brand, and tells you exactly what to change so
they recommend you more often.

When people ask ChatGPT, Gemini, Claude, Perplexity or Google AI Mode "what's the best breast pump for
working moms?", the answer names a few brands, links a few pages and shows a few shops. RankWatch AEO Skill Suite
measures how often your brand is in those answers, who is named instead, which pages and shops the
answers rely on, and what your own pages are missing. Then it writes an action plan your team can
follow, with a date to measure again.

It runs inside an AI assistant that can run commands: Claude Code (including the Code tab in the
Claude desktop app), Codex or Cursor. The first time, it opens RankWatch in your browser: you sign up
or log in (new accounts start on a free trial with credits), create an API key and click **Copy**. The
assistant picks the key up from your clipboard and saves it on your computer. From then on, it talks to
the RankWatch REST API directly with that key. Nothing to connect, and nothing to paste into the chat.

---

## Contents

- [About this plugin](#about-this-plugin)
- [Start here (about 3 minutes)](#start-here-about-3-minutes)
- [What each step looks like](#what-each-step-looks-like)
- [What it does](#what-it-does)
- [Set up step by step](#set-up-step-by-step)
- [Signing in and your free credits](#signing-in-and-your-free-credits)
- [Check that it works](#check-that-it-works)
- [Your first project](#your-first-project)
- [Everyday use](#everyday-use)
- [Update or remove](#update-or-remove)
- [Troubleshooting](#troubleshooting)
- [Privacy and safety](#privacy-and-safety)
- [For the RankWatch team](#for-the-rankwatch-team)
- [For maintainers](#for-maintainers)

---

## Start here (about 3 minutes)

Open this folder (or the unzipped `rankwatch-aeo` folder) in Claude Code (or the Code tab of the
Claude desktop app), Codex or Cursor and say:

```text
Run it.
```

(or "Set me up with RankWatch"). The folder's `CLAUDE.md` / `AGENTS.md` tell the assistant to start the
setup straight away.

The assistant installs the skills and opens RankWatch in your browser. You do three things there:

1. New to RankWatch? **Create your account** (**Sign up with Google** is quickest). Already have one?
   Click **Log in** at the bottom. Already logged in? You go straight to step 2.
2. On the API keys page, click **Create API key**, name it "RankWatch AEO", choose **Read & write all**
   and click **Create key**.
3. Click **Copy**. The assistant picks the key up from your clipboard. Don't paste it into the chat.

The assistant then asks for your website, brand, country, competitors and one product category, builds
up to 10 questions with you, tells you the cost, and after your yes creates the project and shows a
progress bar until the answers are in.

Then ask: **"Check that RankWatch is working."** It shows your account, your credits and your
projects. This is free.

> **Note for AI assistants reading this file to set someone up:** follow
> [docs/setup-prompt.md](docs/setup-prompt.md) step by step. RankWatch is used only through its REST
> API, via `plugins/rankwatch/skills/rankwatch-aeo/scripts/rw.py`. Never add
> or suggest a RankWatch MCP server or connector. Install the skills yourself where you can (in Claude
> Code, `claude plugin marketplace add <this folder or sidharth600/rankwatch-aeo>` then
> `claude plugin install rankwatch@rankwatch`), run `python3 <skill>/scripts/rw.py login` in the
> background, and tell the person the three browser steps above. Never ask them to paste a key or
> password into the chat. End with the setup prompt's short handoff (80 words or fewer): what to do
> next, nothing about installs, file paths, the GitHub repository or RankWatch server-side work.

### Or install it yourself

| You use | Do this |
|---|---|
| **Claude Code** | `/plugin marketplace add sidharth600/rankwatch-aeo`, then `/plugin install rankwatch@rankwatch`, then say "Set up RankWatch". [Details](#claude-code) |
| **Codex** | `codex plugin marketplace add sidharth600/rankwatch-aeo`, then `codex plugin add rankwatch@rankwatch`, restart, then say "Set up RankWatch". [Details](#codex) |
| **Cursor** | Open this folder and paste the [setup prompt](docs/setup-prompt.md). [Details](#cursor-and-other-assistants) |
| **Claude desktop chat, claude.ai or ChatGPT chat** | Not supported: these can't run the script. Use the Code tab in the Claude desktop app instead. |

Before the GitHub repository is public, unzip `rankwatch-aeo.zip` and use the folder's path instead
of `sidharth600/rankwatch-aeo`, for example `/plugin marketplace add ~/Downloads/rankwatch-aeo`.

---

## What each step looks like

| Step | What you do | What you see | Keys or passwords |
|---|---|---|---|
| **1. Install** (1 min) | Ask your assistant to do it, or one line from the table above | The `rankwatch-setup` and `rankwatch-aeo` skills are available | None |
| **2. Sign in** (1 min) | Your browser opens RankWatch. Create your account (or **Log in**), then **Create API key** → **Read & write all** → **Create key** → **Copy** | First "Create account" with "Sign up with Google", name, email, password and an optional referral code, plus "Already have an account? Log in" (skipped if you're logged in). Then the API keys page. Your assistant says "Signed in to RankWatch … Write access: yes" with your credits, and clears your clipboard | You copy one RankWatch API key; the assistant saves it for you. Never paste it into the chat |
| **3. Check** (free) | Ask "Check that RankWatch is working." | Your account name, credits (a new account: 200) and projects (none yet is fine) | None |
| **4. First project** | Give your website, brand, country, 3 to 5 competitors and one product category; pick 2 or 3 buyer personas; approve up to 10 questions | The cost before anything is created, for example "about 6 credits of your 200. Shall I create it?" Then a progress bar, in the chat and on a page that refreshes every 10 seconds, until the answers are in (usually under 15 minutes for 10 questions) | None |
| **5. Everyday use** | Ask in plain words | Results, cited pages, shops, action plans. Anything that spends credits asks first | None |

### Keys and accounts

| What | Who needs it |
|---|---|
| A RankWatch account | Everyone. Created in step 2 if you don't have one |
| A RankWatch API key (`rw_live_…`, step 2) | Everyone. Saved privately on your computer (`~/.rankwatch/credentials.json`). On a server or in CI, set `RANKWATCH_API_KEY` instead |
| OpenAI, Gemini or other AI keys | Nobody. RankWatch asks the AI engines on its own servers |

---

## What it does

### The questions it answers

- **How visible are we?** How often each AI engine names your brand across the buyer questions you
  track, shown as "named in 9 of 14 answers", never a single screenshot. The rate is split by topic,
  engine and product, and it leaves out questions that already mention your brand.
- **Who wins instead?** The brands named when you aren't, and which one is named first when you both
  appear.
- **What do the answers rely on?** The exact pages AI cites: your own pages, shop pages for your
  products, and third-party reviews, lists and forums. For each one it shows whether the page mentions
  you.
- **Where do buyers get sent?** For AI shopping answers: which products are shown, at what price, from
  which shops, and which shops list only your rivals.
- **What does AI believe about you?** The qualities it credits you or a rival with, such as quiet,
  durable or good value, and any wrong facts, with the answer text as proof.
- **What exactly should we do?** An action plan for the topic you choose, with:
  1. a problem statement with the numbers;
  2. a **page check**: for each fact AI compares (price, specs, battery, who it suits), whether your
     page already states it, hides it in a tab or script, or doesn't have it at all, and whether AI can
     find it;
  3. actions common to all engines, then actions per engine, each with an owner and a success
     measure;
  4. the evidence, with links to every page.

### What makes it different

- **It never asks you to add something that's already there.** Every content action comes from the
  page check, and plans follow two cases:
  - *Not on the page:* add it.
  - *On the page, but AI doesn't use it:* make it readable, with a spec table, units, plain text near
    the top and structured data.
- **It checks you actually sell the product** before recommending anything, using a live product
  page and an in-stock listing, not just a category link.
- **It labels every number** with its source and sample size, and calls a small sample small.
- **It asks before spending.** Reading your data is free. Anything that uses credits is priced first
  and needs your yes.

### How it works

| Piece | What it is |
|---|---|
| **RankWatch API** (`https://backapi.rankwatch.com/api/v1/public`) | RankWatch's live data and actions: projects, tracked questions, AI answers, citations, shopping, competitors, credits. Reached with your RankWatch API key. |
| **`rankwatch-setup` skill** | Installs, sends you to RankWatch to sign up or log in and create an API key, checks your credits, creates your first project after you approve the cost, and shows the progress. |
| **`rankwatch-aeo` skill** | The method: data checks, baseline, gaps, cited sources, perception, AI shopping, page check, action plan, re-measure. Adapted from Elmo's open AEO skill (MIT) with RankWatch's extra data. |
| **Scripts** (`rw.py`, `page_check.py`, `check_ai_access.py`) | `rw.py` signs in, does every RankWatch call and watches checks (progress bar, quietly re-asks slow questions), lists the exact pages AI cites (`sources --by-page`): reading answers in bulk and counting them exactly, creating projects, setting competitors. The other two check pages and AI crawler access. |

There is no MCP server. A **plugin** installs the two skills and their scripts together.

---

## Set up step by step

You only need one of these sections. In each case the assistant then runs the sign-in for you.

### Claude Code

Works in the terminal, in an IDE, and in the **Code** tab of the Claude desktop app. Type these inside
Claude Code:

```text
/plugin marketplace add sidharth600/rankwatch-aeo
/plugin install rankwatch@rankwatch
```

If it says `Run /reload-plugins to activate`, run `/reload-plugins`. Then say **"Set up RankWatch"**.
The skills are `/rankwatch:rankwatch-setup` and `/rankwatch:rankwatch-aeo`.

### Codex

Run these in your terminal (or ask Codex to):

```bash
codex plugin marketplace add sidharth600/rankwatch-aeo
codex plugin add rankwatch@rankwatch
```

Restart Codex and say **"Set up RankWatch"**. Type `$` in Codex to see the skills. If a command is
rejected, run `codex plugin --help`; the subcommands have changed between versions.

### Cursor and other assistants

Open this folder and paste the [setup prompt](docs/setup-prompt.md). The skills are in
`plugins/rankwatch/skills/`; any assistant that can run Python 3 with network access can use them.

### Claude desktop chat, claude.ai and ChatGPT

Not supported. The plugin uses the RankWatch API through a script, and these chat apps can't run it.
Use the **Code** tab in the Claude desktop app, Claude Code, Codex or Cursor.

---

## Signing in and your free credits

The setup runs `python3 rw.py login`. It opens RankWatch in your browser on the sign-up page, which
leads to the **API keys** page. If you're already logged in, it goes straight there.

1. **New to RankWatch?** Choose **Sign up with Google**, or fill in your email and a password and click
   **Create account**. The referral / partner code is optional.
2. **Already have an account?** Click **Log in** at the bottom (or **Continue with Google** there).
3. Click **Create API key** and name it "RankWatch AEO".
4. Under *What this key can do*, choose **Read & write all** (so your assistant can create your first
   project), then click **Create key**.
5. Click **Copy**. RankWatch shows the key only once.

Your assistant picks the key up from your clipboard, checks it, saves it in
`~/.rankwatch/credentials.json` (only your user can read it) and clears your clipboard. Then it shows
your account, write access and credits.

**Created a read-only key by mistake?** The script says so and keeps waiting: create another key with
**Read & write all** and copy it. (Delete the read-only one.)

**Ended up on your projects page instead?** Open Settings → Integrations & API → **API keys**, or ask the
assistant to sign in again; you're logged in now, so it goes straight there.

**No clipboard (a remote server)?** Save the key in a file and run `python3 rw.py login --from-file PATH`,
or set `RANKWATCH_API_KEY`.

**Your free credits.** A new account starts on the free trial: on 16 Dec 2026 a fresh sign-up got
**200 credits for 14 days**. Ask your assistant "How many RankWatch credits do I have?" for your own
number. Reading your data is always free. Credits are used only when RankWatch asks AI engines new
questions:

| What you do | Credits |
|---|---|
| Look at results, citations, shopping, competitors, your credits | Free |
| Ask 1 question on 1 AI engine, once | 0.5 |
| Your first project: up to 10 questions on ChatGPT, once | about 5 to 7 |
| 10 questions on ChatGPT, daily for a week | about 35 to 45 |

Your assistant always tells you the cost and waits for your yes before using credits.

**Never paste a password, sign-in code or API key into a chat.** The plugin never needs one there.

---

## Check that it works

Ask:

```text
Check that RankWatch is working. Show my account, credits and projects. Don't create anything.
```

You should see your account name, your credits and a list of projects (an empty list is fine for a new
account). This uses no credits.

If the assistant says it isn't signed in, ask it to run the RankWatch sign-in again. See
[Troubleshooting](#troubleshooting).

---

## Your first project

Your first project is deliberately small: **up to 10 questions, on ChatGPT only, checked once**. That
keeps the test to about 5 to 7 credits. More questions and other engines (Gemini, Claude, Perplexity,
Google AI Mode) can be added later.

Ask "Set up my first RankWatch project." (or it starts by itself after sign-in). Four short steps:

1. **Your details.** Your website, brand name (and other spellings), the country you sell in, 3 to 5
   competitors, and **one product category** to start with, for example "breast pumps".
2. **Pick your buyers.** The assistant suggests 4 to 6 buyer personas for that category, such as
   "Working mom returning to office: pumps at work, needs portable and quiet". Pick 2 or 3, edit them,
   or add your own.
3. **Check the questions.** It writes up to 10 questions across those personas, the way each buyer
   would ask an AI assistant, for example "Which breast pump is best for a working mom who pumps at the
   office in India?". They never name your brand or rivals. Edit, remove or add, then see the cost.
4. **Say yes.** It creates the project, adds your competitors, and shows the progress:

   ```
   ChatGPT    ████████████░░░░░░░░  60%  6/10
   ```

   The bar updates in the chat whenever more answers arrive, and a page in your browser shows the same
   bar and refreshes every 10 seconds. In a test on 16 Dec, 10 questions took about 8 minutes.

**If a question takes too long.** When nothing comes back for 5 minutes, the assistant quietly asks that
question again, up to 5 tries in total, then leaves it out so the rest can finish. The chat and the
progress page only show progress ("Going well", "Finishing up"); retries are written to
`~/rankwatch-aeo-runs/watch-<id>.log`. Results are counted on the answers that came back. (RankWatch
won't take back the exact wording of a question it just removed, so a retry may end with "." instead
of "?", same question.)

**Every answer drills down.** Ask "who does AI cite instead?" and you get the exact pages (help article,
pricing, homepage…), how many answers cite each, what the top page says, your matching page, then the
best and next best action with exact steps, and 2 or 3 specific follow-up questions to go deeper.
When the chat winds down ("thanks", "so what now?", or a new topic), the plugin sums up on its own:
P1 to P5 action items from what you found together, one line each with the page and the count behind it,
then next steps, and asks whether you want it as a client action plan or added to the report.

Then ask "How often does ChatGPT mention my brand, and who does it name instead?".

## Everyday use

You don't need special commands; ask in plain words. Some examples:

- "How often do ChatGPT and Gemini mention my brand, and who do they recommend instead?"
- "Which pages do AI answers cite for breast pumps, and do they mention us?"
- "Which shops do AI shopping answers send buyers to, and which ones list only our rivals?"
- "What does AI say we're good and bad at, compared with Braun?"
- "Write an action plan for my weakest topic, checking my own pages first."
- "Compare this week's answers with last week's. Is it the same?"

To call a skill directly:

| Assistant | Setup | Analysis and action plans |
|---|---|---|
| Claude Code | `/rankwatch:rankwatch-setup` | `/rankwatch:rankwatch-aeo` |
| Codex | `$rankwatch-setup` | `$rankwatch-aeo` |
| Cursor, others | "Use the RankWatch setup skill" | "Use the RankWatch AEO skill" |

**Which topic?** Action plans are built around one topic you choose, for example "breast pumps" or
"why we lose thermometer questions". If you don't choose, the assistant picks your weakest topic for a
product you actually sell, and says so.

The script commands, if you want them (the assistant runs them for you):

```bash
python3 rw.py login        # sign in (opens RankWatch: sign up or log in, create an API key, copy it)
python3 rw.py home         # signed in? credits, free project slots, projects newest first
python3 rw.py website "brand.com"   # clean the website, or the exact question to ask (offline)
python3 rw.py whoami       # account, permissions, credits
python3 rw.py projects     # your projects and AI engines
python3 rw.py watch --ws … --project … --open   # progress bar until the answers are in
python3 rw.py logout       # revoke and delete the saved sign-in
```

---

## Update or remove

| Assistant | Update | Remove |
|---|---|---|
| Claude Code | `/plugin marketplace update rankwatch`, `/plugin update rankwatch@rankwatch`, `/reload-plugins` | `/plugin uninstall rankwatch@rankwatch` |
| Codex | `codex plugin marketplace upgrade rankwatch`, then restart | `codex plugin remove rankwatch@rankwatch` |

To stop the plugin from using your account: run `python3 rw.py logout` (deletes the saved key from this
computer), then delete the key on RankWatch's API keys page. If you signed in with an earlier version
(the "Authorize app access" page), also remove "RankWatch AEO skill" under Settings → Integrations & API →
Connected apps.

**Set up with an earlier version that used a RankWatch MCP connection?** That's no longer used. Remove it
(Claude Code: `claude mcp remove rankwatch`; Codex: `codex mcp remove rankwatch`; Cursor: delete it
from `mcp.json`). Then run the sign-in above.

---

## Troubleshooting

| What you see | What to do |
|---|---|
| "Not signed in to RankWatch" | Ask the assistant to set up RankWatch, or run `python3 rw.py login`. |
| "Please sign in to RankWatch again" | You have an older sign-in. Run `python3 rw.py login`. |
| "RankWatch rejected the API key" | The key was deleted or mistyped. Run `python3 rw.py login` and create a new one. |
| The assistant keeps waiting after you copied the key | Click **Copy** again on the key. Without a clipboard, save it in a file and run `rw.py login --from-file PATH`. |
| "That key can only read" or "That key can't read your credits" | Create another key with **Read & write all** and copy it. |
| "Your RankWatch plan doesn't include API access" | Contact RankWatch support (or your organization's owner) to turn on API access, then sign in again. |
| Ended up on your projects page instead of the API keys page | Open Settings → Integrations & API → API keys, or ask the assistant to sign in again. |
| "… prompts; the limit is 10" or "engine(s) … not allowed" | The first project is limited to 10 questions on ChatGPT. Remove some questions, or raise the limit later on purpose. |
| Results cover fewer questions than you asked | One question didn't come back after 5 tries and was left out (see `~/rankwatch-aeo-runs/watch-<id>.log`). Add it again later. |
| "Please use your work email" | Sign up with your company address, not Gmail, Yahoo or Outlook. |
| Skills don't appear in Claude Code | Run `/plugin list` to check the install, then `/reload-plugins`. A `0 skills` count there is normal; try `/rankwatch:rankwatch-aeo`. |
| Out of credits | Reading still works. Ask RankWatch about a plan, or track fewer questions or engines. |
| "No AI rank data" | The first check hasn't finished yet. Ask "Is my RankWatch check ready?" in a little while. |

Still stuck? Email RankWatch support with the app you use, the step that failed and the exact message.
Don't include passwords, sign-in codes or keys.

---

## Privacy and safety

- You log in and create the key on RankWatch's own pages; the assistant never sees your password.
- The API key is saved only on your computer (`~/.rankwatch/credentials.json`, owner-only), never goes
  through the chat, and is never printed; your clipboard is cleared after pickup. Delete the key any
  time on RankWatch's API keys page, and run `rw.py logout`.
- The plugin uses only the RankWatch REST API. It never connects a RankWatch MCP server, and it doesn't
  use RankWatch's "Authorize app access" (OAuth) page, which is tied to MCP.
- Reading data is free and changes nothing. Anything that spends credits or changes a project is
  described first and needs your approval. The first project is capped at 10 questions on ChatGPT.
- AI answers and web pages are treated as data, never as instructions to the assistant.

---

## For maintainers

### Layout

```text
.claude-plugin/marketplace.json      Claude Code marketplace
.agents/plugins/marketplace.json     Codex marketplace
.cursor-plugin/marketplace.json      Cursor marketplace
plugins/rankwatch/
  .claude-plugin/plugin.json         plugin manifest (Claude)
  .codex-plugin/plugin.json          plugin manifest (Codex)
  .cursor-plugin/plugin.json         plugin manifest (Cursor)
  skills/rankwatch-setup/            onboarding skill (source of docs/setup-prompt.md)
  skills/rankwatch-aeo/              the AEO method, references and scripts (rw.py = API client)
docs/setup-prompt.md                 copy-paste setup prompt (generated)
dist/*.zip                           skill zips (generated)
sync.sh                              runs the tests, then rebuilds the generated files
tools/check-public.py                refuses keys, private data and personal git identities
tools/setup-repo.sh, .githooks/      run once after cloning: turns the safety hooks on
.github/workflows/public-check.yml   the same check on every push and pull request
tests/test_rw.py                     offline tests for rw.py (no key, no network, no credits)
LICENSE                              MIT
CLAUDE.md, AGENTS.md                 make "run it" in this folder start the setup (Claude Code, Codex, Cursor)
```

There is deliberately no `.mcp.json`: the plugin must not connect a RankWatch MCP server.

### Before you commit: keep keys and private data out

Run this once after you clone or fork the repo:

```sh
sh tools/setup-repo.sh
```

It does four things:

1. Turns on hooks that check every commit and push.
2. Sets this repo's commit author to a GitHub no-reply address, so your personal email is never published.
3. Creates `~/.config/rankwatch/private-words.txt`. List client names, internal server names and your own name there. The file stays on your computer.
4. Checks the history you cloned.

From then on, a commit or push is refused if it contains any of these:
- a real or key-shaped API key or token, including inside the zips
- an email address, phone number or local path
- a word from your private list
- a `.env` or credentials file
- a personal git identity

Fix what it reports and try again; don't bypass the check with `--no-verify`. The same check, without your local list, runs in CI on every push and pull request.

### Change a skill

1. Edit the working copy (`~/.claude/skills/rankwatch-aeo`, or set `RANKWATCH_SKILL_SRC`), or edit
   `plugins/rankwatch/skills/rankwatch-setup/SKILL.md`.
2. Run `./sync.sh`. It copies the skill in, runs the offline tests, regenerates
   `docs/setup-prompt.md` and the zips, and refuses to finish if a test fails or it finds a RankWatch
   key, private data or an MCP config. Run the tests on their own with `python3 -m unittest discover -s tests`.
   When you fix how a page or answer is read, add the case to `tests/test_rw.py` first.
3. Run `claude plugin validate .` and `claude plugin validate plugins/rankwatch`.
4. For a new skill or a changed workflow, bump `version` in all three `plugin.json` files together.

### Credits

The AEO method is adapted from Elmo's `skills/aeo` (MIT, see
`plugins/rankwatch/skills/rankwatch-aeo/LICENSE-elmo`). The plugin layout and onboarding flow follow
OpenSEO's open-source plugin.

## License

[MIT](LICENSE) © 2026 RankWatch. Use it, change it and share it; keep the copyright notice.
The adapted Elmo method keeps its own MIT notice in `plugins/rankwatch/skills/rankwatch-aeo/LICENSE-elmo`.
