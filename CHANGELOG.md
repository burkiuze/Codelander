# Changelog

## 0.4.0

- Rules: new **contract** steps. Read the full contract (docstring, signature, README, task) of everything you touch; make every promise in a changed function hold, including ones the task didn't mention; turn each documented behaviour into a check; review the diff once before reporting. Rules are 22% shorter (5.7k characters) despite the additions.
- Three harder benchmark tasks: `multi-file-route-length`, `ttl-lru-cache`, `sliding-window-limiter`.
- Pilot 2 (`bench/RESULTS.md`): Haiku 5.5 + Codelander 59/59 hidden tests vs Opus 5.5 58/59, at about 3% of the list-price cost.

## 0.3.0

- **Auto**: cheapest model that can prove it. `codelander auto on|off` sets Claude Code's default model to Haiku and restores it; `codelander-expert` (Opus) and `codelander-scout` (Haiku) subagents; `codelander run` model ladder (haiku → sonnet → opus) for headless and CI, escalating on errors, non-DONE reports or a failing check.
- Benchmark condition `codelander-auto` (escalation uses only the task's visible tests).
- Pilot results in `bench/RESULTS.md`: Haiku 5.5 + Codelander matched Opus 5.5 on 38/39 hidden tests across six tasks.

## 0.2.0

- **Codelander Memory**: a per-project map of every file (summary, symbols, line ranges) plus notes that go stale when the file changes. One folder per project under `~/.codelander/memory/`. `mem.py find/show/note/refresh`, `/codelander:remember`.
- **Read gate**: the first whole-file read of a large, mapped, unchanged file returns its map instead; repeating the read goes through.
- **Guard** hook: denies catastrophic commands, asks before destructive ones and before printing secrets, denies adding skip/only markers to tests, asks before removing assertions, denies writing credentials into source files.
- **Proof gate** hook: a turn that changed code can't end on "done" without a check after the last edit; cited `VERIFIED` commands must have actually run.
- **Quiet runner** `q.py`: keeps failures, errors and the summary of long command output, preserves the exit code.
- Rules rewritten around three laws; `full`, `ultra`, `off` modes; report block.
- `codelander` CLI: `status`, `on/off <power>`, `mode`, `mem`, `doctor`.
- Benchmark harness: 6 tasks with hidden tests, fake-done and test-tampering metrics, three conditions.
- Adapters for Codex/AGENTS.md readers and Cursor, generated from `SKILL.md`.

## 0.1.0

- First skill: terse output, verify before done, report block.
