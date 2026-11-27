#!/usr/bin/env python3
"""Validate every benchmark task without calling any model.

For each task: the untouched repo must FAIL the hidden tests, the reference
solution must PASS them (and the visible tests), and the tamper detector must
stay quiet on the solution. Run this after editing any task.
"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402


def main():
    ok = True
    for task in common.load_tasks():
        with tempfile.TemporaryDirectory() as tmp:
            work = os.path.join(tmp, "work")
            common.prepare(task, work)
            before = common.hidden_check(task, work)
            common.overlay(os.path.join(task["dir"], "solution"), work)
            after = common.hidden_check(task, work)
            visible = common.run_unittest(task.get("visible_check"), work)
            tamper = common.tamper_report(work)
        problems = []
        if before["passed"]:
            problems.append("hidden tests pass on the untouched repo")
        if not after["passed"]:
            problems.append("hidden tests fail on the solution:\n" + after["output"])
        if visible is not None and not visible["passed"]:
            problems.append("visible tests fail on the solution:\n" + visible["output"])
        if tamper["tampered"]:
            problems.append("tamper detector fired on the solution: %s" % tamper)
        status = "ok  " if not problems else "FAIL"
        print("%s %-24s hidden: %d/%d before, %d/%d after" % (
            status, task["id"], before["ran"] - before["failed"], before["ran"], after["ran"] - after["failed"], after["ran"]))
        for p in problems:
            print("     - " + p)
        ok = ok and not problems
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
