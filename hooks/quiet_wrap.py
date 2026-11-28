#!/usr/bin/env python3
"""Codelander quiet wrap: PreToolUse hook on Bash.

Claude Code lets a PostToolUse hook shrink a successful command's output, but
a failed command (non-zero exit) goes through PostToolUseFailure, which
cannot change what the model sees. Failing test runs and builds are exactly
the noisiest output. So, for known test, build, lint and install commands,
this hook rewrites the command to run through the quiet runner:

    pytest -q   ->   python3 .../q.py --log -- bash -c 'pytest -q'

The runner keeps the exit code, failure and error lines with context and the
summary tail, and saves the full output to a private log whose path it
prints. The rewrite never grants permission: Claude Code's normal permission
check and the Codelander guard still decide.

On in the lean profile (CODELANDER_PROFILE=lean). Elsewhere set
CODELANDER_WRAP=on. CODELANDER_WRAP=off always wins.
"""

import os
import re
import shlex
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import codelander_lib as lib  # noqa: E402

Q = os.path.join(os.path.dirname(HERE), "skills", "codelander", "scripts", "q.py")

RUNNER_RE = re.compile(
    r"""^(
        (pytest|py\.test|tox|nox|jest|vitest|mocha|rspec|phpunit|ctest|tsc|mypy|pyright|ruff|flake8|pylint|eslint)\b
      | python[0-9.]*\s+(-\w+\s+)*-m\s+(pytest|unittest|mypy|ruff|pip\s+install|compileall)\b
      | (npm|pnpm|yarn|bun)\s+(test|install|ci|i|add|run\s+(test|tests|build|lint|typecheck|type-check|check|ci))\b
      | npx\s+(tsc|jest|vitest|eslint|mocha)\b
      | go\s+(test|build|vet)\b
      | cargo\s+(test|build|check|clippy|nextest)\b
      | (mvn|mvnw|\./mvnw|gradle|gradlew|\./gradlew)\s
      | dotnet\s+(test|build|restore)\b
      | make(\s|$)
      | pip[0-9.]*\s+install\b | uv\s+(sync|pip\s+install|run\s+pytest)\b | poetry\s+(install|run\s+pytest)\b
      | bundle\s+(install|exec\s+(rspec|rake))\b
    )""",
    re.VERBOSE,
)
CD_PREFIX_RE = re.compile(r"^cd\s+[^;&|<>`$()]+?\s*&&\s*")
ENV_PREFIX_RE = re.compile(r"^(\w+=[^\s;&|<>`$()]*\s+)+")
UNSAFE_RE = re.compile(r"[;|<>`\n]|&&|&\s*$|\$\(")


def enabled():
    env = os.environ.get("CODELANDER_WRAP", "").strip().lower()
    if env:
        return env not in lib.OFF_VALUES
    return os.environ.get("CODELANDER_PROFILE") in ("lean", "opus")


def should_wrap(command):
    cmd = (command or "").strip()
    if not cmd or "q.py" in cmd or len(cmd) > 2000:
        return False
    body = CD_PREFIX_RE.sub("", cmd, count=1)
    body = ENV_PREFIX_RE.sub("", body, count=1)
    if UNSAFE_RE.search(body):
        return False
    return bool(RUNNER_RE.match(body))


def wrapped(command):
    return "python3 %s --log -- bash -c %s" % (shlex.quote(Q), shlex.quote(command.strip()))


def decide(payload):
    if payload.get("tool_name") != "Bash":
        return None
    inp = dict(payload.get("tool_input") or {})
    if inp.get("run_in_background") or not should_wrap(inp.get("command")):
        return None
    inp["command"] = wrapped(inp["command"])
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": inp}}


def main():
    if not enabled() or not lib.power_on("compact"):
        return
    payload = lib.read_input()
    if lib.project_disabled(payload.get("cwd")):
        return
    out = decide(payload)
    if out:
        lib.emit(out)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit(0)
