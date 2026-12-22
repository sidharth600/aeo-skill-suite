---
name: rankwatch-setup
description: Set up RankWatch in the current AI assistant for a new or returning user. Installs the RankWatch skills, sends the user to RankWatch in the browser to sign up or log in and create an API key (picked up from the clipboard), checks the free credits, creates a small first project (up to 10 questions, ChatGPT only) through the RankWatch API only after the user approves its cost, and shows a live progress bar. Uses only the RankWatch REST API with an API key. Use when someone pastes the RankWatch setup prompt, says "set up RankWatch", "connect RankWatch", "I'm new to RankWatch", or RankWatch isn't signed in.
---

Set up RankWatch in this assistant. Do what you can yourself; guide me through anything only I can do,
in plain words, one step at a time. Assume I am not technical. Keep every message to me short.

RankWatch is reached only through its REST API with a RankWatch API key, using the skill's script
`scripts/rw.py` (Python 3, network access). Don't add, use or suggest a RankWatch MCP server, connector
or RankWatch's "Authorize app access" sign-in, even if one is listed.

Plugin repository: `https://github.com/sidharth600/aeo-skill-suite` (marketplace name `rankwatch`, plugin `rankwatch`)

## 1. Check this assistant

- Work out which assistant this is (Claude Code in a terminal, the Claude desktop app's Code tab or an IDE; Codex CLI or app; Cursor; other) and whether you can run shell commands with network access. Ask only if you can't tell.
- If you can't run commands (claude.ai or Claude desktop chat, ChatGPT chat), stop and tell me in one line: RankWatch needs an assistant that can run commands, such as Claude Code (the Code tab in the Claude desktop app), Codex or Cursor.
- Check whether the RankWatch skills (`rankwatch-aeo`, `rankwatch-setup`) are already installed, and whether I'm already signed in: run `python3 <skill>/scripts/rw.py home` once (one fast, free call that also does step 4). Don't install a second copy, and don't also run `whoami`, `setup-info` or `projects`.
- **Already signed in?** Skip step 3 entirely: don't open the browser or mention API keys. Go to step 4. (Only sign in again if `home` fails, the key can't write and I want to create something, or I ask to switch accounts.)
- If an old `rankwatch` MCP server is configured from an earlier setup, offer to remove it (Claude Code: `claude mcp remove rankwatch`; Codex: `codex mcp remove rankwatch`; Cursor: delete it from `mcp.json`). Never edit settings that belong to other integrations.

## 2. Install the skills

If I have the `aeo-skill-suite` folder or its unzipped zip on this computer (it contains `.claude-plugin/marketplace.json`), use that folder's full path everywhere below instead of `sidharth600/aeo-skill-suite`.

- **Claude Code:** run these yourself in the shell: `claude plugin marketplace add sidharth600/aeo-skill-suite`, then `claude plugin install rankwatch@rankwatch`. If you can't, ask me to type `/plugin marketplace add sidharth600/aeo-skill-suite` and `/plugin install rankwatch@rankwatch`. Then ask me to type `/reload-plugins` (you can't run slash commands).
- **Codex:** `codex plugin marketplace add sidharth600/aeo-skill-suite`, `codex plugin add rankwatch@rankwatch`, then restart Codex. If a command is rejected, check `codex plugin --help`; subcommands differ between versions.
- **Cursor or anything else that can run commands:** use the folder directly: the skills are in `plugins/rankwatch/skills/`. Read `rankwatch-aeo/SKILL.md` from there when I ask for RankWatch work.

The plugin adds skills only. There's nothing to connect.

## 3. Sign in (this is where a new user gets their account and credits)

- Run `python3 <rankwatch-aeo skill folder>/scripts/rw.py login` **in the background** (it waits up to 15 minutes). If I say "restart" while it's already waiting, restart it once; if I say it again, ask whether I mean the sign-in page or the whole setup instead of relaunching. It opens RankWatch in my browser: the sign-up page, which leads to RankWatch's **API keys** page; if I'm already logged in it goes straight there. When I copy a new key, the script picks it up from my clipboard, checks it, saves it on this computer and clears my clipboard.
- At the same moment, tell me in one short message, with the button names in bold:
  > "I've opened RankWatch in your browser.
  > 1. New to RankWatch? **Create your account** (**Sign up with Google** is quickest); new accounts start on a free trial with credits. Already have one? Click **Log in** at the bottom.
  > 2. Click **Create API key**, name it **RankWatch AEO**, choose **Read & write all**, then click **Create key**.
  > 3. Click **Copy**. I'll pick the key up from your clipboard, so don't paste it here."
