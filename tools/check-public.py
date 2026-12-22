#!/usr/bin/env python3
"""Stop keys, private data and personal git identities from reaching a shared repo.

Run by the git hooks in .githooks (set up with tools/setup-repo.sh), by sync.sh and by CI.

  python3 tools/check-public.py              # tracked files in the working tree
  python3 tools/check-public.py --staged     # what is about to be committed (pre-commit hook)
  python3 tools/check-public.py --push NAME  # commits about to be pushed to remote NAME (pre-push hook, refs on stdin)
  python3 tools/check-public.py --range A..B  # the commits after A up to B (CI: a pull request or a push)
  python3 tools/check-public.py --history    # every file in every commit, e.g. right after forking
                                             (git identity is checked only on commits not yet on a remote)
  add --ci to skip the checks that need this computer (real key values, private words, git identity)

What it refuses, everywhere it looks (zip files are opened):
  - the real API keys and tokens on this computer (RankWatch env files and credentials, gh tokens,
    environment variables named *KEY*, *TOKEN*, *SECRET*); values are never printed
  - anything shaped like a key or token (RankWatch, GitHub, OpenAI, Anthropic, AWS, Google, Slack, JWT, private keys)
  - email addresses and phone numbers, except obvious examples
  - local paths such as /Users/<name>
  - words listed in ~/.config/rankwatch/private-words.txt or .git/info/private-words (client names,
    internal hosts, your own name); these lists stay on your computer and are never committed
  - files that hold secrets: .env, *.env, credentials.json, *.jsonl, settings.local.json, keys
  - commits whose author or committer email is not a GitHub no-reply address or one allowed with
    git config --add rankwatch.allowedEmail you@example.com
  - install commands or links that point at a copy of this repo other than the official one
    (rankwatch/aeo-skill-suite) or the one it is published from (git config rankwatch.publicRepo, set by
    tools/set-repo.sh; in CI, the repo being checked), for example a personal fork's address
"""
import io, json, os, re, subprocess, sys, zipfile
from pathlib import Path

HOME = Path.home()

