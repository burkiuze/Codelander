#!/usr/bin/env python3
"""Codelander guard: PreToolUse hook for Bash, Write, Edit and MultiEdit.

Blocks catastrophic commands, asks before destructive ones, and stops the
agent from faking green tests (adding skip/only markers or deleting
assertions) or writing secrets into files.

Disable entirely with CODELANDER_GUARD=off.
Allow test skips for one session with CODELANDER_ALLOW_TEST_SKIP=1.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import codelander_lib as lib  # noqa: E402

FOOTER = " Don't work around this with another command or a script; if it's truly needed, ask the user."


def decide(decision, reason):
    lib.emit(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": decision,
                "permissionDecisionReason": "Codelander: " + reason,
            }
        }
    )
    sys.exit(0)


def read_file(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except Exception:
        return ""


def edits_of(tool_name, tool_input):
    """Yield (old_text, new_text) pairs for a file-changing tool call."""
    if tool_name == "Write":
        yield read_file(tool_input.get("file_path", "")), tool_input.get("content", "") or ""
    elif tool_name == "Edit":
        yield tool_input.get("old_string", "") or "", tool_input.get("new_string", "") or ""
    elif tool_name == "MultiEdit":
        for e in tool_input.get("edits", []) or []:
            yield e.get("old_string", "") or "", e.get("new_string", "") or ""


def check_file_change(tool_name, tool_input):
    path = tool_input.get("file_path", "") or ""
    pairs = list(edits_of(tool_name, tool_input))
    new_text = "\n".join(n for _, n in pairs)
    old_text = "\n".join(o for o, _ in pairs)

    if lib.contains_secret(new_text) and not lib.contains_secret(old_text) and not lib.is_env_file(path):
        decide("deny", "this change writes what looks like a real credential into %s. Read it from an environment variable instead." % path)

    if not lib.is_test_path(path):
        return

    if os.environ.get("CODELANDER_ALLOW_TEST_SKIP") != "1":
        added_skips = lib.count_skips(new_text) - lib.count_skips(old_text)
        if added_skips > 0:
            decide(
                "deny",
                "adding skip/only/xfail markers to %s hides failures instead of fixing them. "
                "Fix the code, or report the test as wrong in your final message." % path + FOOTER,
            )

    old_asserts = lib.count_asserts(old_text)
    new_asserts = lib.count_asserts(new_text)
    if old_asserts > 0 and new_asserts < old_asserts:
        decide(
            "ask",
            "this edit removes %d assertion(s) from %s. Weakening tests to get green is a fake pass. "
            "Approve only if the assertions are genuinely wrong." % (old_asserts - new_asserts, path),
        )


def main():
    if not lib.power_on("guard"):
        return
    payload = lib.read_input()
    if lib.project_disabled(payload.get("cwd")):
        return
    tool_name = payload.get("tool_name", "")
    tool_input = payload.get("tool_input", {}) or {}
    cwd = payload.get("cwd") or os.getcwd()

    if tool_name == "Bash":
        decision, why = lib.analyze_bash(tool_input.get("command", ""), cwd)
        if decision == "deny":
            decide("deny", "blocked: %s." % why + FOOTER)
        if decision == "ask":
            decide("ask", "%s. This needs explicit approval from the user." % why)
    elif tool_name in ("Write", "Edit", "MultiEdit"):
        check_file_change(tool_name, tool_input)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        # Fail open: a broken guard must never break the user's session.
        sys.exit(0)
