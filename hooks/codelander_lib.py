"""Shared logic for Codelander hooks and the benchmark.

Stdlib only, Python 3.8+. Every hook fails open: if anything here raises,
the hook exits 0 and Claude Code carries on as if the hook were not installed.
"""

import json
import os
import re
import shlex
import sys

# ---------------------------------------------------------------------------
# Hook I/O
# ---------------------------------------------------------------------------


def read_input():
    """Read the hook's JSON payload from stdin. Returns {} on any problem."""
    try:
        data = sys.stdin.read()
        return json.loads(data) if data.strip() else {}
    except Exception:
        return {}


def project_disabled(cwd):
    directory = os.path.realpath(cwd or os.getcwd())
    while True:
        if os.path.isfile(os.path.join(directory, ".codelander-off")):
            return True
        parent = os.path.dirname(directory)
        if parent == directory or os.path.exists(os.path.join(directory, ".git")):
            return False
        directory = parent


def emit(obj):
    sys.stdout.write(json.dumps(obj))
    sys.stdout.write("\n")
    sys.stdout.flush()


OFF_VALUES = ("0", "off", "false", "no", "disable", "disabled")

# Each power can be switched with an env var (wins) or with
# `codelander off <power>`, which writes ~/.codelander/config.json.
POWERS = [
    ("style", "CODELANDER_MODE", "Say less: terse rules + report block, loaded at session start"),
    ("memory", "CODELANDER_MEMORY", "Read less: per-project map of files, symbols and notes"),
    ("readgate", "CODELANDER_READ_GATE", "Read gate: first whole-file read of a big mapped file gets the map instead"),
    ("guard", "CODELANDER_GUARD", "Guard: blocks catastrophic commands, asks before destructive ones, stops test tampering"),
    ("gate", "CODELANDER_GATE", "Proof gate: no 'done' without a check after the last edit"),
    ("compact", "CODELANDER_COMPACT", "Compact output: long noisy Bash output shrinks to what matters; full log kept"),
    ("readcache", "CODELANDER_READ_CACHE", "Read cache: re-reading an unchanged file range already in context is skipped"),
]
POWER_ENV = {name: env for name, env, _ in POWERS}


def env_off(name):
    return os.environ.get(name, "").strip().lower() in OFF_VALUES


def config_path():
    return os.path.join(os.path.expanduser(os.environ.get("CODELANDER_HOME") or "~/.codelander"), "config.json")


def readcache_path(session_id):
    sid = re.sub(r"[^\w-]", "", session_id or "")[:80]
    if not sid:
        return None
    return os.path.join(os.path.dirname(config_path()), "readcache", sid + ".json")


def reset_readcache(session_id):
    """Context was rebuilt (startup, /clear, compaction): earlier reads are gone."""
    path = readcache_path(session_id)
    if path:
        try:
            os.remove(path)
        except OSError:
            pass


def load_config():
    try:
        with open(config_path(), encoding="utf-8") as fh:
            data = json.load(fh)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_config(cfg):
    path = config_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, indent=2)


def power_on(name):
    env = os.environ.get(POWER_ENV.get(name, ""), "").strip().lower()
    if env:
        return env not in OFF_VALUES
    return load_config().get("powers", {}).get(name, True) is not False


def style_mode():
    env = os.environ.get("CODELANDER_MODE", "").strip().lower()
    mode = env or load_config().get("mode", "full")
    if mode in OFF_VALUES or not power_on("style") and not env:
        return "off"
    return mode if mode in ("full", "ultra") else "full"


# ---------------------------------------------------------------------------
# Test files, skip markers, assertions
# ---------------------------------------------------------------------------

TEST_PATH_RE = re.compile(
    r"""(
        (^|[/\\])(tests?|__tests__|spec|specs)[/\\]   # test directories
      | (^|[/\\])test_[^/\\]+\.py$                    # test_x.py
      | _test\.(py|go)$                               # x_test.py, x_test.go
      | \.(test|spec)\.(c|m)?[jt]sx?$                 # x.test.ts, x.spec.js
      | (Test|Tests|Spec)\.(java|kt|cs|swift|scala)$  # FooTest.java
      | _spec\.rb$                                    # x_spec.rb
    )""",
    re.VERBOSE,
)

