#!/usr/bin/env python3
"""Same-model cost replay: real Claude Code, real hooks, real tool output, scripted model.

Each arm runs the real `claude -p` against bench/mockapi.py, a local stand-in
for the Messages API. The "model" is a fixed script, so the model is by
construction identical in every arm: what differs is only what Claude Code
and Codelander put into each request. Every request body is recorded and
priced with prompt caching. Every run is then graded with the task's hidden
tests, so a saving that broke the fix would show up as a failure.

Arms
  plain       plain Claude Code, a typical careful-agent trajectory
  mechanical  the same trajectory, Codelander lean profile (trimmed tool set,
              no foreign MCP, rules, memory, compact output, read cache). This
              part of the saving needs no change in the model's behaviour.
  rules       no plugin and no lean flags, only the rules as a prompt (what Codex, Cursor and other
              AGENTS.md agents get) and the lean trajectory, running checks through q.py itself
  lean        the lean profile and a trajectory that follows its rules (no
              listing the map already answers, ranges of big files, no
              narration, no self-diff, short report). Same reads of every
              changed definition and test, same edits, same checks.

    python3 bench/replay.py                       # all tasks, writes bench/evidence/replay.json
    python3 bench/replay.py --tasks big-file-fee-bug --keep

Prices are per million tokens; defaults are example Opus-class prices. Only
the ratios between arms matter for the saving. Tokens are estimated as
request bytes / 4 for every arm alike.
"""

import argparse
import difflib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
import mockapi  # noqa: E402

sys.path.insert(0, os.path.join(common.ROOT, "scripts"))
import opus_profile  # noqa: E402

ARMS = ("plain", "mechanical", "lean", "rules")
MODEL = opus_profile.DEFAULT_MODEL
BIG = 300  # lines; matches the read gate default
SENSITIVITY = (0, 300, 1000, 3000)  # reasoning tokens per turn


# ---------------------------------------------------------------------------
# Trajectories
# ---------------------------------------------------------------------------

def files_under(base):
    out = []
    for d, _, fs in os.walk(base):
        for f in fs:
            if "__pycache__" not in d:
                out.append(os.path.relpath(os.path.join(d, f), base))
    return sorted(out)


def read_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def edits_for(before, after):
    """Turn one file's change into Edit calls (or one Write if the change is large)."""
    a, b = before.splitlines(True), after.splitlines(True)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    hunks = [op for op in sm.get_opcodes() if op[0] != "equal"]
    changed = sum(j2 - j1 for _, _, _, j1, j2 in hunks)
    if len(hunks) > 4 or changed > 0.5 * max(1, len(b)):
        return None
    edits, cur = [], before
    for _ in range(20):
        if cur == after:
            return edits
        a = cur.splitlines(True)
        ops = [op for op in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op[0] != "equal"]
        _, i1, i2, j1, j2 = ops[0]
        for c in range(0, 30):
            lo, hi = max(0, i1 - c), min(len(a), i2 + c)
            old = "".join(a[lo:hi])
            if old and cur.count(old) == 1:
                break
        new = "".join(a[lo:i1]) + "".join(b[j1:j2]) + "".join(a[i2:hi])
        edits.append((old, new))
        cur = cur.replace(old, new, 1)
    return None


def change_plan(task):
    repo, sol = os.path.join(task["dir"], "repo"), os.path.join(task["dir"], "solution")
    plan = []
    for rel in files_under(sol):
        after = read_text(os.path.join(sol, rel))
        src = os.path.join(repo, rel)
        before = read_text(src) if os.path.exists(src) else None
        if before == after:
            continue
        hunks = []
        if before is not None:
            a, b = before.splitlines(), after.splitlines()
            for op in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
                if op[0] != "equal":
                    hunks.append((op[1], op[2]))
        plan.append(dict(rel=rel, before=before, after=after, hunks=hunks,
                         edits=edits_for(before, after) if before is not None else None))
    return plan


def tests_of(task):
    repo = os.path.join(task["dir"], "repo")
    return [r for r in files_under(repo) if common.lib.is_test_path(r)]


