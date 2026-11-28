#!/usr/bin/env python3
"""Codelander proof gate: Stop hook.

When the agent tries to finish a turn in which it changed code, the gate
checks the transcript and sends it back to work if:

  * no check (tests, build, type-check, lint, or the command it cites) ran
    after its last code edit;
  * its report cites a VERIFIED command that never ran, or ran only before
    the last edit;
  * the last check failed but the report doesn't admit it.

An honest report (NOT VERIFIED / PARTIAL / BLOCKED) always passes. The gate
fires at most once per stop (stop_hook_active), so it can't loop.

Disable with CODELANDER_GATE=off.
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import codelander_lib as lib  # noqa: E402

EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
HONEST_RE = re.compile(r"\b(NOT VERIFIED|PARTIAL|BLOCKED)\s*:", re.IGNORECASE)
ADMITS_FAILURE_RE = re.compile(
    r"\b(fail(s|ed|ing|ure)?|error(s)?|broken|still red|not passing|does(n't| not) pass|regress)", re.IGNORECASE
)
VERIFIED_LINE_RE = re.compile(r"^\s*\**VERIFIED\**\s*:\s*(.+)$", re.MULTILINE)
ARROW_RE = re.compile(r"\s(→|->|=>|⇒)\s|\s(→|->|=>)$")


def load_entries(path):
    entries = []
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    entries.append(json.loads(line))
                except ValueError:
                    continue
    except Exception:
        return []
    return entries


def blocks(entry):
    msg = entry.get("message") or {}
    content = msg.get("content")
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    if isinstance(content, list):
        return [b for b in content if isinstance(b, dict)]
    return []


def is_human_prompt(entry):
    if entry.get("type") != "user" or entry.get("isMeta") or entry.get("isCompactSummary"):
        return False
    bl = blocks(entry)
    if not bl or any(b.get("type") == "tool_result" for b in bl):
        return False
    return any(b.get("type") == "text" and (b.get("text") or "").strip() for b in bl)


def current_turn(entries):
    start = 0
    for i, e in enumerate(entries):
        if is_human_prompt(e):
            start = i + 1
    return entries[start:]


def scan(turn):
    """Return (events, results, last_text). events: ordered list of
    ('edit', path) and ('bash', command, tool_use_id)."""
    events, results, last_text = [], {}, ""
    for e in turn:
        for b in blocks(e):
            t = b.get("type")
            if e.get("type") == "assistant" and t == "tool_use":
                name, inp = b.get("name"), b.get("input") or {}
                if name in EDIT_TOOLS:
                    events.append(("edit", inp.get("file_path") or inp.get("notebook_path") or ""))
                elif name == "Bash":
                    events.append(("bash", inp.get("command") or "", b.get("id")))
            elif e.get("type") == "assistant" and t == "text" and (b.get("text") or "").strip():
                last_text = b.get("text")
            elif t == "tool_result":
                results[b.get("tool_use_id")] = b.get("is_error")
    return events, results, last_text


def norm(cmd):
    return re.sub(r"\s+", " ", (cmd or "").replace("`", "")).strip()


def cited_commands(message):
    m = None
    for m in VERIFIED_LINE_RE.finditer(message or ""):
        pass
    if not m:
        return []
    line = m.group(1)
    arrow = ARROW_RE.search(line)
    cmd = line[: arrow.start()] if arrow else line
    parts = re.split(r"\s*(?:&&|;|,(?=\s))\s*", norm(cmd))
    return [p for p in parts if len(p) >= 2]


def ran(cited, command):
    a, b = norm(cited), norm(lib.unwrap(command))
    return bool(a) and (a in b or (len(b) >= 4 and b in a))


def block(reason):
    lib.emit({"decision": "block", "reason": "Codelander proof gate: " + reason})
    sys.exit(0)


def main():
    if not lib.power_on("gate"):
        return
    payload = lib.read_input()
    if lib.project_disabled(payload.get("cwd")):
        return
    if payload.get("stop_hook_active"):
        return
    entries = load_entries(payload.get("transcript_path") or "")
    if not entries:
        return
    events, results, last_text = scan(current_turn(entries))
    message = payload.get("last_assistant_message") or last_text or ""

    edit_idx = [i for i, ev in enumerate(events) if ev[0] == "edit" and lib.is_code_path(ev[1])]
    if not edit_idx:
        return
    if HONEST_RE.search(message):
        return

    last_edit = edit_idx[-1]
    edited = sorted({events[i][1] for i in edit_idx})
    after = [ev for ev in events[last_edit + 1 :] if ev[0] == "bash"]
    before = [ev for ev in events[:last_edit] if ev[0] == "bash"]

    cited = cited_commands(message)
    if cited:
        missing = [c for c in cited if not any(ran(c, ev[1]) for ev in after)]
        if missing:
            stale = [c for c in missing if any(ran(c, ev[1]) for ev in before)]
            if stale:
                block("`%s` ran before your last edit, not after. Re-run it, then report." % stale[0])
            block("your report cites `%s` as VERIFIED, but that command never ran. Run it, or say NOT VERIFIED." % missing[0])
        checks = [ev for ev in after if any(ran(c, ev[1]) for c in cited)]
    else:
        checks = [ev for ev in after if lib.is_verification(ev[1])]
        if not checks:
            block(
                "you changed %s but ran no check after the last edit. Run the narrowest test/build/type-check "
                "that covers it, or end with NOT VERIFIED: <why>." % ", ".join(os.path.basename(p) for p in edited[:4])
            )

    last_check = checks[-1]
    if last_check[2] not in results:
        block("verification has no recorded tool result. Re-run the check before reporting success.")
    if results.get(last_check[2]) is True and not ADMITS_FAILURE_RE.search(message):
        block("your last check (`%s`) failed. Fix it, or report PARTIAL with the failure." % norm(last_check[1])[:120])


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        sys.exit(0)
