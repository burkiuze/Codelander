"""Return a recoverable preview of verbose test output in the fixed-Opus profile."""
import os
import re
import shlex
import sys
import tempfile

import codelander_lib as lib

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "skills", "codelander", "scripts"))
import q


def is_test_run(command):
    try:
        words = shlex.split(command)
    except ValueError:
        return False
    if not words or re.search(r"[;&|<>\n]", command):
        return False
    exe = os.path.basename(words[0])
    return (exe in ("pytest", "jest", "vitest") or
            (exe in ("python", "python3") and words[1:3] in (["-m", "pytest"], ["-m", "unittest"])) or
            (exe in ("cargo", "go", "npm", "pnpm", "yarn", "bun") and words[1:2] == ["test"]))


def preview(text):
    if len(text) < 4096:
        return text
    lines = q.clean(text)
    # Keep source locations, assertions and the runner's final status.
    shown = "\n".join(q.reduce(lines, 22, 8))
    if len(shown) + 220 > len(text) * 0.65:
        return text
    with tempfile.NamedTemporaryFile(prefix="codelander-test-", suffix=".log", mode="wb", delete=False) as log:
        log.write(text.encode("utf-8"))
    return "Full test output: %s (read ranges for omitted details)\n%s" % (log.name, shown)


def compact(payload):
    if payload.get("tool_name") != "Bash" or not is_test_run(payload.get("tool_input", {}).get("command", "")):
        return None
    data = payload.get("tool_response")
    if not isinstance(data, dict) or data.get("isImage") or data.get("interrupted") or data.get("backgroundTaskId"):
        return None
    if not all(isinstance(data.get(k), str) for k in ("stdout", "stderr")):
        return None
    result = dict(data)
    for key in ("stdout", "stderr"):
        result[key] = preview(data[key])
    if result != data:
        return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": result}}


def main():
    if os.environ.get("CODELANDER_PROFILE") != "opus":
        return
    payload = lib.read_input()
    if not lib.project_disabled(payload.get("cwd")):
        result = compact(payload)
        if result:
            lib.emit(result)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, AttributeError):
        pass