KEY_PATTERNS = [
    ("RankWatch key", r"\brw_(?:live|oat|test)_[A-Za-z0-9]{12,}"),
    ("GitHub token", r"\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{40,}"),
    ("OpenAI/Anthropic key", r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_\-]{24,}"),
    ("AWS key", r"\bAKIA[0-9A-Z]{16}\b"),
    ("Google key", r"\bAIza[0-9A-Za-z_\-]{35}"),
    ("Slack token", r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    ("private key", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("JWT", r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    ("hard-coded secret", r"(?i)\b(?:api[_-]?key|secret|password|passwd|token)\b\s*[:=]\s*['\"][A-Za-z0-9_\-\.]{16,}['\"]"),
]
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
EMAIL_OK_USERS = {"someone", "you", "name", "user", "noreply", "no-reply", "+claudebot", "claudebot", "hello", "support"}
EMAIL_OK_DOMAINS = ("example.com", "example.org", "example.net", "acme.com", "anthropic.com", "users.noreply.github.com")
PHONE = re.compile(r"(?<![\w.+-])(?:\+91[\s-]?[6-9]\d{4}[\s-]?\d{5}|\+\d{1,3}[\s-]\d{3}[\s-]?\d{3}[\s-]?\d{3,4})(?![\w.])")
LOCAL_PATH = re.compile(r"/Users/(?!Shared\b)[A-Za-z0-9_.-]+|/home/(?!runner\b)[a-z0-9_.-]+/|[A-Z]:\\\\?Users\\\\?[A-Za-z0-9_.-]+")
BAD_FILE = re.compile(r"(^|/)(\.env|[^/]*\.env|credentials\.json|[^/]*\.jsonl|settings\.local\.json|id_rsa[^/]*|[^/]*\.pem|[^/]*\.p12|\.rankwatch[^/]*)$")
CANONICAL_REPO = "rankwatch/aeo-skill-suite"   # the official home; any copy may point here
REPO_REF = re.compile(r"(?:github\.com/|marketplace add )([A-Za-z0-9_.-]+/(?:aeo-skill-suite|rankwatch-aeo))(?![\w-])")
SKIP_SELF = {"tools/check-public.py"}   # holds the patterns themselves


def git(*args, binary=False):
    r = subprocess.run(["git", *args], capture_output=True)
    return r.stdout if binary else r.stdout.decode("utf-8", "ignore")


def real_secrets():
    """Values of the keys and tokens on this computer, kept in memory only."""
    out = {}
    def add(label, v):
        v = (v or "").strip().strip("\"'")
        if len(v) >= 16:
            out[v] = label
    for f in (HOME / ".rankwatch.env", HOME / ".rankwatch-live.env", Path(".env")):
        if f.is_file():
            for line in f.read_text(errors="ignore").splitlines():
                if "=" in line and not line.lstrip().startswith("#"):
                    k, v = line.split("=", 1)
                    if re.search(r"KEY|TOKEN|SECRET|PASS", k, re.I):
                        add(f"{f.name} {k.replace('export', '').strip()}", v)
    cred = HOME / ".rankwatch" / "credentials.json"
    if cred.is_file():
        def walk(o, p):
            if isinstance(o, dict):
                for k, v in o.items():
                    walk(v, f"{p}.{k}")
            elif isinstance(o, list):
                for v in o:
                    walk(v, p)
            elif isinstance(o, str) and re.search(r"key|token|secret", p, re.I) and not p.endswith(("prefix", "name")):
                add(p, o)
        try:
            walk(json.loads(cred.read_text()), "credentials.json")
        except ValueError:
            pass
    try:
        status = subprocess.run(["gh", "auth", "status"], capture_output=True, text=True)
        for acct in set(re.findall(r"account (\S+)", status.stdout + status.stderr)):
            add(f"gh token ({acct})", subprocess.run(["gh", "auth", "token", "-u", acct], capture_output=True, text=True).stdout)
    except OSError:
        pass
    for k, v in os.environ.items():
        if re.search(r"KEY|TOKEN|SECRET|PASSWORD", k) and not re.search(r"BASE|URL|PATH|FILE", k):
            add(f"environment variable {k}", v)
    return out


def private_words():
    words = []
    for f in (HOME / ".config" / "rankwatch" / "private-words.txt", Path(git("rev-parse", "--git-dir").strip() or ".git") / "info" / "private-words"):
        if f.is_file():
            words += [w.strip().lower() for w in f.read_text().splitlines() if w.strip() and not w.startswith("#")]
    return words


class Checker:
    def __init__(self, ci):
        self.ci = ci
        self.secrets = {} if ci else real_secrets()
        self.words = [] if ci else private_words()
        allowed = [] if ci else git("config", "--get-all", "rankwatch.allowedEmail").split()
        self.allowed_emails = {e.lower() for e in allowed}
        repo = os.environ.get("GITHUB_REPOSITORY", "") if ci else git("config", "rankwatch.publicRepo").strip()
        self.public_repo = repo if repo.lower().endswith(("/aeo-skill-suite", "/rankwatch-aeo")) else ""
        self.wrong_repo = set()
        self.problems = []

    def flag(self, where, what):
        self.problems.append(f"{where}: {what}")

    def text(self, t, where):
        for v, label in self.secrets.items():
            if v in t:
                self.flag(where, f"contains your real {label} (value hidden)")
        for label, pat in KEY_PATTERNS:
            for m in re.finditer(pat, t):
                self.flag(where, f"looks like a {label}: {m.group(0)[:8]}… (rest hidden)")
        for m in EMAIL.finditer(t):
            e = m.group(0).lower()
            user, dom = e.split("@", 1)
            if user in EMAIL_OK_USERS or dom.endswith(EMAIL_OK_DOMAINS) or e in self.allowed_emails \
                    or dom.endswith((".png", ".svg", ".jpg", ".webp")) or re.fullmatch(r"\d+(\.\d+)*", dom.split(".")[0]):
                continue
            self.flag(where, f"email address {m.group(0)}")
        for m in PHONE.finditer(t):
            self.flag(where, f"phone number {m.group(0)}")
        for m in LOCAL_PATH.finditer(t):
            self.flag(where, f"local path {m.group(0)}")
        if self.public_repo:
            for m in REPO_REF.finditer(t):
                if m.group(1).lower() not in (self.public_repo.lower(), CANONICAL_REPO):
                    self.wrong_repo.add(m.group(1))
                    self.flag(where, f"points at {m.group(1)}, but this repo is published as {self.public_repo}. "
                                     f"Run: sh tools/set-repo.sh {self.public_repo}")
        low = t.lower()
        for w in self.words:
            if w in low:
                self.flag(where, f"private word from your list: '{w}'")

    def blob(self, data, where):
        name = where.split("!")[-1].split(":")[-1]
        if BAD_FILE.search(name):
            self.flag(where, "this kind of file holds secrets and must not be committed")
            return
        if any(where.endswith(s) for s in SKIP_SELF):
            return
        if data[:2] == b"PK":
            try:
                z = zipfile.ZipFile(io.BytesIO(data))
                for n in z.namelist():
                    if not n.endswith("/"):
                        self.blob(z.read(n), f"{where}!{n}")
                return
            except zipfile.BadZipFile:
                pass
        if b"\0" in data[:8000]:
            return
        self.text(data.decode("utf-8", "ignore"), where)

    def identity(self, email, where):
        if self.ci:
            return
        e = email.lower().strip("<> ")
        if e.endswith("@users.noreply.github.com") or e in self.allowed_emails:
            return
        self.flag(where, f"uses the git identity <{email.strip('<> ')}>, which would be public. "
                         "Run tools/setup-repo.sh (sets a GitHub no-reply identity), or allow it with "
                         "git config --add rankwatch.allowedEmail ADDRESS")

    def commit(self, sha, check_identity=True):
        info = git("show", "-s", "--format=%ae%n%ce%n%B", sha).split("\n", 2)
        if check_identity:
            self.identity(info[0], f"commit {sha[:7]} author")
            if info[1] != info[0]:
                self.identity(info[1], f"commit {sha[:7]} committer")
        if len(info) > 2:
            self.text(info[2], f"commit {sha[:7]} message")

    def objects(self, *revs, skip_published_identity=False):
        # Commits already on a remote were published by whoever made them (for example the
        # original repo you forked): their authors are not yours to fix, so only new commits are held to it.
        published = set(git("rev-list", "--remotes").split()) if skip_published_identity else set()
        lines = git("rev-list", "--objects", *revs).splitlines()
        for line in lines:
            sha, _, path = line.partition(" ")
            if not path:
                if git("cat-file", "-t", sha).strip() == "commit":
                    self.commit(sha, check_identity=sha not in published)
                continue
            if git("cat-file", "-t", sha).strip() == "blob":
                self.blob(git("cat-file", "-p", sha, binary=True), f"{path} (in {sha[:7]})")


def main(argv):
    ci = "--ci" in argv
    argv = [a for a in argv if a != "--ci"]
    c = Checker(ci)
    if not argv:
        for p in git("ls-files", "-z").split("\0"):
            if p and Path(p).is_file():
                c.blob(Path(p).read_bytes(), p)
    elif argv[0] == "--staged":
        c.identity(git("var", "GIT_AUTHOR_IDENT").rsplit(">", 1)[0].split("<")[-1], "your next commit's author")
        c.identity(git("var", "GIT_COMMITTER_IDENT").rsplit(">", 1)[0].split("<")[-1], "your next commit's committer")
        for p in git("diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR").split("\0"):
            if p:
                c.blob(git("show", f":{p}", binary=True), p)
    elif argv[0] == "--push":
        remote = argv[1] if len(argv) > 1 else "origin"
        for line in sys.stdin.read().splitlines():
            parts = line.split()
            if len(parts) != 4 or set(parts[1]) == {"0"}:
                continue   # deleting a branch sends nothing
            local, remote_sha = parts[1], parts[3]
            base = [f"^{remote_sha}"] if set(remote_sha) != {"0"} and git("cat-file", "-t", remote_sha).strip() else [f"--not", f"--remotes={remote}"]
            c.objects(local, *base)
    elif argv[0] == "--range" and len(argv) > 1:
        rng = argv[1]
        if re.match(r"^0+\.\.", rng) or rng.startswith(".."):
            c.objects(rng.split("..")[-1])   # a new branch: everything in it
        else:
            c.objects(rng)
    elif argv[0] == "--history":
        c.objects("--all", skip_published_identity=True)
    else:
        print(__doc__)
        return 2
    if c.problems:
        seen = []
        for p in c.problems:
            if p not in seen:
                seen.append(p)
        print("Not safe to share. Fix these first:", file=sys.stderr)
        for p in seen[:60]:
            print("  - " + p, file=sys.stderr)
        if len(seen) > 60:
            print(f"  … and {len(seen) - 60} more", file=sys.stderr)
        return 1
    print("check-public: no keys, private data or personal git identity found" + (" (CI checks only)" if ci else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
