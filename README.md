<p align="center">
  <img src="docs/images/banner.svg" alt="RankWatch AEO Skill Suite: get your brand named in ChatGPT, Gemini, Claude, Perplexity and Google AI Mode answers" width="100%"/>
</p>

<h1 align="center">RankWatch AEO Skill Suite</h1>

<p align="center">
  <b>See how ChatGPT, Gemini, Claude, Perplexity and Google AI Mode talk about your brand,<br/>
  which exact pages they cite instead of you, and what to change so they recommend you.</b>
</p>

<p align="center">
  <a href="https://go.rankwatch.com/signup?utm_source=github&utm_medium=readme&utm_campaign=aeo-skill-suite"><img src="https://img.shields.io/badge/Free%20trial-Sign%20up-d97757?style=for-the-badge" alt="Free trial: sign up"/></a>
  <a href="#install"><img src="https://img.shields.io/badge/Claude%20Code%20%C2%B7%20Codex%20%C2%B7%20Cursor-plugin-cc785c?style=for-the-badge" alt="Plugin for Claude Code, Codex and Cursor"/></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue?style=for-the-badge" alt="MIT license"/></a>
</p>

When someone asks an AI assistant *"what's the best breast pump for working moms?"*, the answer names a
few brands and cites a few pages. This plugin measures whether you're in those answers, using your own
buyer questions on [RankWatch](https://www.rankwatch.com/?utm_source=github&utm_medium=readme&utm_campaign=aeo-skill-suite),
then drills down: **which questions you lose → who is named instead → the exact pages AI cites → what
those pages say → your best next action, step by step.**

![A drill-down answer listing the pages AI cites when the brand is missing, with a best action, next best action and three next questions](docs/images/03-drill-down.png)

## What you get

- **AI visibility rate** per engine and question: how often you're named, out of how many answers.
- **Who AI names instead**, by buyer persona and question.
- **The exact pages AI cites**, their type (review list, product page, forum, PDF…) and what they say.
- **AI shopping gaps**: which shops show your rivals and not you.
- **Page check**: which facts AI compares are missing or hard to read on your own pages.
- **Action plans** with the page, the sections to add, an owner and a date to measure again.

## Install

You need an assistant that can run commands: **Claude Code** (including the Code tab of the Claude
desktop app), **Codex** or **Cursor**.

**Claude Code**

```text
/plugin marketplace add sidharth600/aeo-skill-suite
/plugin install rankwatch@rankwatch
```

**Codex**

```bash
codex plugin marketplace add sidharth600/aeo-skill-suite
codex plugin add rankwatch@rankwatch
```

**Cursor and others:** open this folder and paste the [setup prompt](docs/setup-prompt.md).

Then say **"Set up RankWatch"**.

## Get started

Setup opens RankWatch in your browser. You do three things there:

1. **Create your account** (new accounts start on a free trial with credits), or **Log in**.
2. Click **Create API key**, choose **Read & write all**, then **Create key**.
3. Click **Copy**. The assistant picks the key up from your clipboard and saves it on your computer.
   Never paste it into the chat.

Then give your website, brand, country, 3 to 5 competitors and one product or service. The assistant
suggests buyer personas, writes up to 10 questions with you, tells you the cost, and after your yes
creates your first project and shows progress until the answers are in.

| Sign in, with nothing pasted into the chat | Progress while answers come in |
|---|---|
| ![The assistant opens RankWatch, the user creates an API key and clicks Copy, and the assistant signs in from the clipboard](docs/images/01-sign-in.png) | ![Progress bars for ChatGPT and Gemini filling to 100 percent, then a summary of how often the brand is named](docs/images/02-progress.png) |

## Everyday use

Ask in plain words:

- "How often does ChatGPT mention my brand, and who does it recommend instead?"
- "Which pages do AI answers cite for breast pumps, and do they mention us?"
- "Which shops do AI shopping answers send buyers to?"
- "Write an action plan for my weakest topic, checking my own pages first."

Every answer ends with the best next action and 2 or 3 follow-up questions. When you're done, it sums up
the action items from the chat.

The skills can also be called directly: `/rankwatch:rankwatch-setup` and `/rankwatch:rankwatch-aeo` in
Claude Code, `$rankwatch-setup` and `$rankwatch-aeo` in Codex.

## Credits

Reading your results is free. Credits are used only when RankWatch asks AI engines new questions, and
the assistant always states the cost and waits for your yes.

| What you do | Credits |
|---|---|
| Results, citations, shopping, competitors | Free |
| 1 question on 1 AI engine, once | 0.5 |
| First project: up to 10 questions on ChatGPT, once | about 5 to 7 |

## Privacy

- You sign in and create the key on RankWatch's own pages; the assistant never sees your password.
- The key is saved only on your computer (`~/.rankwatch/credentials.json`, readable only by you) and
  never goes through the chat. Your clipboard is cleared after pickup.
- Nothing that spends credits or changes a project happens without your approval.
- To disconnect, run `python3 rw.py logout` and delete the key on RankWatch's API keys page.

## Update

- **Claude Code:** `/plugin marketplace update rankwatch`, then `/plugin update rankwatch@rankwatch`
- **Codex:** `codex plugin marketplace upgrade rankwatch`, then restart Codex

## Help

| What you see | What to do |
|---|---|
| "Not signed in to RankWatch" | Say "Set up RankWatch", or run `python3 rw.py login`. |
| The assistant keeps waiting after you copied the key | Click **Copy** again. Without a clipboard, use `rw.py login --from-file PATH`. |
| "That key can only read" | Create another key with **Read & write all** and copy it. |
| Skills don't appear in Claude Code | Run `/reload-plugins`, then try `/rankwatch:rankwatch-aeo`. |

Still stuck? Contact RankWatch support with the step that failed and the exact message (never a key or
password).

## Contributing

See [CONTRIBUTING.md](.github/CONTRIBUTING.md).

## Credits and license

The AEO method is adapted from [Elmo](https://github.com/elmohq/elmo)'s AEO skill (MIT). The plugin
layout follows [OpenSEO](https://github.com/every-app/open-seo).

[MIT](LICENSE) © 2026 RankWatch.
