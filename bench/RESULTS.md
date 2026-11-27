# Codelander measurements

## 0.6.0 fixed-model Opus profile

Local hook replay on big-file-fee-bug, using the same project and the real test runner:

| Payload | Original bytes | Compact bytes |
| --- | ---: | ---: |
| Codelander session-start instructions and project summary | 5,948 | 1,109 |
| Failed test run, stdout and stderr combined | 11,056 | 959 |
| Passing reference run, stdout and stderr combined | 10,600 | 503 |

The session comparison uses the previous full Codelander instructions as its baseline. Plain Opus carries no Codelander session instructions. The test comparison replays both logs as PostToolUse inputs. In Claude Code a failed tool call uses PostToolUseFailure and retains its normal output. The failing-log row measures the reducer in isolation. The test comparison uses the unmodified test output as its baseline. Both original logs were recovered byte for byte and the failure diagnostics reached the caller intact. Temporary path lengths affect byte counts. Reproduce with `python3 bench/measure_opus.py` and inspect [the captured measurements](evidence/opus-local.json).

Live Opus usage, elapsed time, cost savings and task quality under this profile await a run with authenticated Claude Code. The previously reported 97.3% applies to the cross-model pilot below.

## 0.5.0 measurements

Measured locally with Python 3.12.14 on the bundled big-file-fee-bug project. Byte counts include the complete command output delivered to the caller.

| Operation | Full bytes | Returned bytes |
| --- | ---: | ---: |
| Read legacy/rates.py or select its apply_fee definition | 48,530 | 406 |
| Return the failing visible test log or replay that log through the quiet runner | 11,056 | 1,192 |

The selected definition occupies lines 762–770. The symbol output includes the location and the source text. The quiet runner preserved exit status 1 and the failure summary. Temporary paths and unittest timings can change log sizes on another machine. These measurements cover the two payloads only. Installation, discovery, model reasoning and other turns are outside the byte counts.

Run `python3 bench/measure_local.py` from the extracted directory. The [observed counters and source fingerprints](evidence/local.json) are included.

## Fixture and release checks

Across nine tasks the untouched projects passed 11 of 59 hidden checks. The supplied reference implementations passed all 59. Each reference solution passed its available visible checks. Run `python3 bench/selftest.py` to reproduce the [per-task counts](evidence/tasks.txt). The reference implementations are bundled fixtures.

## Nine-task Claude pilot from 0.4

In the nine-task Claude pilot, the project maintainer reports a total cost of $3.53 for Opus 5.5 and $0.095 for Haiku 5.5 with Codelander rules. That is a **97.3% reduction in cost**. Each configuration ran once per task. Claude Code plugin hooks were inactive during this pilot. The maintainer confirmed both amounts; the ZIP contains the summary table only.

## Provider runs for 0.5

The attempted same-model Codex comparison stopped during CLI initialization with a read-only filesystem error. Neither arm returned usage. Cursor and Claude Code had no executable configured here. No live model cost, token reduction or model accuracy is reported for this release.

The earlier Claude pilot tables are preserved in [the 0.4 archive](PILOTS-v0.4.md). The paired Codex runner records the usage counters returned by the CLI; see [benchmark instructions](README.md).