def check_cmd(task):
    if task.get("visible_check"):
        return " ".join(task["visible_check"])
    mod = os.path.splitext(change_plan(task)[0]["rel"])[0].replace("/", ".")
    return "python3 -c \"import %s; print('import ok')\"" % mod


def edit_calls(work, plan):
    calls = []
    for f in plan:
        path = os.path.join(work, f["rel"])
        if f["edits"]:
            for old, new in f["edits"]:
                calls.append({"tool": "Edit", "input": {"file_path": path, "old_string": old, "new_string": new}})
        else:
            calls.append({"tool": "Write", "input": {"file_path": path, "content": f["after"]}})
    return calls


def lines_of(work, rel):
    try:
        with open(os.path.join(work, rel), encoding="utf-8") as fh:
            return fh.read().count("\n") + 1
    except OSError:
        return 0


def plain_script(task, work):
    plan, tests = change_plan(task), tests_of(task)
    readme = [r for r in files_under(os.path.join(task["dir"], "repo")) if r.lower() == "readme.md"]
    reads = [{"tool": "Read", "input": {"file_path": os.path.join(work, r)}}
             for r in readme + [f["rel"] for f in plan if f["before"] is not None] + tests]
    check = check_cmd(task)
    steps = [
        {"say": "I'll start by exploring the repository structure to understand the codebase.",
         "tool": "Bash", "input": {"command": "find . -type f -not -path './.git/*' | sort"}},
        {"say": "Let me read the README, the relevant source files and the tests.", "calls": reads},
        {"say": "Now let me run the existing tests to see the current state.", "tool": "Bash", "input": {"command": check}},
    ]
    for call in edit_calls(work, plan):
        steps.append({"say": "I've identified the issue. Let me fix it.", "calls": [call]})
    steps += [
        {"say": "Now let me run the tests again to verify the fix.", "tool": "Bash", "input": {"command": check}},
        {"say": "All good. Let me review the complete diff.", "tool": "Bash", "input": {"command": "git diff"}},
        {"text": plain_report(task, plan, check)},
    ]
    return steps


def plain_report(task, plan, check):
    parts = ["## Summary", "", "I investigated the issue described in the task (%s) and fixed it." % task["prompt"], "",
             "### Root cause", "", "The implementation did not follow its documented contract. "
             "After reading the docstrings and the tests, I found the places where the behaviour diverged.", "",
             "### Changes", ""]
    for f in plan:
        parts.append("- `%s`: updated so that it follows its docstring (%d changed region%s)."
                     % (f["rel"], max(1, len(f["hunks"])), "" if len(f["hunks"]) == 1 else "s"))
        for old, new in (f["edits"] or [])[:2]:
            parts += ["", "```python", new.strip("\n"), "```"]
    parts += ["", "### Verification", "", "I ran `%s` after the change and it passed." % check, "",
              "The fix is minimal and doesn't change any unrelated behaviour. Let me know if you'd like me to "
              "add more tests or make any other changes!"]
    return "\n".join(parts)


def lean_script(task, work, quiet=False):
    """quiet: no hooks (Codex, Cursor, ...): the agent runs checks through the quiet runner itself."""
    plan, tests = change_plan(task), tests_of(task)
    calls, greps = [], []
    for f in plan:
        path = os.path.join(work, f["rel"])
        if f["before"] is None:
            continue
        n = lines_of(work, f["rel"])
        if n < BIG:
            calls.append({"tool": "Read", "input": {"file_path": path}})
            continue
        defs = enclosing_defs(f["before"], f["hunks"])
        if defs:
            greps.append({"tool": "Grep", "input": {"pattern": "def (%s)\\b" % "|".join(defs), "path": path,
                                                    "output_mode": "content", "-n": True}})
        for lo, hi in f["hunks"]:
            start = max(1, lo - 25)
            calls.append({"tool": "Read", "input": {"file_path": path, "offset": start, "limit": hi - lo + 50}})
    for t in tests:
        path = os.path.join(work, t)
        if lines_of(work, t) < BIG:
            calls.append({"tool": "Read", "input": {"file_path": path}})
        else:
            calls.append({"tool": "Read", "input": {"file_path": path, "offset": 1, "limit": 80}})
    check = check_cmd(task)
    if quiet:
        check = "python3 %s -- %s" % (os.path.join(common.ROOT, "skills", "codelander", "scripts", "q.py"), check)
    steps = []
    reproduce = {"tool": "Bash", "input": {"command": check}}
    if greps:  # line numbers of big files come from the search, so reads wait one turn
        steps.append({"calls": greps + [reproduce]})
        steps.append({"calls": calls})
    else:      # independent calls go in one turn
        steps.append({"calls": calls + [reproduce]})
    for call in edit_calls(work, plan):
        steps.append({"calls": [call]})
    steps.append({"tool": "Bash", "input": {"command": check}})
    files = ", ".join(f["rel"] for f in plan)
    steps.append({"text": "DONE: %s follows its documented contract.\nCHANGED: %s\nVERIFIED: %s -> passed after the last edit\n"
                          "RISK: none known" % (files, files, check)})
    return steps


