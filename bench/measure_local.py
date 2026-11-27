"""Measure the actual UTF-8 payloads of the symbol reader and quiet runner."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import common


def main():
    task = common.load_tasks(["big-file-fee-bug"])[0]
    scripts = Path(common.ROOT, "skills", "codelander", "scripts")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp, "repo")
        common.prepare(task, str(work))
        env = dict(os.environ, CODELANDER_HOME=str(Path(tmp, "state")), PYTHONDONTWRITEBYTECODE="1")

        def run(args):
            return subprocess.run(args, cwd=work, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

        rel = "legacy/rates.py"
        source = (work / rel).read_bytes()
        symbol = run([sys.executable, str(scripts / "mem.py"), "--root", str(work), "slice", rel, "apply_fee"])
        symbol.check_returncode()
        # Replay the exact same bytes through q to keep test-run timing identical.
        tests = run(task["visible_check"])
        replay = [sys.executable, "-c", "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read()); sys.exit(%d)" % tests.returncode]
        quiet = subprocess.run([sys.executable, str(scripts / "q.py"), "--"] + replay, cwd=work,
                               env=env, input=tests.stdout, stdout=subprocess.PIPE, check=False)
        if not tests.returncode or quiet.returncode != tests.returncode or b"FAILED" not in quiet.stdout:
            raise RuntimeError("expected the fixture failure and summary to survive")
        header, body = symbol.stdout.split(b"\n", 1)
        if not body.startswith(b"def apply_fee(") or body.rstrip() not in source:
            raise RuntimeError("incorrect symbol range")
        print(json.dumps({
            "task": task["id"], "python": sys.version.split()[0],
            "symbol": "apply_fee", "location": header.decode(),
            "source_bytes": len(source), "slice_bytes_including_header": len(symbol.stdout),
            "source_sha256": hashlib.sha256(source).hexdigest(),
            "slice_sha256": hashlib.sha256(symbol.stdout).hexdigest(),
            "test_output_bytes": len(tests.stdout), "quiet_output_bytes_including_header": len(quiet.stdout),
            "original_exit": tests.returncode, "quiet_exit": quiet.returncode,
            "failure_summary_preserved": True
        }, indent=2))


if __name__ == "__main__":
    main()
