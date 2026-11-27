import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOKS = os.path.join(ROOT, "hooks")
SCRIPTS = os.path.join(ROOT, "skills", "codelander", "scripts")


def clean_env(**extra):
    env = {k: v for k, v in os.environ.items() if not k.startswith("CODELANDER_")}
    env["CODELANDER_HOME"] = extra.pop("home", None) or tempfile.mkdtemp(prefix="cl-home-")
    env.update(extra)
    return env


def run_hook(script, payload, args=(), **env):
    p = subprocess.run(
        [sys.executable, os.path.join(HOOKS, script)] + list(args),
        input=json.dumps(payload), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=clean_env(**env),
    )
    out = p.stdout.strip()
    return p.returncode, (json.loads(out) if out else None)


def decision(result):
    code, out = result
    assert code == 0, "hooks must exit 0"
    if not out:
        return None
    if "hookSpecificOutput" in out:
        return out["hookSpecificOutput"].get("permissionDecision")
    return out.get("decision")