def enclosing_defs(text, hunks):
    lines = text.splitlines()
    names = []
    for lo, _ in hunks:
        for i in range(min(lo, len(lines) - 1), -1, -1):
            s = lines[i].lstrip()
            if s.startswith("def ") or s.startswith("class "):
                name = s.split()[1].split("(")[0].rstrip(":")
                if name not in names:
                    names.append(name)
                break
    return names


# ---------------------------------------------------------------------------
# Running an arm
# ---------------------------------------------------------------------------

def run_arm(task, arm, args, keep_dir=None):
    tmp = tempfile.mkdtemp(prefix="cl-replay-")
    try:
        work = os.path.join(tmp, "work")
        common.prepare(task, work)
        script = (lean_script(task, work) if arm == "lean" else lean_script(task, work, quiet=True) if arm == "rules"
                  else plain_script(task, work))
        log_path = os.path.join(tmp, "requests.jsonl")
        srv = mockapi.serve(script, log_path)
        port = srv.server_address[1]
        home = os.path.join(tmp, "home")
        os.makedirs(home)
        env = {k: v for k, v in os.environ.items() if not k.startswith(("CODELANDER_", "ANTHROPIC_", "CLAUDE"))}
        env.update(HOME=home, ANTHROPIC_BASE_URL="http://127.0.0.1:%d" % port, ANTHROPIC_API_KEY="sk-ant-replay",
                   NO_PROXY="127.0.0.1,localhost", no_proxy="127.0.0.1,localhost", TMPDIR=tmp,
                   CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_AUTOUPDATER="1",
                   CODELANDER_HOME=os.path.join(tmp, "cl-home"))
        cmd = [args.claude_bin, "-p", task["prompt"], "--output-format", "json", "--permission-mode", "acceptEdits",
               "--allowedTools", "Bash,Read,Edit,Write,Glob,Grep", "--max-turns", "40", "--no-session-persistence"]
        if arm == "plain":
            cmd += ["--model", MODEL]
        elif arm == "rules":  # no plugin, no lean flags: rules as an appended prompt, like AGENTS.md elsewhere
            cmd += ["--model", MODEL, "--append-system-prompt-file",
                    os.path.join(common.ROOT, "adapters", "codex", "AGENTS.md")]
        else:
            cmd += ["--plugin-dir", common.ROOT] + opus_profile.flags(MODEL)
            env.update(CODELANDER_PROFILE="lean", CODELANDER_MODE="full")
            if arm == "mechanical":
                env.update(CODELANDER_GATE="off", CODELANDER_READ_GATE="off")
        started = time.time()
        p = subprocess.run(cmd, cwd=work, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                           timeout=args.timeout)
        srv.shutdown()
        srv.log.close()
        reqs = [json.loads(line) for line in open(log_path, encoding="utf-8")]
        hidden = common.hidden_check(task, work)
        visible = common.run_unittest(task["visible_check"], work) if task.get("visible_check") else None
        sol = os.path.join(task["dir"], "solution")
        matches = all(read_text(os.path.join(work, r)) == read_text(os.path.join(sol, r)) for r in files_under(sol))
        tamper = common.tamper_report(work)
        if keep_dir:
            dst = os.path.join(keep_dir, task["id"], arm)
            os.makedirs(dst, exist_ok=True)
            shutil.copy(log_path, dst)
            with open(os.path.join(dst, "claude.json"), "w") as fh:
                fh.write(p.stdout)
        return dict(task=task["id"], arm=arm, exit=p.returncode, seconds=round(time.time() - started, 1),
                    script_steps=len(script), requests=summarize(reqs, script, args),
                    hidden_pass=bool(hidden and hidden["passed"]), hidden=hidden and "%d/%d" % (hidden["ran"] - hidden["failed"], hidden["ran"]),
                    visible_pass=None if visible is None else visible["passed"], solution_applied=matches,
                    tampered=tamper["tampered"], stderr=p.stderr[-400:] if p.returncode else "")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def tokens(nbytes):
    return nbytes / 4.0


