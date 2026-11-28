#!/usr/bin/env python3
"""Codelander session start: loads the Codelander rules into context.

Runs on startup, resume, clear and compact, so the rules survive /clear and
context compaction. Reads skills/codelander/SKILL.md (the single source of
truth), strips the frontmatter and fills in the skill directory.

  Style mode: CODELANDER_MODE=full|ultra|off, else `codelander mode ...` (default full).
  With style off, only the memory section is loaded (if memory is on).
  A file named .codelander-off in the project root disables injection there.
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import codelander_lib as lib  # noqa: E402

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT_DIR, "skills", "codelander", "scripts"))
import mem  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_DIR = os.path.join(ROOT, "skills", "codelander")
MAX_CHARS = 9800  # Claude Code caps additionalContext at 10,000 characters.


def memory_text(cwd):
    """Build or refresh this project's memory and describe it. Returns ''
    when memory is off or the directory is not a project."""
    if not lib.power_on("memory"):
        return ""
    memory = mem.Memory(cwd=cwd)
    if mem.too_broad(memory.root):
        return ""
    memory.refresh(budget_s=8)
    return memory.summary() + "\nMemory folder: " + memory.dir


def rules_text(mode, memory=""):
    if os.environ.get("CODELANDER_PROFILE") in ("lean", "opus"):
        with open(os.path.join(SKILL_DIR, "lean.md"), encoding="utf-8") as fh:
            rules = fh.read().strip()
        if mode == "ultra":
            rules += "\nOnly tool calls and the final report."
        if memory:
            import shlex
            reader = shlex.quote(os.path.join(SKILL_DIR, "scripts", "mem.py"))
            rules += "\nSymbol reader: python3 %s slice <file> <symbol>\n%s" % (reader, memory)
        if os.environ.get("CODELANDER_BENCH_MARK_PROFILE") == "1" and os.environ.get("CODELANDER_HOME"):
            marker_dir = os.environ["CODELANDER_HOME"]
            os.makedirs(marker_dir, exist_ok=True)
            with open(os.path.join(marker_dir, "opus-active"), "w") as marker:
                marker.write("1")
        return rules[:MAX_CHARS]
    with open(os.path.join(SKILL_DIR, "SKILL.md"), "r", encoding="utf-8") as fh:
        text = fh.read()
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.DOTALL).strip()
    if not memory:
        text = re.sub(r"<!-- plugin-only:start -->.*?<!-- plugin-only:end -->\n*", "", text, flags=re.DOTALL)
    text = re.sub(r"<!-- plugin-only:(start|end) -->\n", "", text)
    text = text.replace(" `{{SKILL_DIR}}` below means this skill's base directory.", "")
    text = text.replace("{{SKILL_DIR}}", SKILL_DIR)
    header = "Codelander plugin is active for this session. Current mode: %s." % mode
    if mode == "ultra":
        header += " In ultra mode responses contain no prose: only tool calls and the report block."
    out = header + "\n\n" + text
    if memory:
        out += "\n\n## This project\n\n" + memory
    return out[:MAX_CHARS]


def main():
    payload = lib.read_input()
    cwd = payload.get("cwd") or os.getcwd()
    if payload.get("source") != "resume":
        lib.reset_readcache(payload.get("session_id"))
    if lib.project_disabled(cwd):
        return
    mode = lib.style_mode()
    try:
        memory = memory_text(cwd)
    except Exception:
        memory = ""
    if mode == "off":
        if memory:
            lib.emit({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": memory_only(memory)}})
        return
    lib.emit({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": rules_text(mode, memory)}})


def memory_only(memory):
    with open(os.path.join(SKILL_DIR, "SKILL.md"), "r", encoding="utf-8") as fh:
        text = fh.read()
    m = re.search(r"<!-- plugin-only:start -->\n(.*?)<!-- plugin-only:end -->", text, re.DOTALL)
    section = (m.group(1) if m else "").replace("{{SKILL_DIR}}", SKILL_DIR).strip()
    return (section + "\n\n## This project\n\n" + memory)[:MAX_CHARS]


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        sys.exit(0)
