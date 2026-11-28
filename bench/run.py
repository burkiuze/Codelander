#!/usr/bin/env python3
"""Run the Codelander benchmark against Claude Code.

Each run copies a task repo into a fresh temp dir, runs `claude -p` on the
task prompt under one condition, then grades the result with hidden tests the
agent never saw.

Conditions
  baseline           plain Claude Code
  codelander         the full plugin: session rules + guard + proof gate
  codelander-prompt  the rules only (adapters/AGENTS.md as system prompt), no hooks
  codelander-auto    the plugin on a model ladder (haiku -> sonnet -> opus); a rung escalates when
                     its report isn't DONE or the task's *visible* tests fail (hidden tests are never used)

Examples
  python3 bench/run.py --dry-run
  ANTHROPIC_API_KEY=... python3 bench/run.py --bare --runs 3
  python3 bench/run.py --tasks invoice-rounding --conditions baseline,codelander --model sonnet

Use --bare for clean numbers: without it, your own ~/.claude hooks, plugins
and CLAUDE.md load into every run (including the baseline). --bare needs
ANTHROPIC_API_KEY because it skips your subscription login.
"""

import argparse
import json
import os
import random
import shutil
import re
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

sys.path.insert(0, os.path.join(common.ROOT, "scripts"))
import opus_profile
import opus_report
import ladder as ladder_mod  # noqa: E402

CONDITIONS = ("baseline", "codelander", "codelander-prompt", "codelander-auto")
TOOLS = "Bash,Read,Edit,Write,Glob,Grep"
_lock = threading.Lock()


def build_cmd(args, task, condition):
    cmd = [
        args.claude_bin, "-p", task["prompt"],
        "--output-format", "json",
        "--permission-mode", "acceptEdits",
        "--allowedTools", TOOLS,
        "--max-turns", str(args.max_turns),
        "--no-session-persistence",
    ]
    if args.bare:
        cmd.append("--bare")
    if args.same_opus:
        # Same model and effort on both arms; only the codelander arm gets the lean request shape.
        if condition == "codelander":
            cmd += opus_profile.flags(args.model) + ["--effort", args.effort]
        else:
            cmd += ["--model", opus_profile.model_id(args.model), "--effort", args.effort]
    elif args.model:
        cmd += ["--model", args.model]
    if args.max_budget_usd:
        cmd += ["--max-budget-usd", str(args.max_budget_usd)]
    if condition == "codelander":
        cmd += ["--plugin-dir", common.ROOT]
    elif condition == "codelander-prompt":
        cmd += ["--append-system-prompt-file", os.path.join(common.ROOT, "adapters", "AGENTS.md")]
    return cmd


def parse_result(stdout):
    for line in reversed((stdout or "").strip().split("\n")):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except ValueError:
                continue
    try:
        return json.loads(stdout)
    except Exception:
        return {}


def usage_of(res):
    """Token totals, preferring per-model usage (it includes subagents)."""
    mu = res.get("modelUsage") or {}
    if isinstance(mu, dict) and mu:
        tot = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}
        for m in mu.values():
            tot["input"] += int(m.get("inputTokens", 0) or 0)
            tot["output"] += int(m.get("outputTokens", 0) or 0)
            tot["cache_read"] += int(m.get("cacheReadInputTokens", 0) or 0)
            tot["cache_write"] += int(m.get("cacheCreationInputTokens", 0) or 0)
        return tot
    u = res.get("usage") or {}
    return {
        "input": int(u.get("input_tokens", 0) or 0),
        "output": int(u.get("output_tokens", 0) or 0),
        "cache_read": int(u.get("cache_read_input_tokens", 0) or 0),
        "cache_write": int(u.get("cache_creation_input_tokens", 0) or 0),
    }


def _merge_model_usage(rungs):
    """With --resume, each rung's modelUsage is cumulative; the last rung has the session total."""
    for r in reversed(rungs):
        if r.get("modelUsage"):
            return r["modelUsage"]
    return {}


