#!/usr/bin/env python3
"""q: run a command and print only what an agent needs to see.

    python3 q.py -- npm test
    python3 q.py --max 80 -- pytest -x
    python3 q.py "make build && make test"      # one string runs through the shell

Short successful output is printed as-is, with no header. Otherwise the
output starts with a header (exit code, line count, time, and with --log the
path of the full output) and long output is reduced to: errors, tracebacks and
test summaries with a little context first, then other signals such as
warnings, then the tail (where test runners print their summary). Output is
also capped at --max-bytes; a cut inside a line is marked "[N bytes omitted]"
and never splits a UTF-8 character. ANSI colors, progress-bar redraws and runs
of identical lines are collapsed. The exit code of the command is preserved,
so the agent still sees a failure as a failure.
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
# Lines that decide what went wrong; they are kept before plain signals such as warnings.
CRITICAL_RE = re.compile(
    r"(error|fail|failed|failure|exception|traceback|panic|fatal|assert|segmentation|"
    r"^E\s|^FAIL|^ERROR|✕|✖|✗|×|not ok\b|^\s*at .+:\d+|File \".+\", line \d+)",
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
    critical = [i for i in range(body_end) if CRITICAL_RE.search(lines[i]) or SUMMARY_RE.search(lines[i])]
    chosen = set(critical)
    signal = [i for i in range(body_end) if i not in chosen and SIGNAL_RE.search(lines[i])]
    # Every critical line first, then its context, then plain signals with theirs.
    order = []
    for picks in ([(i,) for i in critical], [(i - 1, i + 1, i + 2) for i in critical],
                  [(i - 1, i, i + 1, i + 2) for i in signal]):
        for group in picks:
            for j in group:
                if budget > 0 and 0 <= j < body_end and j not in keep:
                    keep.add(j)
                    order.append(j)
                    budget -= 1
    out = render(lines, keep)
    while len(out) > max_lines and order:  # "… omitted" markers count too: drop the lowest-priority picks
        keep.discard(order.pop())
        out = render(lines, keep)
    return out


def render(lines, keep):
    out, last = [], -1
    for i in sorted(keep):
        if i != last + 1:
            out.append("  … (%d lines omitted)" % (i - last - 1))
        out.append(lines[i])
        last = i
    return out


def cut(text, limit):
    """At most about `limit` bytes of text: head and tail, a visible marker, whole UTF-8 characters."""
    data = text.encode("utf-8")
    if len(data) <= limit:
        return text
    head = data[: limit * 2 // 3].decode("utf-8", errors="ignore")
    tail = data[len(data) - limit // 3:].decode("utf-8", errors="ignore")
    omitted = len(data) - len(head.encode("utf-8")) - len(tail.encode("utf-8"))
    return "%s … [%d bytes omitted] … %s" % (head, omitted, tail)


def cap(lines, max_bytes):
    """Lines within max_bytes in total. A single line may use at most a quarter of it."""
    per_line = max(200, max_bytes // 4)
    lines = [cut(line, per_line) for line in lines]
    if sum(len(line.encode("utf-8")) + 1 for line in lines) <= max_bytes:
        return lines
    return cut("\n".join(lines), max_bytes).split("\n")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="q", description=__doc__.split("\n\n")[0])
    ap.add_argument("--max", type=int, default=60, help="max lines to print (default 60)")
    ap.add_argument("--tail", type=int, default=15, help="always keep this many final lines (default 15)")
    ap.add_argument("--max-bytes", type=int, default=16000, help="max bytes of output to print (default 16000)")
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
    shown = cap(reduce(lines, args.max, args.tail), max(1000, args.max_bytes))
    where = ""
    if args.log and shown != lines:
        fd, path = tempfile.mkstemp(prefix="codelander-out-", suffix=".log")
        with os.fdopen(fd, "wb") as fh:
            fh.write(raw.encode("utf-8"))
        where = " full=%s" % path
    if code != 0 or shown != lines:
        sys.stdout.write("exit=%d lines=%d time=%.1fs%s\n" % (code, len(lines), time.time() - started, where))
    if shown:
        sys.stdout.write("\n".join(shown) + "\n")
    sys.stdout.flush()
    return code


if __name__ == "__main__":
    sys.exit(main())