# Markers that silently stop tests from running.
SKIP_MARKERS = [
    r"\b(it|test|describe|context|suite)\.(skip|todo)\s*\(",
    r"\b(it|test|describe|context|suite)\.only\s*\(",
    r"(?<![.\w])x(it|test|describe|context)\s*\(",
    r"(?<![.\w])f(it|describe)\s*\(",
    r"@pytest\.mark\.(skip|skipif|xfail)\b",
    r"\bpytest\.(skip|xfail)\s*\(",
    r"@unittest\.(skip|skipIf|skipUnless|expectedFailure)\b",
    r"\bself\.skipTest\s*\(",
    r"\bt\.Skip(f|Now)?\s*\(",
    r"#\[ignore\]",
    r"@(Disabled|Ignore)\b",
]
SKIP_RE = re.compile("|".join("(?:%s)" % p for p in SKIP_MARKERS))

ASSERT_RE = re.compile(
    r"""(
        \bassert(Equal|True|False|Raises|In|Is|IsNone|IsNotNone|AlmostEqual|Greater|Less|Count|Dict|List)?\w*\s*\(
      | ^\s*assert\s
      | \bexpect\s*\(
      | \bt\.(Error|Errorf|Fatal|Fatalf)\s*\(
      | \b(require|assert)\.\w+\s*\(
      | \bassert_eq!|\bassert_ne!|\bassert!
    )""",
    re.VERBOSE | re.MULTILINE,
)


def is_test_path(path):
    return bool(path) and bool(TEST_PATH_RE.search(path.replace("\\", "/")))


COMMENT_LINE_RE = re.compile(r"^\s*(//|#(?!\[)|/\*|\*|--|<!--)")


def strip_comments(text):
    """Drop whole-line comments, so commenting out an assertion counts as removing it."""
    return "\n".join(l for l in (text or "").split("\n") if not COMMENT_LINE_RE.match(l))


def count_skips(text):
    return len(SKIP_RE.findall(strip_comments(text)))


def count_asserts(text):
    return len(ASSERT_RE.findall(strip_comments(text)))


# ---------------------------------------------------------------------------
# Secrets
# ---------------------------------------------------------------------------

SECRET_VALUE_RE = re.compile(
    r"""(
        AKIA[0-9A-Z]{16}                                  # AWS access key id
      | -----BEGIN\ (RSA\ |EC\ |OPENSSH\ |DSA\ |)PRIVATE\ KEY-----
      | \bgh[pousr]_[A-Za-z0-9]{36,}\b                    # GitHub tokens
      | \bgithub_pat_[A-Za-z0-9_]{40,}\b
      | \bsk-(ant-|proj-)?[A-Za-z0-9_\-]{32,}\b           # OpenAI / Anthropic style
      | \bxox[abprs]-[A-Za-z0-9-]{10,}\b                  # Slack
      | \bAIza[0-9A-Za-z_\-]{35}\b                        # Google API key
    )""",
    re.VERBOSE,
)


def contains_secret(text):
    return bool(SECRET_VALUE_RE.search(text or ""))


def is_env_file(path):
    name = os.path.basename(path or "")
    return name == ".env" or (name.startswith(".env.") and not re.search(r"\.(example|sample|template|dist|defaults?)$", name))


# ---------------------------------------------------------------------------
# Shell command analysis
# ---------------------------------------------------------------------------

SEGMENT_SPLIT_RE = re.compile(r"\|\||&&|;|\||\n|&(?!>)")


def split_segments(command):
    return [s.strip() for s in SEGMENT_SPLIT_RE.split(command or "") if s.strip()]


def tokenize(segment):
    try:
        return shlex.split(segment, posix=True)
    except ValueError:
        return segment.split()


DANGEROUS_RM_TARGETS = {
    "/", "/*", "~", "~/", "~/*", "$HOME", "${HOME}", "$HOME/", "${HOME}/", "$HOME/*",
    "*", ".", "./", "./*", "..", "../", "../*", ".*",
}
SYSTEM_DIRS = (
    "/bin", "/boot", "/dev", "/etc", "/home", "/lib", "/lib64", "/opt", "/proc", "/root",
    "/sbin", "/srv", "/sys", "/usr", "/var", "/Users", "/System", "/Applications", "/Library",
)


def _strip_wrappers(tokens):
    """Drop sudo/env/nice/command prefixes so `sudo rm -rf /` is seen as rm."""
    wrappers = {"sudo", "doas", "command", "builtin", "nice", "nohup", "time", "exec"}
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t in wrappers:
            i += 1
            while i < len(tokens) and tokens[i].startswith("-"):
                i += 1
            continue
        if t == "env":
            i += 1
            while i < len(tokens) and ("=" in tokens[i] or tokens[i].startswith("-")):
                i += 1
            continue
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t):
            i += 1
            continue
        break
    return tokens[i:]