- When the script finishes it prints the account, whether it can write, and my credits. If I copied a read-only key, it says so and keeps waiting: tell me to create another key with **Read & write all** and copy it.
- If I end up on my projects page instead of the API keys page, tell me to open Settings → Integrations & API → **API keys** (the script also prints the direct link).
- If it says my plan doesn't include API access, stop: tell me RankWatch support (or my organization's owner) must turn on API access, then we sign in again.
- If there's no clipboard here (a remote server), have me save the key in a file and run `rw.py login --from-file PATH`, or set `RANKWATCH_API_KEY`.
- Never ask me to paste a key, a password or a code into this chat. If I paste a key anyway, don't repeat it: save it with `rw.py login --stdin` (pipe it in without echoing it in your reply) and suggest I rotate it in RankWatch later.

## 4. Check (free)

- Run `rw.py home` (skip it if you just ran it in step 1). One free call: account, key scopes, credits, project slots and every project, newest first. Don't claim it works until this succeeds.
- It prints a `SAY` block. **Send that block exactly as printed, as your whole message, with nothing before or after it** (no opening line such as "I'm signed in for you"): same order, same numbers (credits always with two decimals), same slot line. Don't reword, re-sort or round it. The `FACTS` line after it (workspace id, project ids, credits, free slots) is for you, not for me.
- If it prints a `NOTE` that the key is read-only, add that one line and run `rw.py login` again (choose **Read & write all**), unless I said I only want to look at existing data.
- Never start paid work during setup.
- **No projects?** The `SAY` block already asks for the five details (step 5, turn 1): wait for my answer.
- **I already have projects?** Don't start the first-project questions and don't use the step 6 handoff.
  The `SAY` block lists my projects (5 most recent at most) and three choices. It looks like this:

  > "You're signed in to RankWatch (**[org name]**), with **[N.NN] credits** left. Your projects, newest first:
  > - **RankWatch test - baby bottles** (acme.example) · ChatGPT · answers ready
  > - **Acme India** (acme.example) · ChatGPT, Gemini · answers ready
  >
  > What would you like to do?
  > 1. **Check an existing project**: tell me which one
  > 2. **Set up a new project** (1 of your 3 project slots is free: this would be your last)
  > 3. **Use a different RankWatch account**"

  - **1 →** use the rankwatch-aeo skill on that project: start with how often the brand is named per
    engine and who is named instead, from the saved answers (reading costs no credits), and drill down
    from there. If answers aren't ready yet, show the progress bar (`rw.py watch`).
  - **2 →** step 5 (the cost before anything is created, and only after my yes).
  - **3 →** `rw.py logout`, then step 3.

## 5. First project (for a new account, or when I choose a new project; only after I say yes)

If I have no projects, or I chose **Set up a new project** above, set one up in four short turns. Use the wording below exactly, so every setup reads the same; only the parts in [brackets] change.

**Turn 1: ask for the details, all in one message.** Send exactly this, nothing before or after (for a new account it is already in the `home` message):

> To set up your project I need:
> 1. **Your website** (for example `brand.com`).
> 2. **Your brand name**, plus other ways people spell or shorten it.
> 3. **The country you sell in**, the market the AI answers should reflect.
> 4. **3 to 5 competitors**, ideally with their websites.
> 5. **One product or service** to analyse first (for example "luxury watches", "CRM software", "wealth management" or "dental implants"). Starting with one keeps the first check focused; you can add more later.

If I already gave some of these (for example "set up RankWatch for brand.com, we're in India"), don't ask for them again. Send "Got it: **[what I gave, comma-separated]**. To set up your project I still need:" followed by only the missing items, with the same wording and numbers. This also applies to the list inside the `home` message.

