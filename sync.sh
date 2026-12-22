#!/bin/sh
# Copy the working skill into the plugin and rebuild the copy-paste setup prompt and the skill zip.
# Run from this folder after editing the skill:  ./sync.sh
set -e
SRC="${RANKWATCH_SKILL_SRC:-$HOME/.claude/skills/rankwatch-aeo}"
DEST="plugins/rankwatch/skills/rankwatch-aeo"
rsync -a --delete --exclude __pycache__ --exclude '*.pyc' "$SRC/" "$DEST/"
# Offline tests (no key, no network, no credits): stop before anything is rebuilt if a report breaks.
if ! python3 -m unittest discover -s tests -q 2>/tmp/rankwatch-tests.log; then
  cat /tmp/rankwatch-tests.log; echo "Tests failed: fix them before shipping"; exit 1; fi
find plugins -name __pycache__ -type d -prune -exec rm -rf {} +
# The setup prompt is the setup skill without its front matter: one source of truth.
awk 'BEGIN{n=0} /^---$/ && n<2 {n++; next} n>=2' plugins/rankwatch/skills/rankwatch-setup/SKILL.md > docs/setup-prompt.md
# Zip for Claude's Customize -> Skills upload (Free plan) and for sharing.
rm -f dist/rankwatch-aeo-skill.zip dist/rankwatch-setup-skill.zip
mkdir -p dist
(cd plugins/rankwatch/skills && zip -qr ../../../dist/rankwatch-aeo-skill.zip rankwatch-aeo -x '*/__pycache__/*' \
  && zip -qr ../../../dist/rankwatch-setup-skill.zip rankwatch-setup)
# Refuse to ship a key.
if grep -rEn 'rw_(live|oat)_[A-Za-z0-9]{12,}' plugins docs dist 2>/dev/null; then echo "Found a RankWatch key above: remove it"; exit 1; fi
# Refuse to ship keys, private data or a personal git identity (see tools/check-public.py), and keep the hooks on.
git rev-parse --git-dir >/dev/null 2>&1 && git config core.hooksPath .githooks
python3 tools/check-public.py || { echo "Fix the items above before shipping"; exit 1; }
echo "synced: $DEST, docs/setup-prompt.md, dist/*.zip"
