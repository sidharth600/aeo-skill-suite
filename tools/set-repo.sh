#!/bin/sh
# Point every install command and link at the GitHub repo this copy is published from.
#   sh tools/set-repo.sh rankwatch/aeo-skill-suite
# Rewrites the address in the README, docs and skills, records it for the safety check, and rebuilds.
set -e
cd "$(git rev-parse --show-toplevel)"
new="$1"
case "$new" in */*) ;; *) echo "Usage: sh tools/set-repo.sh OWNER/REPO   (for example rankwatch/aeo-skill-suite)"; exit 1 ;; esac
old=$(sed -nE 's#.*Plugin repository: `https://github\.com/([^/`]+/[^/`]+)`.*#\1#p' plugins/rankwatch/skills/rankwatch-setup/SKILL.md | head -1)
[ -n "$old" ] || { echo "Couldn't find the current repo address in the setup skill"; exit 1; }
git config rankwatch.publicRepo "$new"
if [ "$old" = "$new" ]; then echo "Already set to $new"; exit 0; fi
git ls-files -z | xargs -0 grep -lIF "$old" -- 2>/dev/null | grep -v '^dist/' | while IFS= read -r f; do
  OLD="$old" NEW="$new" python3 -c 'import os,sys; p=sys.argv[1]; s=open(p).read(); open(p,"w").write(s.replace(os.environ["OLD"], os.environ["NEW"]))' "$f"
  echo "updated $f"
done
./sync.sh
echo "Install commands now use $new"