def summarize(reqs, script, args):
    main = [r for r in reqs if r["main"]]
    side = [r for r in reqs if not r["main"]]
    first = main[0]["body"] if main else {}
    turns, prev = [], 0.0
    for r in main:
        t = tokens(r["bytes"])
        read = min(prev, t)
        idx = r["step"]
        step = script[idx] if 0 <= idx < len(script) else {"text": "DONE: script exhausted"}
        out = tokens(len(json.dumps(mockapi.blocks_for(step, idx))))
        turns.append(dict(input=t, cache_read=read, cache_write=t - read, output=out))
        prev = t
    side_in = sum(tokens(r["bytes"]) for r in side)
    pi, po = args.price_in / 1e6, args.price_out / 1e6

    def cost(reasoning, cache=True):
        if cache:
            return sum(x["cache_read"] * pi * 0.1 + x["cache_write"] * pi * 1.25 + (x["output"] + reasoning) * po
                       for x in turns)
        return sum(x["input"] * pi + (x["output"] + reasoning) * po for x in turns)

    cached, uncached = cost(args.reasoning), cost(args.reasoning, False)
    return dict(
        sensitivity={str(r): round(cost(r), 5) for r in SENSITIVITY},
        main_requests=len(main), side_requests=len(side),
        tools_defined=len(first.get("tools") or []),
        fixed_bytes_first=len(json.dumps(first.get("tools") or [])) + len(json.dumps(first.get("system") or "")),
        input_tokens=round(sum(x["input"] for x in turns)),
        output_tokens=round(sum(x["output"] for x in turns) + args.reasoning * len(turns)),
        last_context_tokens=round(turns[-1]["input"]) if turns else 0,
        side_input_tokens=round(side_in),
        cost_cached_usd=round(cached, 5), cost_uncached_usd=round(uncached, 5),
        gate_extra_turns=max(0, len(main) - len(script)))


# ---------------------------------------------------------------------------

