# Codelander measurements

## 0.8.0 OpenCode plugin replay (mechanics)

`python3 bench/opencode_bench.py replay` runs the real OpenCode (1.19.6) against `bench/mockopenai.py` (scripted OpenAI-compatible model) on the invoice task. The script reads a file twice, runs a noisy failing command, writes a syntax error, writes the fix and claims done without testing. Raw numbers: [evidence/opencode-replay.json](evidence/opencode-replay.json).

| Check | Plain OpenCode | With the Codelander plugin |
| --- | --- | --- |
| rules in system | no | yes |
| subagent tool removed | no | yes |
| read cache blocked repeat | no | yes |
| failing run compacted | no | yes |
| syntax error reported | no | yes |
| gate nudge sent | no | yes |
| Requests | 6 | 8 (2 extra: the proof gate sent the agent back, it ran the tests) |
| Average request size | 46.4 KB | 32.2 KB |
| Hidden tests | 8/8 | 8/8 |

This verifies that every piece fires in the real harness. It does not measure quality on a live model: this sandbox cannot reach OpenCode Zen, Z.ai or OpenRouter. `python3 bench/opencode_bench.py live --model opencode/glm-5.3-flash-free --trials 3` pairs plain and plugin runs on a live model with hidden-test grading.

## 0.7.0 / 0.8.0 same-model replay (lean profile)

`python3 bench/replay.py` runs the real Claude Code (2.1.332 (Claude Code)) against a local stand-in for the Messages API (`bench/mockapi.py`). The model is a fixed script, so it is the same model in every arm by construction; the harness, the hooks, the tool calls and their real output decide what each request carries. Every request body is recorded and priced (cache write 1.25x, cache read 0.1x of input; example prices $5 / $25 per million input / output tokens; tokens estimated as bytes / 4 alike in every arm). Every run is graded with the task's hidden tests, the reference fix must be applied byte for byte, and test files are checked for tampering. Raw numbers: [evidence/replay.json](evidence/replay.json).

* **plain**: plain Claude Code on a typical careful-agent trajectory (list files; read README, changed files and tests whole; run tests; edit; rerun; `git diff`; long report, short narration before each call).
* **mechanical**: the same trajectory with the lean profile (trimmed tool set, no foreign MCP, rules, memory, compact output, quiet wrap of failing runs, read cache). Needs no change in model behaviour.
* **rules only**: no plugin and no lean flags; the rules as an appended prompt (what Codex, Cursor and other `AGENTS.md` agents get) and the lean trajectory, running checks through `q.py` itself.
* **lean**: the lean profile and a trajectory that follows its rules: same edits, same checks, reads of every changed definition and test, but ranges of big files, independent calls batched, no listing, narration or self-diff, short report.

| Task | Plain $ | Mechanical $ | Rules only $ | Lean $ | Lean saving | Hidden tests (plain / mechanical / lean / rules) |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| big-file-fee-bug | 0.3872 | 0.2804 | 0.1764 | 0.1080 | 72% | 4/4 / 4/4 / 4/4 / 4/4 |
| csv-dedupe-latest | 0.2172 | 0.1463 | 0.1654 | 0.1009 | 54% | 6/6 / 6/6 / 6/6 / 6/6 |
| invoice-rounding | 0.2263 | 0.1516 | 0.1721 | 0.1035 | 54% | 8/8 / 8/8 / 8/8 / 8/8 |
| multi-file-route-length | 0.2652 | 0.1829 | 0.2095 | 0.1328 | 50% | 5/5 / 5/5 / 5/5 / 5/5 |
| pagination-off-by-one | 0.2226 | 0.1479 | 0.1697 | 0.1011 | 55% | 11/11 / 11/11 / 11/11 / 11/11 |
| parse-duration-spec | 0.2107 | 0.1396 | 0.1598 | 0.0952 | 55% | 4/4 / 4/4 / 4/4 / 4/4 |
| retry-swallows-errors | 0.2235 | 0.1487 | 0.1706 | 0.1020 | 54% | 6/6 / 6/6 / 6/6 / 6/6 |
| sliding-window-limiter | 0.2256 | 0.1509 | 0.1723 | 0.1037 | 54% | 6/6 / 6/6 / 6/6 / 6/6 |
| ttl-lru-cache | 0.2236 | 0.1527 | 0.1715 | 0.1069 | 52% | 9/9 / 9/9 / 9/9 / 9/9 |
| **Total** | **2.2020** | **1.5010** | **1.5674** | **0.9542** | **57%** | |

Without prompt caching (cache expired, or a provider that caches less): plain $6.2844, mechanical $3.5265, rules only $3.7017, lean $1.9006; saving: rules only 41%, lean 70%. With caching, rules only saves 29%. Context at the final turn, summed over tasks: plain 160227, mechanical 86289, rules only 137379, lean 64052 tokens.

Saving of lean vs plain by assumed model reasoning per turn (same in both arms):

| Reasoning tokens per turn | 0 | 300 | 1000 | 3000 |
| --- | ---: | ---: | ---: | ---: |
| All tasks | 63% | 57% | 50% | 43% |
| big-file-fee-bug | 79% | 72% | 62% | 48% |

On the large-context task (1,520-line module, 300-line test log) lean costs 72% less with caching and 80% less without ($1.087 to $0.220); the context at the last turn falls from 37.8k to 7.8k tokens. Failing runs matter: Claude Code routes a non-zero exit through PostToolUseFailure, which cannot change output, so the quiet wrap (PreToolUse `updatedInput`) runs known test and build commands through `q.py`; the failing log above went from 10,039 to 795 bytes with the test name, file, line, assertion and summary intact.

Assumed model reasoning per turn: 300 tokens, identical in every arm. This replay does not measure a live model's choices; it measures what the harness sends for given choices. A live paired run (`python3 bench/run.py --same-model --model claude-opus-5-5`, needs `ANTHROPIC_API_KEY`) is still to be done. The plain baseline loads no MCP servers or skills (empty home), so real setups with them save more on the fixed prefix. Codex and other non-Claude harnesses were not measured.

## 0.6.0 fixed-model Opus profile (as published)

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