def analyze_rm(tokens, cwd=None):
    """Return ('deny'|'ask'|None, reason) for an rm invocation."""
    if not tokens or os.path.basename(tokens[0]) != "rm":
        return None, ""
    recursive = False
    targets = []
    end_of_opts = False
    for t in tokens[1:]:
        if not end_of_opts and t == "--":
            end_of_opts = True
            continue
        if not end_of_opts and t.startswith("--"):
            if t == "--recursive":
                recursive = True
            elif t == "--no-preserve-root":
                return "deny", "rm --no-preserve-root"
            continue
        if not end_of_opts and t.startswith("-") and len(t) > 1:
            if "r" in t or "R" in t:
                recursive = True
            continue
        targets.append(t)
    if not recursive:
        return None, ""
    for t in targets:
        norm = t.rstrip("/") or "/"
        if t in DANGEROUS_RM_TARGETS or norm in DANGEROUS_RM_TARGETS:
            return "deny", "recursive delete of %s" % t
        if norm in SYSTEM_DIRS or any(norm == d or norm.startswith(d + "/") and norm.count("/") <= 2 for d in SYSTEM_DIRS):
            return "deny", "recursive delete of system path %s" % t
        if re.match(r"^[A-Za-z]:[\\/]?$", t):
            return "deny", "recursive delete of drive root %s" % t
    for t in targets:
        if t.startswith("/") or t.startswith("~") or t.startswith("$HOME") or t.startswith("${HOME}"):
            path = os.path.expanduser(t.replace("${HOME}", "~").replace("$HOME", "~"))
            tmp_roots = ["/tmp", "/var/tmp", os.environ.get("TMPDIR", "/tmp").rstrip("/")]
            if any(path == r or path.startswith(r + "/") for r in tmp_roots if r):
                continue
            if cwd and (path == cwd or path.startswith(cwd.rstrip("/") + "/")):
                continue
            return "ask", "recursive delete outside the project: %s" % t
    return None, ""


ASK_PATTERNS = [
    (r"\bgit\s+push\b[^\n]*(\s--force(-with-lease)?\b|\s-f\b|\s\+[\w./-]+)", "force push"),
    (r"\bgit\s+reset\s+[^\n]*--hard\b", "git reset --hard discards work"),
    (r"\bgit\s+clean\s+-[a-zA-Z]*f", "git clean deletes untracked files"),
    (r"\bgit\s+(checkout|restore)\s+(--\s+)?\.(\s|$)", "discarding all local changes"),
    (r"\bgit\s+branch\s+-D\b", "force-deleting a branch"),
    (r"\bgit\s+stash\s+(drop|clear)\b", "dropping stashed work"),
    (r"\bgit\s+filter-(branch|repo)\b", "rewriting history"),
    (r"(?i)\bdrop\s+(table|database|schema)\b", "dropping data"),
    (r"(?i)\btruncate\s+(table\s+)?\w", "truncating data"),
    (r"(?i)\bdelete\s+from\s+\w+\s*(;|\"|'|$)", "DELETE without WHERE"),
    (r"\bterraform\s+(destroy|apply\b[^\n]*-auto-approve)", "infrastructure change"),
    (r"\bpulumi\s+(destroy|up\b[^\n]*--yes)", "infrastructure change"),
    (r"\bkubectl\s+(delete|drain)\b", "deleting cluster resources"),
    (r"\bhelm\s+(uninstall|delete)\b", "deleting a release"),
    (r"\bdocker\s+(system|volume|image)\s+prune\b|\bdocker\s+volume\s+rm\b", "deleting docker data"),
    (r"\b(npm|pnpm|yarn)\s+publish\b|\bcargo\s+publish\b|\btwine\s+upload\b|\bgem\s+push\b|\bgh\s+release\s+create\b", "publishing a release"),
    (r"\b(curl|wget)\b[^\n|]*\|\s*(sudo\s+)?(ba|z|da)?sh\b", "piping a download into a shell"),
    (r"\bchmod\s+(-R\s+)?777\b", "world-writable permissions"),
]
ASK_RES = [(re.compile(p), why) for p, why in ASK_PATTERNS]

DENY_PATTERNS = [
    (r"\bmkfs(\.\w+)?\b", "formatting a filesystem"),
    (r"\bdd\b[^\n]*\bof=/dev/(sd|hd|nvme|disk|mmcblk|xvd)", "writing raw to a disk device"),
    (r">\s*/dev/(sd|hd|nvme|disk|mmcblk|xvd)\w*", "overwriting a disk device"),
    (r":\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;\s*:", "fork bomb"),
    (r"\b(chmod|chown)\s+-R\s+\S+\s+/(\s|$)", "recursive permission change on /"),
]
DENY_RES = [(re.compile(p), why) for p, why in DENY_PATTERNS]

