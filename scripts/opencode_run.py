"""`codelander oc ...`: headless `opencode run` with the Codelander proof gate.

In the OpenCode TUI the plugin sends the agent back by itself when a session
ends with unverified edits. `opencode run` exits as soon as the session goes
idle, so here the plugin only leaves the nudge in a state file, and this
wrapper continues the same session with it (the plugin caps the number of
nudges, default 3).

    codelander oc -m opencode/glm-5.3-flash-free "fix the failing invoice test"

All arguments go to `opencode run`. Text replies are printed; pass
--format json to get OpenCode's raw events instead.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

MAX_ROUNDS = 6


def state_dir():
    return os.environ.get("CODELANDER_OC_STATE") or os.path.join(tempfile.gettempdir(), "codelander-oc")


def split_args(args):
    """(opencode run args without --format, raw_json_wanted, model args)."""
    out, raw, model = [], False, []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--format" and i + 1 < len(args):
            raw = args[i + 1] == "json"
            i += 2
            continue
        if a.startswith("--format="):
            raw = a.split("=", 1)[1] == "json"
            i += 1
            continue
        if a in ("-m", "--model") and i + 1 < len(args):
            model = [a, args[i + 1]]
        out.append(a)
        i += 1
    return out, raw, model


def run_once(cmd, env, raw, stdin=None):
    session = None
    p = subprocess.Popen(cmd, stdin=stdin, stdout=subprocess.PIPE, env=env, text=True)
    for line in p.stdout:
        if raw:
            sys.stdout.write(line)
        try:
            ev = json.loads(line)
        except ValueError:
            if not raw:
                sys.stdout.write(line)
            continue
        session = session or ev.get("sessionID")
        part = ev.get("part") or {}
        if not raw and ev.get("type") == "text" and part.get("text"):
            sys.stdout.write(part["text"].rstrip() + "\n")
    sys.stdout.flush()
    return p.wait(), session


def pending(session):
    try:
        with open(os.path.join(state_dir(), session + ".json")) as fh:
            return json.load(fh).get("pending")
    except (OSError, ValueError):
        return None


def clear(session):
    try:
        os.remove(os.path.join(state_dir(), session + ".json"))
    except OSError:
        pass


def main(args, opencode=None):
    opencode = opencode or os.environ.get("CODELANDER_OPENCODE_BIN") or shutil.which("opencode")
    if not opencode:
        print("codelander oc: opencode not found (npm i -g opencode-ai)", file=sys.stderr)
        return 127
    rest, raw, model = split_args(list(args))
    env = dict(os.environ, CODELANDER_OC_HEADLESS="1", CODELANDER_OC_STATE=state_dir())
    code, session = run_once([opencode, "run", "--format", "json"] + rest, env, raw)
    rounds = 1
    while session and rounds < MAX_ROUNDS:
        text = pending(session)
        if not text:
            break
        clear(session)
        if not raw:
            sys.stdout.write("\n[codelander] proof gate: sending the agent back to verify\n")
        # stdin closed: `opencode run` would wait for a non-terminal stdin to end
        code, _ = run_once([opencode, "run", "--format", "json", "-s", session] + model + [text], env, raw,
                           stdin=subprocess.DEVNULL)
        rounds += 1
    if session:
        clear(session)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
