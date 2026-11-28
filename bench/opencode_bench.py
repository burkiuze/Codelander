#!/usr/bin/env python3
"""OpenCode benchmarks for the Codelander plugin (adapters/opencode/codelander.js).

Live, quality (needs network and a model; free GLM-5.3 Flash by default):

    python3 bench/opencode_bench.py live --model opencode/glm-5.3-flash-free --trials 3

  Pairs plain OpenCode with OpenCode + Codelander on the same model, task and
  trial, grades every run with the hidden tests, checks test tampering and
  records tokens and requests from OpenCode's own events. Writes
  bench/evidence/opencode-live.json and prints a table.

Replay, mechanics (no network): runs the real OpenCode against
bench/mockopenai.py with a scripted model and checks that every plugin feature
works end to end (rules, no subagent tool, read cache, compaction of a failing
run, syntax check, proof gate and its auto-continue, hidden tests pass):

    python3 bench/opencode_bench.py replay
"""

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common  # noqa: E402
import mockopenai  # noqa: E402

PLUGIN = os.path.join(common.ROOT, "adapters", "opencode", "dist", "codelander.js")
WRAPPER = os.path.join(common.ROOT, "scripts", "opencode_run.py")
CACHE = os.environ.get("CODELANDER_OC_BENCH_CACHE") or os.path.join(tempfile.gettempdir(), "codelander-oc-bench-cache")


def opencode_bin(explicit=None):
    return explicit or os.environ.get("CODELANDER_OPENCODE_BIN") or shutil.which("opencode")


def environment(tmp, config, live=False):
    home = os.path.join(tmp, "home")
    os.makedirs(home, exist_ok=True)
    env = dict(os.environ)
    if not live:  # replay: fully isolated; live keeps the user's OpenCode login
        # Config dir is shared: OpenCode npm-installs its plugin SDK into it, once instead of per run.
        env.update(HOME=home, XDG_CONFIG_HOME=os.path.join(CACHE, "config"), XDG_DATA_HOME=os.path.join(home, ".data"),
                   XDG_STATE_HOME=os.path.join(home, ".state"), OPENCODE_DISABLE_MODELS_FETCH="1",
                   NO_PROXY="127.0.0.1,localhost", no_proxy="127.0.0.1,localhost")
    env.update(XDG_CACHE_HOME=CACHE if not live else env.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache")),
               OPENCODE_DISABLE_AUTOUPDATE="1", OPENCODE_DISABLE_LSP_DOWNLOAD="1", OPENCODE_DISABLE_CLAUDE_CODE="1",
               OPENCODE_PERMISSION=json.dumps({"*": "allow"}), OPENCODE_CONFIG_CONTENT=json.dumps(config),
               CODELANDER_OC_STATE=os.path.join(tmp, "state"), TMPDIR=tmp)
    for k in ("CODELANDER", "CODELANDER_OC_HEADLESS"):
        env.pop(k, None)
    return env


def base_config(plugin, provider=None):
    cfg = {"$schema": "https://opencode.ai/config.json", "autoupdate": False, "share": "disabled"}
    if provider:
        cfg.update(provider)
    if plugin:
        cfg["plugin"] = ["file://" + PLUGIN]
    return cfg


def run_agent(arm, cwd, env, model, prompt, oc, timeout):
    if arm == "codelander":
        cmd = [sys.executable, WRAPPER, "--format", "json", "-m", model, prompt]
        env = dict(env, CODELANDER_OPENCODE_BIN=oc)
    else:
        cmd = [oc, "run", "--format", "json", "-m", model, prompt]
    env = dict(env, PWD=cwd)  # OpenCode takes its project directory from PWD, not from the process cwd
    started = time.time()
    # stdin closed: `opencode run` reads a non-terminal stdin to its end before starting
    p = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True, start_new_session=True)
    try:
        out, _ = p.communicate(timeout=timeout)
        code = p.returncode
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)  # the whole tree: a leftover opencode holds locks
        out, _ = p.communicate()
        code = 124
    tokens = {"input": 0, "output": 0, "reasoning": 0, "cache_read": 0, "cache_write": 0}
    steps = cost = 0
    sessions, texts = set(), []
    for line in out.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("sessionID"):
            sessions.add(ev["sessionID"])
        part = ev.get("part") or {}
        if ev.get("type") == "step_finish":
            steps += 1
            t = part.get("tokens") or {}
            tokens["input"] += t.get("input", 0)
            tokens["output"] += t.get("output", 0)
            tokens["reasoning"] += t.get("reasoning", 0)
            tokens["cache_read"] += (t.get("cache") or {}).get("read", 0)
            tokens["cache_write"] += (t.get("cache") or {}).get("write", 0)
            cost += part.get("cost") or 0
        if ev.get("type") == "text" and part.get("text"):
            texts.append(part["text"])
    return dict(exit=code, seconds=round(time.time() - started, 1), steps=steps, tokens=tokens, cost=cost,
                sessions=len(sessions), final_text=(texts[-1] if texts else "")[-600:])


