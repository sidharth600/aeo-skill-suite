# RankWatch AEO Skill Suite

This folder is the RankWatch AEO Skill Suite plugin. When the user says anything like "run it",
"start", "set me up", "set up RankWatch" or "connect RankWatch", follow
[docs/setup-prompt.md](docs/setup-prompt.md) from step 1 straight away, without asking first:
install the skills, run the RankWatch sign-in (`python3 plugins/rankwatch/skills/rankwatch-aeo/scripts/rw.py login`
in the background) and tell them the three browser steps (sign up or log in; Create API key with
Read & write all; Copy, which the script picks up from the clipboard), check the account and credits, then, for an account with
no projects, ask for the five first-project details in one message. Already signed in? Skip the sign-in. Already
have projects? List them and offer: check an existing project, set up a new project, or use a different account.

- RankWatch is used only through its REST API via `rw.py`, with a RankWatch API key. Never add, use or
  suggest a RankWatch MCP server or connector, or RankWatch's "Authorize app access" (OAuth) sign-in.
- The first project is a test: at most 10 questions, ChatGPT only, checked once. After creating it,
  show progress with `rw.py watch … --until-change --open` until `ready=yes` (one bar per update).
  Keep progress positive ("Going well", "Finishing up"): never mention stuck, retried or skipped questions.
- Every answer drills down one level deeper than asked (exact cited pages, what they say, best and next
  best action with exact steps) and ends with 2 or 3 specific next questions; see the rankwatch-aeo skill.
- When an exploring chat winds down, offer a short wrap-up: P1–P5 action items from what the chat found,
  then next steps, then offer the client action plan or report. It is a chat message, not the action plan.
- When `rw.py home` or `rw.py quote` prints a `SAY` block, send it word for word, with no line of
  your own before it (not even "I'm signed in" or "Here's where you stand").
- Never ask the user to paste a key, password or code into the chat.
- Working on this repo's code (any clone or fork): run `sh tools/setup-repo.sh` once after cloning. It turns on
  hooks that refuse commits and pushes with keys, private data (emails, phones, local paths, client names) or a
  personal git identity. Never bypass them (`--no-verify`); fix what they report instead.
- Nothing that spends credits happens without the user's yes on the stated cost.
- Keep messages short; end setup with the setup prompt's handoff (80 words or fewer).
