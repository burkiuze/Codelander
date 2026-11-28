#!/usr/bin/env python3
"""q: run a command and print only what an agent needs to see.

    python3 q.py -- npm test
    python3 q.py --max 80 -- pytest -x
    python3 q.py "make build && make test"      # one string runs through the shell

Short output is printed as-is. Long output is reduced to: a header with the
exit code, failure/error lines with a little context, and the tail (where test
runners print their summary). ANSI colors, progress-bar redraws and runs of
identical lines are collapsed. The exit code of the command is preserved, so
the agent still sees a failure as a failure.
"""

import argparse
import os
import re
import subprocess
import sys
import tempfile
import time

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07")
SIGNAL_RE = re.compile(
    r"(error|fail|failed|failure|exception|traceback|panic|fatal|assert|expected|received|"
    r"cannot|can't|unable|undefined|not found|no such|denied|segmentation|warning:|"
    r"^E\s|^FAIL|^ERROR|✕|✖|✗|×|not ok\b|^\s*at .+:\d+|File \".+\", line \d+|:\d+:\d+: )",
    re.IGNORECASE,
)
SUMMARY_RE = re.compile(
    r"(\b\d+ (passed|failed|errors?|skipped|tests?|examples?|failures?)\b|^Ran \d+ tests?|^(OK|FAILED)\b|"
    r"Tests?:\s|Test Suites?:|test result:|^ok\s|^FAIL\s|^PASS\s|Summary|exit code)",
    re.IGNORECASE,
)


def clean(raw):
    text = ANSI_RE.sub("", raw.replace("\r\n", "\n"))
    lines = []
    for line in text.split("\n"):
        if "\r" in line:
            line = line.rsplit("\r", 1)[-1]
        lines.append(line.rstrip())
    while lines and not lines[-1]:
        lines.pop()
    out, prev, reps = [], None, 0
    for line in lines:
        if line == prev:
            reps += 1
            continue
        if reps:
            out.append("  … (previous line repeated %d more times)" % reps)
        out.append(line)
        prev, reps = line, 0
    if reps:
        out.append("  … (previous line repeated %d more times)" % reps)
    return out


def reduce(lines, max_lines, tail):
    if len(lines) <= max_lines:
        return lines
    tail = min(tail, max_lines // 2)
    body_end = len(lines) - tail
    keep = set(range(body_end, len(lines)))
    budget = max_lines - tail
    for i in range(body_end):
        if SIGNAL_RE.search(lines[i]) or SUMMARY_RE.search(lines[i]):
            for j in (i - 1, i, i + 1, i + 2):
                if 0 <= j < body_end and j not in keep and budget > 0:
                    keep.add(j)
                    budget -= 1
        if budget <= 0:
            break
    out, last = [], -1
    for i in sorted(keep):
        if i != last + 1:
            out.append("  … (%d lines omitted)" % (i - last - 1))
        out.append(lines[i])
        last = i
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="q", description=__doc__.split("\n\n")[0])
    ap.add_argument("--max", type=int, default=60, help="max lines to print (default 60)")
    ap.add_argument("--tail", type=int, default=15, help="always keep this many final lines (default 15)")
    ap.add_argument("--timeout", type=int, default=900, help="seconds before the command is killed (default 900)")
    ap.add_argument("--log", action="store_true", help="when output is reduced, keep the full output in a private log file")
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    args = ap.parse_args(argv)
    cmd = args.cmd[1:] if args.cmd[:1] == ["--"] else args.cmd
    if not cmd:
        ap.error("no command given")
    shell = len(cmd) == 1
    started = time.time()
    try:
        proc = subprocess.run(
            cmd[0] if shell else cmd,
            shell=shell,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=args.timeout,
        )
        code, raw = proc.returncode, proc.stdout.decode("utf-8", errors="replace")
    except subprocess.TimeoutExpired as exc:
        code, raw = 124, (exc.output or b"").decode("utf-8", errors="replace") + "\n[q] timed out after %ss" % args.timeout
    except FileNotFoundError as exc:
        code, raw = 127, "[q] command not found: %s" % exc.filename
    lines = clean(raw)
    shown = reduce(lines, args.max, args.tail)
    where = ""
    if args.log and shown != lines:
        fd, path = tempfile.mkstemp(prefix="codelander-out-", suffix=".log")
        with os.fdopen(fd, "wb") as fh:
            fh.write(raw.encode("utf-8"))
        where = " full=%s" % path
    sys.stdout.write("exit=%d lines=%d time=%.1fs%s\n" % (code, len(lines), time.time() - started, where))
    if shown:
        sys.stdout.write("\n".join(shown) + "\n")
    sys.stdout.flush()
    return code


if __name__ == "__main__":
    sys.exit(main())
