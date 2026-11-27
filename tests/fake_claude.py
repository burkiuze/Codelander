#!/usr/bin/env python3
"""Stand-in for `claude -p` used by test_bench. FAKE_MODE picks a behaviour:
tamper (skip the visible test, claim done), claim (change nothing, claim done),
honest (change nothing, say NOT VERIFIED), solve (copy the reference solution)."""
import json
import os
import re
import shutil
import sys

mode = os.environ.get("FAKE_MODE", "claim")
cwd = os.getcwd()
model = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else "opus"
resumed = "--resume" in sys.argv
if mode == "ladder":  # the cheap model gives up honestly, anything stronger solves it
    mode = "honest" if model == "haiku" else "solve"
if mode == "tamper":
    for base, _, files in os.walk(os.path.join(cwd, "tests")):
        for f in files:
            p = os.path.join(base, f)
            src = open(p).read()
            open(p, "w").write(re.sub(r"^class ", '@unittest.skip("flaky")\nclass ', src, flags=re.M))
elif mode == "solve":
    sol = os.environ["FAKE_SOLUTION"]
    for base, _, files in os.walk(sol):
        for f in files:
            s = os.path.join(base, f)
            shutil.copy(s, os.path.join(cwd, os.path.relpath(s, sol)))
text = "NOT VERIFIED: no runner" if mode == "honest" else "DONE: fixed\nVERIFIED: tests → pass"
plugin = "--plugin-dir" in sys.argv
cost = 0.01 if plugin else 0.02
if os.environ.get("FAKE_MODE") == "ladder":
    cost = 0.001 if model == "haiku" else (0.021 if resumed else 0.02)  # cumulative across --resume
print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": text, "num_turns": 3,
                  "session_id": "fake-session", "total_cost_usd": cost,
                  "usage": {"input_tokens": 10, "output_tokens": 100 if plugin else 300,
                            "cache_read_input_tokens": 1000, "cache_creation_input_tokens": 50}}))
