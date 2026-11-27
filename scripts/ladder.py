#!/usr/bin/env python3
"""Codelander Auto: run a task on the cheapest model that can prove it's done.

    codelander run "Fix the failing invoice tests" --check "python3 -m unittest discover -s tests"
    codelander run "Implement parse_duration per its docstring" --ladder haiku,sonnet,opus

Each rung runs `claude -p` with the Codelander plugin loaded. A rung counts
as done only when all of these hold:

  * the run didn't error;
  * the agent's report doesn't say PARTIAL, BLOCKED or NOT VERIFIED;
  * the --check command (if given) exits 0 afterwards.

Otherwise the next, stronger model resumes the same session (it sees
everything the cheaper model did) with the reason it was escalated. Costs of
all rungs are summed. Exit code 0 if a rung finished, 1 if none did.
"""

import argparse
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
DEFAULT_LADDER = "haiku,sonnet,opus"
TOOLS = "Bash,Read,Edit,Write,Glob,Grep,Agent"
NOT_DONE_RE = re.compile(r"\b(NOT VERIFIED|PARTIAL|BLOCKED)\s*:", re.IGNORECASE)


def parse_json(stdout):
    for line in reversed((stdout or "").strip().split("\n")):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except ValueError:
                pass
    return {}


def run_check(check, cwd, timeout=900):
    if not check:
        return True, ""
    try:
        p = subprocess.run(check, shell=True, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                           timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, "check timed out"
    return p.returncode == 0, p.stdout[-1500:]


def escalation_prompt(task, model, reason):
    return (
        "A cheaper model ({m}) worked on this task first and did not finish it: {r}\n\n"
        "Original task: {t}\n\n"
        "Review what it changed (git diff, or the files it touched), keep what's right, fix what's wrong, "
        "and verify. Don't start over unless its approach is wrong."
    ).format(m=model, r=reason, t=task)


def climb(task, ladder, check=None, cwd=None, claude_bin="claude", plugin_dir=ROOT, extra=None, max_turns=40,
          budget=None, timeout=1800, env=None, log=None):
    """Run the ladder. Returns a dict with per-rung results and totals."""
    cwd = cwd or os.getcwd()
    rungs, session, prompt, prev = [], None, task, None
    for i, model in enumerate(ladder):
        cmd = [claude_bin, "-p", prompt, "--model", model, "--output-format", "json",
               "--permission-mode", "acceptEdits", "--allowedTools", TOOLS, "--max-turns", str(max_turns)]
        if plugin_dir:
            cmd += ["--plugin-dir", plugin_dir]
        if session:
            cmd += ["--resume", session]
        if budget:
            cmd += ["--max-budget-usd", str(budget)]
        cmd += list(extra or [])
        try:
            p = subprocess.run(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                               timeout=timeout)
            res, code = parse_json(p.stdout), p.returncode
        except subprocess.TimeoutExpired:
            res, code = {"is_error": True, "result": "timeout"}, 124
        session = res.get("session_id") or session
        final = res.get("result") or ""
        reasons = []
        if code != 0 or res.get("is_error"):
            reasons.append("the run errored or hit its turn/budget limit")
        if NOT_DONE_RE.search(final):
            reasons.append("its own report says it isn't done: " + NOT_DONE_RE.search(final).group(0).strip())
        ok_check, check_out = run_check(check, cwd)
        if not ok_check:
            reasons.append("the check `%s` fails:\n%s" % (check, check_out))
        rung = {"model": model, "cost_usd": res.get("total_cost_usd") or 0.0, "num_turns": res.get("num_turns"),
                "done": not reasons, "reasons": reasons, "result": final, "usage": res.get("usage"),
                "modelUsage": res.get("modelUsage")}
        rungs.append(rung)
        if log:
            log("rung %d %-6s %s  $%.4f%s" % (i + 1, model, "done" if rung["done"] else "escalate",
                                               rung["cost_usd"], "" if rung["done"] else "  (" + reasons[0][:80] + ")"))
        if rung["done"]:
            break
        prev = model
        prompt = escalation_prompt(task, prev, "; ".join(reasons))
    # With --resume, total_cost_usd is cumulative for the session; take the last rung's figure.
    total = rungs[-1]["cost_usd"] if session and rungs else sum(r["cost_usd"] for r in rungs)
    return {"done": bool(rungs) and rungs[-1]["done"], "final_model": rungs[-1]["model"] if rungs else None,
            "rungs": rungs, "total_cost_usd": total, "session_id": session}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="codelander run", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("task")
    ap.add_argument("--check", help="shell command that must exit 0 for a rung to count as done")
    ap.add_argument("--ladder", default=os.environ.get("CODELANDER_LADDER", DEFAULT_LADDER),
                    help="comma-separated models, cheapest first (default %s)" % DEFAULT_LADDER)
    ap.add_argument("--max-turns", type=int, default=40)
    ap.add_argument("--max-budget-usd", type=float, help="per-rung spend cap")
    ap.add_argument("--claude-bin", default="claude")
    ap.add_argument("--no-plugin", action="store_true", help="don't load the Codelander plugin into rungs")
    ap.add_argument("--json", action="store_true", help="print the full result as JSON")
    a = ap.parse_args(argv)
    ladder = [m.strip() for m in a.ladder.split(",") if m.strip()]
    out = climb(a.task, ladder, check=a.check, claude_bin=a.claude_bin, plugin_dir=None if a.no_plugin else ROOT,
                max_turns=a.max_turns, budget=a.max_budget_usd,
                log=None if a.json else (lambda s: print(s, file=sys.stderr)))
    if a.json:
        print(json.dumps(out, indent=2))
    else:
        print(out["rungs"][-1]["result"] if out["rungs"] else "")
        print("\n[codelander auto] %s on %s · total $%.4f" % (
            "done" if out["done"] else "not done", out["final_model"], out["total_cost_usd"]), file=sys.stderr)
    return 0 if out["done"] else 1


if __name__ == "__main__":
    sys.exit(main())
