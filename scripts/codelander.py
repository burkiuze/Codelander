#!/usr/bin/env python3
"""codelander: switch powers on and off, check your install, query memory.

    codelander lean [--model ID] [prompt]
                                    same model, smaller bill: start Claude Code on the model
                                    you pick (default claude-opus-5-5) with the lean profile
    codelander opus [prompt]        alias of lean on the default Opus model
    codelander status               which powers are on, and this project's memory
    codelander off <power|all>      turn a power off everywhere (on to undo)
    codelander mode full|ultra|off  default talking style for new sessions
    codelander auto on|off          default Claude Code model -> haiku (Codelander escalates to opus)
    codelander run "<task>" [--check CMD] [--ladder haiku,sonnet,opus]
                                    headless: cheapest model first, climb until the check passes
    codelander mem <args...>        same as mem.py (find, show, note, refresh, ...)
    codelander q -- <command>       run a command, print only failures, errors and the summary
    codelander oc [run args...]     headless `opencode run` with the Codelander proof gate
    codelander doctor               check python, plugin files and memory folder

Powers: style, memory, readgate, readcache, compact, guard, gate. An env var (CODELANDER_GUARD=off,
...) always wins over these settings. A file named .codelander-off in a
project root turns Codelander off for that project.
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hooks"))
sys.path.insert(0, os.path.join(ROOT, "skills", "codelander", "scripts"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import codelander_lib as lib  # noqa: E402
import mem  # noqa: E402

NAMES = [p[0] for p in lib.POWERS]


def version():
    import json

    with open(os.path.join(ROOT, ".claude-plugin", "plugin.json")) as fh:
        return json.load(fh)["version"]


def status():
    print("codelander %s" % version())
    for name, env, desc in lib.POWERS:
        on = lib.power_on(name)
        src = " (env %s)" % env if os.environ.get(env) else ""
        print("  %-9s %-3s  %s%s" % (name, "on" if on else "off", desc, src))
    print("  mode      %s" % lib.style_mode())
    memory = mem.Memory()
    if mem.too_broad(memory.root):
        print("memory: not in a project")
    elif memory.exists():
        print(memory.summary())
        print("Memory folder: " + memory.dir)
    else:
        print("memory: not built yet for %s (starts on the next session, or run: codelander mem refresh)" % memory.root)
    if os.path.exists(os.path.join(memory.root, ".codelander-off")):
        print("note: .codelander-off present; Codelander is off in this project")


def switch(state, target):
    targets = NAMES if target == "all" else [target]
    bad = [t for t in targets if t not in NAMES]
    if bad:
        sys.exit("unknown power: %s (choose from %s, all)" % (bad[0], ", ".join(NAMES)))
    cfg = lib.load_config()
    powers = cfg.setdefault("powers", {})
    for t in targets:
        powers[t] = state
    lib.save_config(cfg)
    print("%s: %s (new sessions; env vars still override)" % (", ".join(targets), "on" if state else "off"))


def claude_settings_path():
    return os.path.join(os.path.expanduser("~"), ".claude", "settings.json")


def auto(state, model="haiku"):
    """Set (or restore) the default model in ~/.claude/settings.json."""
    import json

    path = claude_settings_path()
    try:
        with open(path, encoding="utf-8") as fh:
            settings = json.load(fh)
    except FileNotFoundError:
        settings = {}
    except ValueError:
        sys.exit("can't parse %s; fix it or set the model by hand with /model" % path)
    cfg = lib.load_config()
    if state:
        if "auto_prev_model" not in cfg:
            cfg["auto_prev_model"] = settings.get("model")
        settings["model"] = model
        msg = "auto on: new Claude Code sessions start on %s; hard parts escalate to the codelander-expert subagent (opus)." % model
    else:
        prev = cfg.pop("auto_prev_model", None)
        if prev:
            settings["model"] = prev
        else:
            settings.pop("model", None)
        msg = "auto off: default model restored (%s)." % (prev or "Claude Code default")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(settings, fh, indent=2)
    lib.save_config(cfg)
    print(msg)


def doctor():
    ok = True

    def check(cond, good, bad):
        nonlocal ok
        print(("  ok    " + good) if cond else ("  FAIL  " + bad))
        ok = ok and cond

    check(sys.version_info >= (3, 8), "python %s" % sys.version.split()[0], "python 3.8+ required")
    for rel in ["hooks/hooks.json", "hooks/guard.py", "hooks/proof_gate.py", "hooks/session_start.py", "hooks/memory.py",
                "skills/codelander/SKILL.md", "skills/codelander/scripts/mem.py", "skills/codelander/scripts/q.py"]:
        check(os.path.exists(os.path.join(ROOT, rel)), rel, "missing " + rel)
    home = mem.memory_home()
    try:
        os.makedirs(home, exist_ok=True)
        probe = os.path.join(home, ".probe")
        open(probe, "w").close()
        os.remove(probe)
        check(True, "memory home writable: " + home, "")
    except OSError as exc:
        check(False, "", "memory home not writable: %s (%s)" % (home, exc))
    return 0 if ok else 1


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__.strip())
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "status":
        status()
    elif cmd in ("on", "off") and len(rest) == 1:
        switch(cmd == "on", rest[0])
    elif cmd == "mode" and len(rest) == 1 and rest[0] in ("full", "ultra", "off"):
        cfg = lib.load_config()
        cfg["mode"] = rest[0]
        lib.save_config(cfg)
        print("mode: %s (new sessions; in a running session say 'codelander %s')" % (rest[0], rest[0]))
    elif cmd == "auto" and rest[:1] in (["on"], ["off"]):
        auto(rest[0] == "on", rest[1] if len(rest) > 1 else "haiku")
    elif cmd in ("lean", "opus"):
        from opus_profile import launch
        return launch(rest, ROOT)
    elif cmd == "run":
        import ladder

        return ladder.main(rest)
    elif cmd == "mem":
        return mem.main(rest)
    elif cmd == "oc":
        import opencode_run

        return opencode_run.main(rest)
    elif cmd == "q":
        sys.path.insert(0, os.path.join(ROOT, "skills", "codelander", "scripts"))
        import q

        return q.main(rest)
    elif cmd == "doctor":
        return doctor()
    elif cmd == "version":
        print(version())
    else:
        print(__doc__.strip())
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
