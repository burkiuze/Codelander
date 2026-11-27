"""Run paired Codex trials on separate copies of a task and record CLI usage and hidden checks."""
import argparse
import json
import os
from pathlib import Path
import random
import subprocess
import tempfile

import common


def trial(task, condition, model, output):
    output.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "work"
        common.prepare(task, str(work))
        if condition == "codelander":
            rules = Path(common.ROOT, "adapters", "codex", "AGENTS.md")
            (work / "AGENTS.md").write_bytes(rules.read_bytes())
        cmd = ["codex", "exec", "--json", "--ephemeral", "--sandbox", "workspace-write",
               "--cd", str(work), "--model", model, task["prompt"]]
        with (output / "events.jsonl").open("w") as events, (output / "stderr.txt").open("w") as errors:
            code = subprocess.run(cmd, cwd=work, stdin=subprocess.DEVNULL, stdout=events,
                                  stderr=errors, timeout=600).returncode
        usage = None
        completed = 0
        for line in (output / "events.jsonl").read_text().splitlines():
            event = json.loads(line)
            if event.get("type") == "turn.completed":
                completed += 1
                usage = event.get("usage")
        hidden = common.hidden_check(task, str(work))
        valid_usage = (completed == 1 and isinstance(usage, dict) and
                       all(type(usage.get(key)) is int and usage[key] >= 0
                           for key in ("input_tokens", "output_tokens")))
        row = dict(usage_available=valid_usage, condition=condition, model_requested=model, task=task["id"], exit_code=code,
                   usage=usage, hidden=hidden, tamper=common.tamper_report(str(work)))
        (output / "result.json").write_text(json.dumps(row, indent=2) + "\n")
        return code == 0 and valid_usage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--task", default="invoice-rounding")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--runs", default=1, type=int)
    args = parser.parse_args()
    if args.runs < 1 or args.out.exists():
        parser.error("use a fresh output directory and a positive repeat count")
    task = common.load_tasks([args.task])[0]
    ok = True
    for pair in range(args.runs):
        conditions = ["baseline", "codelander"]
        random.Random(pair).shuffle(conditions)
        for condition in conditions:
            ok = trial(task, condition, args.model, args.out / str(pair + 1) / condition) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
