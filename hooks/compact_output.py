#!/usr/bin/env python3
"""Codelander compact output: PostToolUse hook on Bash.

Every tool result stays in the context window and is re-sent on every later
turn, so one 40 KB build log is paid for again and again. This hook replaces
long, noisy Bash output with what an agent acts on, and keeps the original
byte for byte in a private log file whose path is shown, so nothing is lost:

  * test runs, builds, installs, linters, anything else: failure and error
    lines with context, plus the tail where runners print their summary;
  * searches and listings (rg, grep, find, ls -R, git log): the first lines
    and a count of the rest.

Output the agent asked to see verbatim (cat, sed -n, head, tail, git diff,
git show, ...) is never touched, nor is short output, images, interrupted or
background runs. The exit code is unchanged, so a failure stays a failure.

  CODELANDER_COMPACT=off           disable
  CODELANDER_COMPACT_BYTES=N       compact output longer than N bytes (default 4000)
"""

import os
import re
import shlex
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "skills", "codelander", "scripts"))

import codelander_lib as lib  # noqa: E402
import q  # noqa: E402

VERBATIM = {"cat", "sed", "head", "tail", "less", "more", "bat", "nl", "awk", "jq", "yq", "xxd", "od",
            "diff", "cut", "sort", "uniq", "wc", "column", "tr", "base64", "strings", "echo", "printf"}
VERBATIM_GIT = {"diff", "show", "blame", "cat-file"}
LISTING = {"rg", "grep", "egrep", "fgrep", "ag", "ack", "find", "fd", "ls", "tree", "locate", "du"}
LISTING_GIT = {"log", "grep", "ls-files", "status", "reflog", "branch", "tag"}
WRAPPERS = {"sudo", "env", "nice", "time", "timeout", "command", "nohup", "stdbuf", "xargs"}


def threshold():
    try:
        return max(1000, int(os.environ.get("CODELANDER_COMPACT_BYTES", "4000")))
    except ValueError:
        return 4000


def first_words(segment):
    try:
        words = shlex.split(segment)
    except ValueError:
        words = segment.split()
    while words and (words[0] in WRAPPERS or re.match(r"^\w+=", words[0]) or words[0].startswith("-")):
        words = words[1:]
    return words


def kind(command):
    """'verbatim', 'listing' or 'log' (everything else)."""
    kinds = []
    for seg in lib.split_segments(command or ""):
        words = first_words(seg.strip())
        if not words:
            continue
        exe = os.path.basename(words[0])
        sub = words[1] if len(words) > 1 else ""
        if exe in VERBATIM or (exe == "git" and sub in VERBATIM_GIT):
            kinds.append("verbatim")
        elif exe in LISTING or (exe == "git" and sub in LISTING_GIT):
            kinds.append("listing")
        else:
            kinds.append("log")
    for k in ("log", "listing", "verbatim"):
        if k in kinds:
            return k
    return "log"


def save_full(text):
    with tempfile.NamedTemporaryFile(prefix="codelander-out-", suffix=".log", mode="wb", delete=False) as log:
        log.write(text.encode("utf-8"))
    return log.name


def preview(text, how):
    if len(text.encode("utf-8")) < threshold():
        return text
    lines = q.clean(text)
    if how == "listing":
        head = 60
        if len(lines) <= head + 5:
            return text
        shown = lines[:head] + ["  … (%d more lines)" % (len(lines) - head)]
    else:
        shown = q.reduce(lines, 40, 15)
    body = "\n".join(shown)
    if len(body) + 200 > len(text) * 0.65:
        return text
    path = save_full(text)
    return "[codelander] %d lines compacted to %d. Full output: %s (Read a range if you need more)\n%s" % (
        len(lines), len(shown), path, body)


def compact(payload):
    if payload.get("tool_name") != "Bash":
        return None
    how = kind((payload.get("tool_input") or {}).get("command", ""))
    if how == "verbatim":
        return None
    data = payload.get("tool_response")
    if not isinstance(data, dict) or data.get("isImage") or data.get("interrupted") or data.get("backgroundTaskId"):
        return None
    if not all(isinstance(data.get(k), str) for k in ("stdout", "stderr")):
        return None
    result = dict(data)
    for key in ("stdout", "stderr"):
        result[key] = preview(data[key], how)
    if result != data:
        return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": result}}
    return None


def main():
    if not lib.power_on("compact"):
        return
    payload = lib.read_input()
    if lib.project_disabled(payload.get("cwd")):
        return
    result = compact(payload)
    if result:
        lib.emit(result)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit(0)
