#!/usr/bin/env python3
"""Codelander Memory hooks.

  memory.py read   PreToolUse on Read. The first time in a session the agent
                   tries to read a large, already-mapped, unchanged file whole,
                   it gets the file's map instead and is asked to read just the
                   range it needs. Repeating the same Read goes through.
                   Before that, the read cache: re-reading the same range of
                   a file that has not changed since this session read it is
                   answered with a one-line note instead of the content (it is
                   already in context). Repeating the exact Read goes through.
  memory.py post   PostToolUse on Read/Edit/Write/MultiEdit. Keeps the map of
                   that file current, so notes are flagged stale when code moves,
                   and records what the read cache has seen.

  CODELANDER_MEMORY=off           disable memory entirely
  CODELANDER_READ_GATE=off        keep the map, never gate reads
  CODELANDER_READ_GATE_LINES=N    gate files with at least N lines (default 300)
  CODELANDER_READ_CACHE=off       never skip repeated reads
"""

import hashlib

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "skills", "codelander", "scripts"))

import codelander_lib as lib  # noqa: E402
import mem  # noqa: E402


def gate_lines():
    try:
        return max(50, int(os.environ.get("CODELANDER_READ_GATE_LINES", "300")))
    except ValueError:
        return 300


def session_state(memory, session_id):
    sid = re.sub(r"[^\w-]", "", session_id or "default")[:80] or "default"
    path = os.path.join(memory.dir, "sessions", sid + ".json")
    try:
        with open(path) as fh:
            return path, json.load(fh)
    except Exception:
        return path, {"gated": []}


def save_state(path, state):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(state, fh)


cache_path = lib.readcache_path


def cache_load(path):
    try:
        with open(path) as fh:
            data = json.load(fh)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def cache_key(inp, cwd):
    path = inp.get("file_path") or ""
    if not path:
        return None, None
    full = os.path.realpath(os.path.join(cwd or os.getcwd(), os.path.expanduser(path)))
    return full, "%s|%s|%s|%s" % (full, inp.get("offset") or "", inp.get("limit") or "", inp.get("pages") or "")


def digest(path):
    try:
        with open(path, "rb") as fh:
            return hashlib.sha1(fh.read()).hexdigest()
    except OSError:
        return None


def on_read_cache(payload):
    """Deny a repeat of an identical Read of an unchanged file, once."""
    if not lib.power_on("readcache"):
        return False
    path = cache_path(payload.get("session_id"))
    full, key = cache_key(payload.get("tool_input") or {}, payload.get("cwd"))
    if not path or not key:
        return False
    state = cache_load(path)
    seen = state.get(key)
    if not seen or seen.get("hash") != digest(full) or seen.get("skipped"):
        return False
    seen["skipped"] = True
    save_state(path, state)
    lib.emit({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": (
                "Codelander read cache: %s (same range) is unchanged since you read it earlier in this session; "
                "that content is already in your context above. If it is not (for example after compaction), "
                "repeat this exact Read and it will go through." % os.path.basename(full)
            ),
        }
    })
    return True


def record_read(payload):
    if not lib.power_on("readcache") or payload.get("tool_name") != "Read":
        return
    path = cache_path(payload.get("session_id"))
    full, key = cache_key(payload.get("tool_input") or {}, payload.get("cwd"))
    h = digest(full) if key else None
    if not path or not h:
        return
    state = cache_load(path)
    state[key] = {"hash": h}
    save_state(path, state)


def on_read(payload):
    if on_read_cache(payload):
        return
    if not lib.power_on("readgate"):
        return
    inp = payload.get("tool_input") or {}
    if inp.get("offset") or inp.get("limit") or inp.get("pages"):
        return
    memory = mem.Memory(cwd=payload.get("cwd"))
    if mem.too_broad(memory.root) or not memory.exists():
        return
    rel = memory.rel(inp.get("file_path", ""))
    if not rel:
        return
    entry = memory.fresh(rel)
    if not entry or entry["lines"] < gate_lines() or not entry["symbols"]:
        return
    state_path, state = session_state(memory, payload.get("session_id"))
    if rel in state["gated"]:
        return
    state["gated"].append(rel)
    save_state(state_path, state)
    lib.emit({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": (
                "Codelander memory: %s is %d lines and already mapped. Read only the range you need "
                "(Read with offset/limit). If you truly need the whole file, repeat this exact Read and it will go through.\n%s"
                % (rel, entry["lines"], memory.render_entry(rel, max_symbols=40))
            )[:4000],
        }
    })


def on_post(payload):
    record_read(payload)
    inp = payload.get("tool_input") or {}
    path = inp.get("file_path") or inp.get("notebook_path")
    if not path:
        return
    memory = mem.Memory(cwd=payload.get("cwd"))
    if mem.too_broad(memory.root) or not memory.exists():
        return
    rel = memory.rel(path)
    if rel and (payload.get("tool_name") != "Read" or not memory.fresh(rel)):
        memory.update_file(rel)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    payload = lib.read_input()
    if lib.project_disabled(payload.get("cwd")):
        return
    if not lib.power_on("memory"):
        if mode == "read":
            on_read_cache(payload)
        elif mode == "post":
            record_read(payload)
        return
    if mode == "read":
        on_read(payload)
    elif mode == "post":
        on_post(payload)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        sys.exit(0)