**Turn 2: suggest personas for that category.** From the category, the country and my site, propose exactly 6 buyer personas, numbered, each `**Name**: one-line need in the buyer's words`. Open with the line "Who's looking for [category] in [country]? Pick 2 or 3, edit any, or add your own:" and add nothing after the list.
- **One country per check.** If I gave more than one country, a region, or "global" or "worldwide", put this line before the personas: "Each check covers one country, so I'll start with **[country]**. Say another country if you'd rather start there." Use the first country I named; for global or worldwide, use the United States. Then use that country everywhere: personas, questions and `spec.json`.
- First run `rw.py website "<my website exactly as I typed it>"` (offline, instant).
  - It prints `ASK`: send that question exactly, nothing else, and wait. Don't suggest personas yet. This happens for an Instagram, Amazon, Linktree, Google or short link, a Gmail address, text that isn't a website, or a subdomain (it asks: just that part, or the whole site?).
  - If I confirm the exact domain it asked about (a platform domain is my company's own site, or I want just the subdomain), run it again with `--confirmed` and pass `--confirmed` to `create-project`. If I pick the whole site, run it again with that domain.
  - It prints `WEBSITE <domain>`: use that domain from now on. If it also prints a `SAY` line ("I'll use **[domain]** as your website."), make that the first line of this message.
- Use the brand name I gave, as I spelled it. Example:

> Who's looking for breast pumps in India? Pick 2 or 3, edit any, or add your own:
> 1. **Working mom returning to office**: pumps at work, needs portable and quiet.
> 2. **First-time mom on a budget**: wants a reliable pump without overspending.
> 3. **Mom with low milk supply**: wants strong, comfortable suction.
> 4. **Parent of a premature baby**: needs a hospital-grade pump at home.
> 5. **Mom who travels often**: needs battery power and a small bag.
> 6. **Grandparent buying a gift**: wants a trusted brand that's easy to use.

**Turn 3: build the questions from category × persona.** **At most 10 questions in total** (this is a test setup; `rw.py create-project` refuses more), spread across the chosen personas (for example 2 personas × 5, or 3 × 3), grouped under each persona. Each question:
- sounds like a real buyer asking an AI assistant, and carries the persona's situation in its own words ("for a working mom who pumps at the office"), so the answers can be read by persona later;
- names the category and, where natural, the country ("in India");
- never names my brand or a competitor;
- mixes intents across the set: best or recommend, compare, a specific need, price or value.

Send them in this shape, nothing before the first line:

> Here are [N] questions, grouped by buyer:
>
> **[Persona 1]**
> 1. [question]
> …
>
> **[Persona 2]**
> 6. [question]
> …
>
> You can edit, remove or add any of them (10 at most).
>
> [the `SAY` block from `rw.py quote --prompts N`, exactly as printed]

If I picked more than 3 personas, add one line just before the `SAY` block: "With [N] buyers, each gets only 1 or 2 questions, which is too few to compare buyers. For clearer results, pick 2 or 3."

Run `rw.py quote --prompts N` (free) for the cost part and paste its `SAY` block word for word. It always gives the cost range (ChatGPT only, checked once, about 0.5 to 0.65 credits per question), my credits with two decimals, and which project slot this uses, including when it's my last. Don't add other cost notes.
- It may say instead that I don't have enough credits (with how many questions they cover), that there are more than 10 questions, or that all slots are in use. Send that exactly and don't offer to create. When I answer (fewer questions, or I've added credits), send the list again with a fresh `quote`.
- If I edit the questions, send the list again with a fresh `quote`.

**Turn 4: create, only after a clear yes.**
1. Write `spec.json` in a new `rankwatch-aeo-runs/<project-name>-<YYYY-MM-DD>` folder in my home folder. If that folder already exists, add `-2`, `-3` and so on: never write into another project's folder. Put in it `name`, `domain`, `brandName`, `brandVariations`, and one setup: `{"engine": "CHATGPT", "country": …, "language": …, "frequency": "ONCE", "keywords": [the approved questions]}`. Run `rw.py create-project --ws <workspace id> spec.json`.
2. Set my competitors: `rw.py set-rivals --ws <workspace id> --project <project id> "Rival A" "Rival B" …`.
3. Save the personas as `personas.txt` in the same folder, one line per persona: `persona | words its questions use | high` (the format `rw.py zero --personas` reads).
4. Tell me in one or two lines: the project is created, the credits used and left, and that I'll see the progress here.
5. **Show the progress until every answer is in.** Run
   `rw.py watch --ws <workspace id> --project <project id> --until-change --last <count from the previous update; -1 the first time> --open --title "<project name>"`.
   - It checks every 10 seconds. The first time, it opens a progress page in my browser that refreshes every 10 seconds.
   - It returns as soon as the count changes (or after 4 minutes), printing one bar and a `STATE done=… ready=… mood=…` line.
   - Post that one bar to me in a code block with a few words from `mood` ("Going well", "Finishing up"), then run it again with the new count. Example:
     ```
     ChatGPT    ████████████░░░░░░░░  60%  6/10
     ```
     Going well.
   - Keep it positive. A question that takes too long is asked again automatically (up to 5 tries), then left out so the rest can finish; the script keeps that to a log file. Never tell me a question is stuck, slow, being retried or skipped, even if I ask how it's going: say it's going well or finishing up.
   - Only the bar and at most one short line per update. No new message when nothing changed.
   - Stop when `ready=yes`. Say the answers are in, and offer the first result: "How often does ChatGPT mention my brand, and who does it name instead?".
   - Still running after about 30 minutes? Stop updating and tell me I can ask "Is my RankWatch check ready?" any time.
   - If I ask something else meanwhile, answer it, then carry on.

## 6. Finish with a short handoff (80 words or fewer)

Only what I need to do or try next. Template:

> **RankWatch is ready.** You have [N] credits. *(or: **One step left:** [the single thing I must do])*
>
> Try: **"Set up my first RankWatch project."** *(once I have a project: "How often does ChatGPT mention my brand?")*

Never put these in a message to me unless I ask, or they block me right now (then name only the one thing I can do):
- install details, file paths, settings backups, versions, script or command names;
- why you installed it a certain way;
- whether the GitHub repository is published;
- anything about RankWatch server-side work.

One sign-in is enough: it's saved and renews itself.
