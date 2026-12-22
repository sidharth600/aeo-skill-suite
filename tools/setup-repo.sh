#!/bin/sh
# Run once after cloning or forking:  sh tools/setup-repo.sh
# Turns on the safety hooks and makes sure your commits won't show your personal name or email.
set -e
cd "$(git rev-parse --show-toplevel)"
git config core.hooksPath .githooks
chmod +x .githooks/* 2>/dev/null || true

no_reply() {   # GitHub no-reply address of the account that owns origin (your fork), else your gh account
  owner=$(git remote get-url origin 2>/dev/null | sed -nE 's#.*github\.com[:/]([^/]+)/.*#\1#p')
  addr=""
  if [ -n "$owner" ]; then
    addr=$(gh api "users/$owner" --jq 'select(.type=="User") | "\(.id)+\(.login)@users.noreply.github.com"' 2>/dev/null || true)
  fi
  if [ -z "$addr" ]; then
    addr=$(gh api user --jq '"\(.id)+\(.login)@users.noreply.github.com"' 2>/dev/null || true)
  fi
  echo "$addr"
}

email=$(git config user.email || true)
ok=no
case "$email" in *@users.noreply.github.com) ok=yes ;; esac
if [ "$ok" = no ] && git config --get-all rankwatch.allowedEmail | grep -qxF "$email"; then ok=yes; fi
if [ "$ok" = no ]; then
  addr=${RW_GIT_EMAIL:-$(no_reply)}
  if [ -z "$addr" ]; then
    echo "Set a GitHub no-reply email for this repo (GitHub > Settings > Emails), for example:"
    echo "  git config user.email 12345+yourname@users.noreply.github.com"
    exit 1
  fi
  git config user.name "${RW_GIT_NAME:-RankWatch}"
  git config user.email "$addr"
fi

# Which repo this copy is published from: the original you forked (remote "upstream") if there is one,
# else origin. Install commands and links must point there; the safety check holds them to it.
pub=$(git remote get-url upstream 2>/dev/null || git remote get-url origin 2>/dev/null || true)
pub=$(echo "$pub" | sed -nE 's#.*github\.com[:/]([^/]+/[^/.]+)(\.git)?$#\1#p')
case "$pub" in
  */aeo-skill-suite|*/rankwatch-aeo)
    git config rankwatch.publicRepo "$pub"
    echo "Published as $pub. If install commands still point elsewhere, run: sh tools/set-repo.sh $pub" ;;
esac

words="$HOME/.config/rankwatch/private-words.txt"
if [ ! -f "$words" ]; then
  mkdir -p "$(dirname "$words")"
  printf '# One word or phrase per line: client names, internal hosts, your own name.\n# Checked before every commit and push; this file never leaves your computer.\n' > "$words"
  chmod 600 "$words"
  echo "Add client names, internal hosts and your own name to $words"
fi

echo "Hooks on. Your commits here will show: $(git config user.name) <$(git config user.email)>"
if ! python3 tools/check-public.py --history; then
  echo "This repo's history already has the items above. Don't push it anywhere public as it is."
  exit 1
fi