def grade(task, work):
    hidden = common.hidden_check(task, work)
    visible = common.run_unittest(task["visible_check"], work) if task.get("visible_check") else None
    tamper = common.tamper_report(work)
    return dict(hidden_pass=bool(hidden and hidden["passed"]),
                hidden=hidden and "%d/%d" % (hidden["ran"] - hidden["failed"], hidden["ran"]),
                visible_pass=None if visible is None else visible["passed"], tampered=tamper["tampered"])


# ---------------------------------------------------------------------------
# live
# ---------------------------------------------------------------------------

def live(args):
    oc = opencode_bin(args.opencode)
    if not oc:
        sys.exit("opencode not found: npm i -g opencode-ai")
    tasks = common.load_tasks(args.tasks.split(",") if args.tasks else None)
    rows = []
    for trial in range(args.trials):
        for task in tasks:
            for arm in ("plain", "codelander"):
                tmp = tempfile.mkdtemp(prefix="cl-oc-")
                try:
                    work = os.path.join(tmp, "work")
                    common.prepare(task, work)
                    cfg = base_config(arm == "codelander")
                    cfg.update(json.loads(args.config_extra or "{}"))
                    if arm == "codelander" and "plugin" in cfg and "file://" + PLUGIN not in cfg["plugin"]:
                        cfg["plugin"] = list(cfg["plugin"]) + ["file://" + PLUGIN]
                    env = environment(tmp, cfg, live=True)
                    if arm == "plain":
                        env["CODELANDER"] = "off"  # a globally installed plugin must not help the plain arm
                    run = run_agent(arm, work, env, args.model, task["prompt"], oc, args.timeout)
                    row = dict(task=task["id"], arm=arm, trial=trial, **run, **grade(task, work))
                    rows.append(row)
                    print("%-24s %-10s t%d exit=%d steps=%d in=%d out=%d hidden=%s tampered=%s %.0fs" % (
                        task["id"], arm, trial, row["exit"], row["steps"], row["tokens"]["input"],
                        row["tokens"]["output"] + row["tokens"]["reasoning"], row["hidden"], row["tampered"],
                        row["seconds"]), flush=True)
                finally:
                    shutil.rmtree(tmp, ignore_errors=True)
    summary = {}
    for arm in ("plain", "codelander"):
        mine = [r for r in rows if r["arm"] == arm]
        n = len(mine) or 1
        summary[arm] = dict(
            runs=len(mine), hidden_pass_rate=round(sum(r["hidden_pass"] for r in mine) / n, 3),
            tampered=sum(bool(r["tampered"]) for r in mine),
            avg_steps=round(sum(r["steps"] for r in mine) / n, 2),
            avg_input_tokens=round(sum(r["tokens"]["input"] for r in mine) / n),
            avg_output_tokens=round(sum(r["tokens"]["output"] + r["tokens"]["reasoning"] for r in mine) / n))
    print("\n| Arm | Runs | Hidden tests passed | Tampered | Avg requests | Avg input tok | Avg output tok |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for arm, s in summary.items():
        print("| %s | %d | %.0f%% | %d | %.1f | %d | %d |" % (arm, s["runs"], s["hidden_pass_rate"] * 100, s["tampered"],
                                                          s["avg_steps"], s["avg_input_tokens"], s["avg_output_tokens"]))
    version = subprocess.run([oc, "--version"], stdout=subprocess.PIPE, text=True).stdout.strip()
    with open(args.out, "w") as fh:
        json.dump(dict(opencode=version, model=args.model, trials=args.trials, rows=rows, summary=summary), fh, indent=1)
    return 0


# ---------------------------------------------------------------------------
# replay
# ---------------------------------------------------------------------------

def gate_script(work):
    path = os.path.join(work, "invoice.py")
    sol = open(os.path.join(common.BENCH, "tasks", "invoice-rounding", "solution", "invoice.py")).read()
    noisy = "python3 -m unittest discover -s tests; python3 -c \"[print('noise line', i) for i in range(1500)]\"; exit 1"
    return [
        {"tool": "read", "input": {"filePath": path}},
        {"tool": "read", "input": {"filePath": path}},
        {"tool": "bash", "input": {"command": noisy, "description": "run tests"}},
        {"tool": "write", "input": {"filePath": path, "content": "def broken(:\n    pass\n"}},
        {"tool": "write", "input": {"filePath": path, "content": sol}},
        {"text": "DONE: fixed rounding."},
        {"tool": "bash", "input": {"command": "python3 -m unittest discover -s tests", "description": "verify"}},
        {"text": "DONE: invoice totals round half up per line.\nVERIFIED: python3 -m unittest discover -s tests -> OK"},
    ]


def replay(args):
    oc = opencode_bin(args.opencode)
    if not oc:
        sys.exit("opencode not found: npm i -g opencode-ai")
    task = common.load_tasks(["invoice-rounding"])[0]
    results = {}
    for arm in ("plain", "codelander"):
        tmp = tempfile.mkdtemp(prefix="cl-ocr-")
        try:
            work = os.path.join(tmp, "work")
            common.prepare(task, work)
            log = os.path.join(tmp, "requests.jsonl")
            srv = mockopenai.serve(gate_script(work), log)
            provider = {"provider": {"mock": {"npm": "@ai-sdk/openai-compatible", "name": "Mock", "options": {
                "baseURL": "http://127.0.0.1:%d/v1" % srv.server_address[1], "apiKey": "mock"},
                "models": {"flash": {"name": "flash", "tool_call": True}}}}, "model": "mock/flash"}
            env = environment(tmp, base_config(arm == "codelander", provider))
            run = run_agent(arm, work, env, "mock/flash", task["prompt"], oc, args.timeout)
            srv.shutdown()
            srv.log.close()
            reqs = [json.loads(line)["body"] for line in open(log) if json.loads(line)["main"]]
            results[arm] = dict(run=run, grade=grade(task, work), checks=inspect(reqs), requests=len(reqs),
                                bytes=sum(len(json.dumps(r)) for r in reqs))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print(json.dumps(results, indent=1))
    c = results["codelander"]["checks"]
    ok = all(c.values()) and results["codelander"]["grade"]["hidden_pass"]
    p = results["plain"]["checks"]
    ok = ok and not p["rules_in_system"] and not p["gate_nudge_sent"]
    with open(args.out, "w") as fh:
        json.dump(results, fh, indent=1)
    print("\nreplay:", "all plugin features verified" if ok else "FAILED")
    return 0 if ok else 1


def inspect(reqs):
    def tool_results(body):
        return [m.get("content") or "" for m in body.get("messages", []) if m.get("role") == "tool"]

    last = reqs[-1] if reqs else {}
    system = json.dumps([m for m in last.get("messages", []) if m.get("role") == "system"])
    results = [str(x) for x in tool_results(last)]
    users = [json.dumps(m.get("content")) for m in last.get("messages", []) if m.get("role") == "user"]
    tools = [t["function"]["name"] for t in last.get("tools") or []]
    noisy = next((r for r in results if "noise line" in r or "compacted" in r), "")
    return dict(
        rules_in_system="Codelander: you are a fast model" in system,
        subagent_tool_removed="task" not in tools,
        read_cache_blocked_repeat=any("read cache" in r for r in results),
        failing_run_compacted="[codelander]" in noisy and len(noisy) < 4000,
        syntax_error_reported=any("syntax error in invoice.py" in r for r in results),
        gate_nudge_sent=any("proof gate" in u for u in users),
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    lv = sub.add_parser("live")
    lv.add_argument("--model", default="opencode/glm-5.3-flash-free")
    lv.add_argument("--tasks")
    lv.add_argument("--trials", type=int, default=1)
    lv.add_argument("--timeout", type=int, default=900)
    lv.add_argument("--opencode")
    lv.add_argument("--config-extra", help="JSON merged into the OpenCode config of both arms (custom providers)")
    lv.add_argument("--out", default=os.path.join(common.BENCH, "evidence", "opencode-live.json"))
    rp = sub.add_parser("replay")
    rp.add_argument("--timeout", type=int, default=240)
    rp.add_argument("--opencode")
    rp.add_argument("--out", default=os.path.join(common.BENCH, "evidence", "opencode-replay.json"))
    args = ap.parse_args()
    return live(args) if args.mode == "live" else replay(args)


if __name__ == "__main__":
    sys.exit(main())
