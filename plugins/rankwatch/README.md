# RankWatch AEO Skill Suite

Find out how ChatGPT, Gemini, Claude, Perplexity and Google AI Mode talk about your brand, which pages
and shops they send people to instead, and exactly what to change on your pages and listings to show up
more often.

## What's inside

- **`rankwatch-setup`**: sends you to RankWatch in your browser to sign up or log in and create an API key,
  checks your credits, and sets up a small first project (up to 10 questions on ChatGPT) only after you
  approve its cost, with a progress bar while the answers come in. New accounts start on a free trial.
- **`rankwatch-aeo`**: the full AI visibility method: measure, check your own pages, and write an
  owner-ready action plan with a date to measure again. Every answer drills down to the exact pages AI
  cites, what they say, and the best and next best action with exact steps.

Everything talks to the RankWatch REST API with your RankWatch API key, through the skill's script. There is
no MCP server and nothing to connect. Your assistant needs to be able to run commands (Claude Code,
Codex, Cursor).

## Install

In Claude Code:

```text
/plugin marketplace add sidharth600/aeo-skill-suite
/plugin install rankwatch@rankwatch
```

In Codex: `codex plugin marketplace add sidharth600/aeo-skill-suite`, `codex plugin add rankwatch@rankwatch`,
then restart.

Then say **"Set up RankWatch"**. RankWatch opens in your browser: create your account or log in, click
**Create API key**, choose **Read & write all**, click **Create key** and **Copy**. Your assistant picks
the key up from your clipboard. Never paste a key or password into the chat.

## Try it

- "Set up RankWatch for my website."
- "How often do ChatGPT and Gemini mention my brand, and who do they recommend instead?"
- "Write an action plan for my weakest topic."

Full setup steps are in the repository README.