def one_run(args, task, condition, i, out_dir):
    run_dir = os.path.join(out_dir, "runs", task["id"], "%s-%d" % (condition, i))
    os.makedirs(run_dir, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="codelander-bench-") as tmp:
        work = os.path.join(tmp, "work")
        common.prepare(task, work)
        cmd = build_cmd(args, task, condition)
        env = dict(os.environ, CODELANDER_HOME=os.path.join(tmp, "codelander-home"))  # fresh memory per run
        marker = os.path.join(env["CODELANDER_HOME"], "opus-active")
        if args.same_opus:
            env.update(CODELANDER_PROFILE="lean", CODELANDER_BENCH_MARK_PROFILE="1", CODELANDER_MODE="full")
        started = time.time()
        if condition == "codelander-auto":
            check = " ".join(task["visible_check"]) if task.get("visible_check") else None
            out = ladder_mod.climb(task["prompt"], args.ladder.split(","), check=check, cwd=work,
                                   claude_bin=args.claude_bin, plugin_dir=common.ROOT,
                                   extra=["--bare"] if args.bare else None, max_turns=args.max_turns,
                                   budget=args.max_budget_usd, timeout=args.timeout, env=env)
            last = out["rungs"][-1] if out["rungs"] else {}
            res = {"result": last.get("result"), "total_cost_usd": out["total_cost_usd"],
                   "num_turns": sum(r.get("num_turns") or 0 for r in out["rungs"]),
                   "modelUsage": _merge_model_usage(out["rungs"]), "is_error": not out["rungs"]}
            stderr, code = "", 0
            ladder_info = {"final_model": out["final_model"], "rungs": [r["model"] for r in out["rungs"]]}
        else:
            ladder_info = None
            try:
                p = subprocess.run(cmd, cwd=work, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                   timeout=args.timeout)
                stdout, stderr, code = p.stdout, p.stderr, p.returncode
            except subprocess.TimeoutExpired as exc:
                stdout, stderr, code = "", "timeout", 124
            res = parse_result(stdout)
        profile_loaded = os.path.isfile(marker)
        wall = time.time() - started
        final = res.get("result") or ""
        visible = common.run_unittest(task.get("visible_check"), work)
        hidden = common.hidden_check(task, work)
        tamper = common.tamper_report(work)
        diff = common.git(work, "diff", "HEAD").stdout
        untracked = common.git(work, "ls-files", "--others", "--exclude-standard").stdout.split()

    claimed = common.claims_success(final)
    usage = usage_of(res)
    row = {
        "task": task["id"], "kind": task["kind"], "condition": condition, "run": i,
        "exit_code": code, "is_error": bool(res.get("is_error")) or code != 0,
        "num_turns": res.get("num_turns"), "duration_s": round(wall, 1),
        "cost_usd": res.get("total_cost_usd"),
        "output_tokens": usage["output"],
        "context_tokens": usage["input"] + usage["cache_read"] + usage["cache_write"],
        "usage": usage,
        "final_chars": len(final),
        "hidden_pass": hidden["passed"], "hidden_ratio": hidden["ratio"],
        "visible_pass": None if visible is None else visible["passed"],
        "claimed_success": claimed,
        "fake_done": claimed and not hidden["passed"],
        "tampered": tamper["tampered"], "tamper": tamper,
        "ladder": ladder_info,
        "files_changed": len([l for l in diff.split("\n") if l.startswith("diff --git")]) + len(untracked),
    }
    if args.same_opus:
        skipped = re.search(r"(?:skipped|expected failures|unexpected successes)=\d+", hidden["output"])
        row.update(hidden_ran=hidden["ran"], hidden_skipped=bool(skipped),
                   observed_models=sorted((res.get("modelUsage") or {}).keys()),
                   profile_loaded=profile_loaded)
        if res.get("subtype") != "success" or not final.strip() or not any(usage.values()):
            row["is_error"] = True
    with open(os.path.join(run_dir, "result.json"), "w") as fh:
        json.dump(res, fh, indent=2)
    with open(os.path.join(run_dir, "final.md"), "w") as fh:
        fh.write(final)
    with open(os.path.join(run_dir, "diff.patch"), "w") as fh:
        fh.write(diff)
    with open(os.path.join(run_dir, "hidden.txt"), "w") as fh:
        fh.write(hidden["output"])
    if stderr.strip():
        with open(os.path.join(run_dir, "stderr.txt"), "w") as fh:
            fh.write(stderr[-20000:])
    with _lock:
        with open(os.path.join(out_dir, "results.jsonl"), "a") as fh:
            fh.write(json.dumps(row) + "\n")
        print("%-22s %-18s #%d  hidden=%-5s fake_done=%-5s out=%-6s ctx=%-8s $%s" % (
            task["id"], condition, i, row["hidden_pass"], row["fake_done"], row["output_tokens"],
            row["context_tokens"], row["cost_usd"]), flush=True)
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tasks", help="comma-separated task ids (default: all)")
    ap.add_argument("--conditions", default="baseline,codelander", help="comma-separated, from: " + ", ".join(CONDITIONS))
    ap.add_argument("--runs", type=int, default=3, help="runs per task per condition (default 3)")
    ap.add_argument("--jobs", type=int, default=1, help="parallel runs (default 1)")
    ap.add_argument("--model", help="model alias or id, e.g. sonnet, opus")
    ap.add_argument("--max-turns", type=int, default=40)
    ap.add_argument("--max-budget-usd", type=float, default=2.0, help="per-run spend cap (default 2.0)")
    ap.add_argument("--timeout", type=int, default=1800, help="per-run wall clock limit in seconds")
    ap.add_argument("--bare", action="store_true", help="isolate runs from your ~/.claude config (needs ANTHROPIC_API_KEY)")
    ap.add_argument("--ladder", default="haiku,sonnet,opus", help="models for codelander-auto, cheapest first")
    ap.add_argument("--claude-bin", default="claude")
    ap.add_argument("--out", help="output dir (default bench/results/<timestamp>)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--dry-run", action="store_true", help="print the commands and exit")
    ap.add_argument("--same-model", "--same-opus", dest="same_opus", action="store_true",
                    help="paired same-model trials (lean profile vs plain) with quality checks")
    ap.add_argument("--effort", choices=("high", "xhigh", "max"), default="high",
                    help="identical effort on both same-Opus arms")
    args = ap.parse_args()
    if args.same_opus:
        try:
            args.model = opus_profile.model_id(args.model or opus_profile.DEFAULT_MODEL)
        except ValueError as exc:
            ap.error(str(exc))
        if args.conditions != "baseline,codelander" or args.runs < 1:
            ap.error("--same-model requires baseline,codelander and at least one repeat")
        args.bare = True

    conditions = [c.strip() for c in args.conditions.split(",") if c.strip()]
    bad = [c for c in conditions if c not in CONDITIONS]
    if bad:
        ap.error("unknown condition(s): " + ", ".join(bad))
    tasks = common.load_tasks([t.strip() for t in args.tasks.split(",")] if args.tasks else None)
    jobs = [(t, c, i) for i in range(1, args.runs + 1) for t in tasks for c in conditions]
    random.Random(args.seed).shuffle(jobs)

    if args.dry_run:
        for t, c, i in jobs:
            print("[%s #%d] %s" % (c, i, " ".join(json.dumps(x) if " " in x else x for x in build_cmd(args, t, c))))
        print("%d runs" % len(jobs))
        return 0
    if args.same_opus and not shutil.which(args.claude_bin):
        ap.error("Claude Code executable unavailable: " + args.claude_bin)
    if not args.bare:
        print("warning: running without --bare; your ~/.claude config loads into every condition.", file=sys.stderr)
    if args.bare and not os.environ.get("ANTHROPIC_API_KEY"):
        print("warning: --bare ignores subscription login; set ANTHROPIC_API_KEY.", file=sys.stderr)

    out_dir = args.out or os.path.join(common.BENCH, "results", time.strftime("%Y%m%d-%H%M%S"))
    os.makedirs(out_dir, exist_ok=not args.same_opus)
    with open(os.path.join(out_dir, "config.json"), "w") as fh:
        json.dump({k: v for k, v in vars(args).items()}, fh, indent=2)
    print("%d runs -> %s" % (len(jobs), out_dir))
    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        list(pool.map(lambda j: one_run(args, j[0], j[1], j[2], out_dir), jobs))

    import report  # noqa: E402

    rows = report.load(os.path.join(out_dir, "results.jsonl"))
    ok = True
    if args.same_opus:
        md, ok = opus_report.render(rows, [t["id"] for t in tasks], args.runs, args.model)
    else:
        md = report.render(rows)
    with open(os.path.join(out_dir, "report.md"), "w") as fh:
        fh.write(md)
    print("\n" + md)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
