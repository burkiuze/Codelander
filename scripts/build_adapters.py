#!/usr/bin/env python3
"""Generate rules for other agents from skills/codelander/SKILL.md.

    python3 scripts/build_adapters.py          # write adapters/
    python3 scripts/build_adapters.py --check  # exit 1 if adapters/ is stale

SKILL.md is the single source of truth. Outputs:
  adapters/AGENTS.md               Codex, Aider, Jules, Amp, any AGENTS.md reader
  adapters/cursor/codelander.mdc   Cursor project rule
  adapters/portable/SKILL.md       Skill without plugin extras (claude.ai, Claude Desktop)
"""

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "codelander", "SKILL.md")

Q_BLOCK = re.compile(
    r"- Keep noisy output out of context\. Run tests and builds through the quiet runner.*?\n"
    r"  `python3 \{\{SKILL_DIR\}\}/scripts/q\.py -- <command>`\n"
    r"  Otherwise pipe: (?P<pipe>.*?)\n",
    re.DOTALL,
)
HOOK_NOTE = (" If these rules are already in context from the session hook, follow them; don't reload this skill."
             " `{{SKILL_DIR}}` below means this skill's base directory.")
SLASH = re.compile(r", or `/codelander:ultra`, `/codelander:full`, `/codelander:off`")


PLUGIN_ONLY = re.compile(r"<!-- plugin-only:start -->.*?<!-- plugin-only:end -->\n\n?", re.DOTALL)


def portable_body(text):
    text, k = PLUGIN_ONLY.subn("", text)
    if k < 1:
        sys.exit("build_adapters: no plugin-only block found in SKILL.md")
    out, n = Q_BLOCK.subn(lambda m: "- Keep noisy output out of context: " + m.group("pipe") + "\n", text)
    if n != 1:
        sys.exit("build_adapters: quiet-runner block not found in SKILL.md; update Q_BLOCK")
    if HOOK_NOTE not in out:
        sys.exit("build_adapters: session-hook note not found in SKILL.md; update HOOK_NOTE")
    out = out.replace(HOOK_NOTE, "")
    out = SLASH.sub("", out)
    out = out.replace("If a Codelander hook blocks an action", "If a hook or permission rule blocks an action")
    return out


def split_frontmatter(text):
    m = re.match(r"\A---\n(.*?)\n---\n(.*)\Z", text, re.DOTALL)
    if not m:
        sys.exit("build_adapters: SKILL.md has no frontmatter")
    return m.group(1), m.group(2).lstrip()


def opencode_bundle():
    """One self-contained plugin file: OpenCode loads every file in plugins/ and calls every export."""
    here = os.path.join(ROOT, "adapters", "opencode")
    with open(os.path.join(here, "lib.js"), encoding="utf-8") as fh:
        lib = fh.read()
    with open(os.path.join(here, "codelander.js"), encoding="utf-8") as fh:
        plugin = fh.read()
    lib_imports = [l for l in lib.splitlines() if l.startswith("import ")]
    lib_body = "\n".join(l for l in lib.splitlines() if not l.startswith("import ") and not l.startswith("//"))
    lib_body = re.sub(r"^export (const|function) ", r"\1 ", lib_body, flags=re.MULTILINE)
    head, rest = plugin.split("\nimport ", 1)
    plugin_imports = ["import " + l for l in ("import " + rest).split("\nexport const Codelander", 1)[0][7:].split("\nimport ")]
    plugin_imports = [l.strip() for l in plugin_imports if "./lib.js" not in l and l.strip()]
    body = "export const Codelander" + plugin.split("export const Codelander", 1)[1]
    names = {}
    for line in lib_imports + plugin_imports:
        m = re.match(r'import \{ (.+) \} from "(.+)"', line)
        names.setdefault(m.group(2), set()).update(x.strip() for x in m.group(1).split(","))
    imports = "\n".join('import { %s } from "%s"' % (", ".join(sorted(v)), k) for k, v in sorted(names.items()))
    banner = "// Generated from adapters/opencode/{codelander,lib}.js by scripts/build_adapters.py. Do not edit.\n"
    return banner + head.rstrip() + "\n\n" + imports + "\n" + lib_body.rstrip() + "\n\n" + body


def outputs():
    with open(SKILL, encoding="utf-8") as fh:
        front, body = split_frontmatter(fh.read())
    body = portable_body(body)
    desc = re.search(r"^description:\s*(.+)$", front, re.MULTILINE).group(1).strip()
    banner = "<!-- Generated from skills/codelander/SKILL.md by scripts/build_adapters.py. Do not edit. -->\n\n"
    with open(os.path.join(os.path.dirname(SKILL), "project-rules.md"), encoding="utf-8") as rules:
        native = "<!-- Generated from skills/codelander/project-rules.md -->\n\n" + rules.read()
    return {
        os.path.join("adapters", "codex", "AGENTS.md"): native,
        os.path.join("adapters", "AGENTS.md"): banner + body,
        os.path.join("adapters", "cursor", "codelander.mdc"): (
            "---\ndescription: %s\nalwaysApply: true\n---\n\n" % "Codelander project workflow and verification" + native
        ),
        os.path.join("adapters", "portable", "SKILL.md"): "---\n%s\n---\n\n" % front + body,
        os.path.join("adapters", "opencode", "dist", "codelander.js"): opencode_bundle(),
    }


def main():
    check = "--check" in sys.argv
    stale = []
    for rel, content in outputs().items():
        path = os.path.join(ROOT, rel)
        current = open(path, encoding="utf-8").read() if os.path.exists(path) else None
        if current != content:
            stale.append(rel)
            if not check:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(content)
    if check and stale:
        print("stale adapters: " + ", ".join(stale) + " (run scripts/build_adapters.py)")
        return 1
    if not check:
        print("wrote " + ", ".join(stale) if stale else "adapters up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