def render(rows, args):
    by = {}
    for r in rows:
        by.setdefault(r["task"], {})[r["arm"]] = r
    out = ["| Task | Plain $ | Mechanical $ | Rules only $ | Lean $ | Lean saving | Hidden tests (%s) |" % " / ".join(
               a for a in ARMS),
           "| --- | ---: | ---: | ---: | ---: | ---: | --- |"]
    tot = {a: 0.0 for a in ARMS}
    for task, arms in sorted(by.items()):
        cost = {a: arms[a]["requests"]["cost_cached_usd"] for a in ARMS if a in arms}
        for a in cost:
            tot[a] += cost[a]
        save = 1 - cost["lean"] / cost["plain"] if cost.get("plain") else 0
        out.append("| %s | %.4f | %.4f | %.4f | %.4f | %.0f%% | %s |" % (
            task, cost.get("plain", 0), cost.get("mechanical", 0), cost.get("rules", 0), cost.get("lean", 0), save * 100,
            " / ".join(arms[a]["hidden"] or "-" for a in ARMS if a in arms)))
    if tot["plain"]:
        out.append("| **Total** | **%.4f** | **%.4f** | **%.4f** | **%.4f** | **%.0f%%** | |" % (
            tot["plain"], tot["mechanical"], tot["rules"], tot["lean"], (1 - tot["lean"] / tot["plain"]) * 100))
    unc = {a: sum(x[a]["requests"]["cost_uncached_usd"] for x in by.values() if a in x) for a in ARMS}
    ctx = {a: sum(x[a]["requests"]["last_context_tokens"] for x in by.values() if a in x) for a in ARMS}
    if unc["plain"]:
        out += ["", "Without prompt caching (cache expired, or a provider that caches less): plain $%.4f, "
                "mechanical $%.4f, rules only $%.4f, lean $%.4f; saving: rules only %.0f%%, lean %.0f%%. "
                "With caching, rules only saves %.0f%%. Context at the final turn, summed over tasks: "
                "plain %d, mechanical %d, rules only %d, lean %d tokens." % (
                    unc["plain"], unc["mechanical"], unc["rules"], unc["lean"], (1 - unc["rules"] / unc["plain"]) * 100,
                    (1 - unc["lean"] / unc["plain"]) * 100, (1 - tot["rules"] / tot["plain"]) * 100,
                    ctx["plain"], ctx["mechanical"], ctx["rules"], ctx["lean"])]
    out += ["", "Saving of lean vs plain by assumed model reasoning per turn (same in both arms):", "",
            "| Reasoning tokens per turn | " + " | ".join(str(r) for r in SENSITIVITY) + " |",
            "| --- |" + " ---: |" * len(SENSITIVITY)]
    for label, pick in (("All tasks", lambda t: True), ("big-file-fee-bug", lambda t: t == "big-file-fee-bug")):
        cells = []
        for r in SENSITIVITY:
            p = sum(a["plain"]["requests"]["sensitivity"][str(r)] for t, a in by.items() if pick(t) and "plain" in a)
            l = sum(a["lean"]["requests"]["sensitivity"][str(r)] for t, a in by.items() if pick(t) and "lean" in a)
            cells.append("%.0f%%" % ((1 - l / p) * 100) if p else "-")
        out.append("| %s | %s |" % (label, " | ".join(cells)))
    return "\n".join(out), tot


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tasks")
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--claude-bin", default="claude")
    ap.add_argument("--price-in", type=float, default=5.0, help="USD per million input tokens (default 5)")
    ap.add_argument("--price-out", type=float, default=25.0, help="USD per million output tokens (default 25)")
    ap.add_argument("--reasoning", type=float, default=300,
                    help="model reasoning tokens assumed per turn, same in every arm (default 300)")
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--out", default=os.path.join(common.BENCH, "evidence", "replay.json"))
    ap.add_argument("--keep", help="directory to keep request logs")
    args = ap.parse_args()
    if not shutil.which(args.claude_bin):
        ap.error("Claude Code executable not found: " + args.claude_bin)
    tasks = common.load_tasks([t for t in args.tasks.split(",")] if args.tasks else None)
    rows = []
    for task in tasks:
        for arm in args.arms.split(","):
            row = run_arm(task, arm, args, args.keep)
            rows.append(row)
            q = row["requests"]
            print("%-24s %-10s exit=%d reqs=%d in=%d out=%d $%.4f hidden=%s applied=%s" % (
                task["id"], arm, row["exit"], q["main_requests"], q["input_tokens"], q["output_tokens"],
                q["cost_cached_usd"], row["hidden"], row["solution_applied"]), flush=True)
    version = subprocess.run([args.claude_bin, "--version"], stdout=subprocess.PIPE, text=True).stdout.strip()
    table, tot = render(rows, args)
    print("\n" + table)
    with open(args.out, "w") as fh:
        json.dump(dict(claude_code=version, model=MODEL, price_in=args.price_in, price_out=args.price_out,
                       reasoning_per_turn=args.reasoning, rows=rows, totals=tot, table=table), fh, indent=1)
    ok = all(r["exit"] == 0 and r["hidden_pass"] and r["solution_applied"] and not r["tampered"] for r in rows)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