READER_CMDS = {"cat", "less", "more", "head", "tail", "bat", "nl", "strings", "xxd", "od", "base64", "type"}
CREDENTIAL_PATH_RE = re.compile(
    r"(\.aws/credentials|\.ssh/id_[A-Za-z0-9_]+$|\.netrc$|\.npmrc$|\.pypirc$|\.docker/config\.json$|\.kube/config$)"
)
ENV_DUMP_RE = re.compile(r"^\s*(printenv|env|set|export\s+-p)\s*$")
SECRET_ECHO_RE = re.compile(
    r"\b(echo|printf)\b[^\n]*\$\{?\w*(KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL)\w*\}?", re.IGNORECASE
)


def reads_secrets(segment, tokens):
    if ENV_DUMP_RE.match(segment) or SECRET_ECHO_RE.search(segment):
        return True
    if tokens and os.path.basename(tokens[0]) in READER_CMDS:
        for t in tokens[1:]:
            if t.startswith("-"):
                continue
            if is_env_file(t) or CREDENTIAL_PATH_RE.search(t):
                return True
    return False


def analyze_bash(command, cwd=None):
    """Classify a shell command. Returns (decision, reason) with decision in
    {'deny', 'ask', None}."""
    if not command or not command.strip():
        return None, ""
    for rx, why in DENY_RES:
        if rx.search(command):
            return "deny", why
    worst = (None, "")
    for seg in split_segments(command):
        tokens = _strip_wrappers(tokenize(seg))
        decision, why = analyze_rm(tokens, cwd)
        if decision == "deny":
            return decision, why
        if decision == "ask" and worst[0] is None:
            worst = (decision, why)
        if reads_secrets(seg, tokens):
            if worst[0] is None:
                worst = ("ask", "printing secrets into the transcript")
    if worst[0]:
        return worst
    for rx, why in ASK_RES:
        if rx.search(command):
            return "ask", why
    return None, ""


# ---------------------------------------------------------------------------
# Verification commands
# ---------------------------------------------------------------------------

VERIFY_RE = re.compile(
    r"""(
        \b(pytest|py\.test|nose2|tox|nox|jest|vitest|mocha|ava|karma|rspec|phpunit|ctest|bats)\b
      | \bunittest\b
      | \bplaywright\s+test\b | \bcypress\s+run\b
      | \bgo\s+(test|vet|build)\b
      | \bcargo\s+(test|check|build|clippy|nextest)\b
      | \bmvn\w*\s+([\w:-]+\s+)*(test|verify|package|compile)\b
      | \bgradlew?\s+([\w:-]+\s+)*(test|check|build)\b
      | \bdotnet\s+(test|build)\b
      | \b(rake|mix|swift|deno|zig)\s+(test|build|check)\b
      | \bbundle\s+exec\s+(rspec|rake)\b
      | \bxcodebuild\b[^\n]*\btest\b
      | \bmake(\s+-\S+)*(\s+(test|tests|check|build|all|lint|ci))?\s*($|[;&|])
      | \b(npm|pnpm|yarn|bun)\s+(run\s+)?(test|tests|build|lint|typecheck|type-check|check|tsc|ci|verify)\b
      | \bnpx\s+(tsc|jest|vitest|eslint|mocha|playwright)\b
      | \b(tsc|mypy|pyright|ruff|flake8|pylint|eslint|biome|shellcheck|golangci-lint|hadolint)\b
      | \bnode\s+--test\b
      | \bpython[0-9.]*\s+(-\w+\s+)*-m\s+(pytest|unittest|mypy|ruff|py_compile|compileall|doctest)\b
      | \bpython[0-9.]*\s+\S*test\S*\.py\b
    )""",
    re.VERBOSE,
)


WRAP_RE = re.compile(r"^python3 (?:'[^']*q\.py'|\S*q\.py) --log -- bash -c (?P<arg>.+)$", re.DOTALL)


def unwrap(command):
    """The command the agent wrote, if Codelander's quiet wrapper rewrote it."""
    m = WRAP_RE.match(command or "")
    if not m:
        return command
    try:
        parts = shlex.split(m.group("arg"))
    except ValueError:
        return command
    return parts[0] if len(parts) == 1 else command


def is_verification(command):
    command = unwrap(command)
    return bool(command) and bool(VERIFY_RE.search(command))


DOC_EXT = {".md", ".mdx", ".markdown", ".txt", ".rst", ".adoc", ".org"}


def is_code_path(path):
    if not path:
        return False
    ext = os.path.splitext(path)[1].lower()
    return ext not in DOC_EXT and os.path.basename(path) not in ("CHANGELOG", "LICENSE")
