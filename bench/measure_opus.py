"""Replay the released profile hooks locally. Report payload bytes and preservation checks."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import common

HOOKS = Path(common.ROOT, "hooks")


def hook(script, payload, env):
    result = subprocess.run([sys.executable, str(HOOKS / script)], input=json.dumps(payload),
                            text=True, stdout=subprocess.PIPE, env=env, check=True)
    return json.loads(result.stdout) if result.stdout.strip() else {}


def main():
    task = common.load_tasks(["big-file-fee-bug"])[0]
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp, "work")
        common.prepare(task, str(work))
        env = dict(os.environ, CODELANDER_HOME=str(Path(tmp, "state")), CODELANDER_MODE="full",
                   CODELANDER_MEMORY="on", TMPDIR=tmp)
        env.pop("CODELANDER_PROFILE", None)
        data = {"cwd": str(work)}
        def size(profile_env):
            msg = hook("session_start.py", data, profile_env)["hookSpecificOutput"]["additionalContext"]
            return len(msg.encode())
        full = size(env)
        env["CODELANDER_PROFILE"] = "opus"
        short = size(env)
        results = []
        for label in ("untouched", "reference"):
            if label == "reference":
                common.overlay(os.path.join(task["dir"], "solution"), str(work))
            check = subprocess.run(task["visible_check"], cwd=work, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True, env=env)
            if (check.returncode == 0) != (label == "reference"):
                raise RuntimeError("unexpected fixture outcome")
            before = dict(stdout=check.stdout, stderr=check.stderr, interrupted=False, isImage=False)
            payload = dict(data, tool_name="Bash", tool_input={"command": " ".join(task["visible_check"])},
                           tool_response=before)
            after = hook("compact_output.py", payload, env)["hookSpecificOutput"]["updatedToolOutput"]
            for key in ("stdout", "stderr"):
                if before[key] != after[key]:
                    path = after[key].splitlines()[0].split("Full test output: ", 1)[1].rsplit(" (read", 1)[0]
                    if Path(path).read_bytes() != before[key].encode():
                        raise RuntimeError("full log mismatch")
            if before["stderr"] != after["stderr"]:
                raise RuntimeError("fixture diagnostics changed")
            def payload_bytes(obj):
                return len((obj["stdout"] + obj["stderr"]).encode())
            results.append(dict(state=label, exit_code=check.returncode, before_bytes=payload_bytes(before),
                                after_bytes=payload_bytes(after), exact_log_recovered=True))
        print(json.dumps(dict(task=task["id"], full_session_bytes=full, compact_session_bytes=short,
                              test_outputs=results), indent=2))


if __name__ == "__main__":
    main()
