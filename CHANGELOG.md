# Changelog

## 0.8.0

- OpenCode plugin (`adapters/opencode/`, `./install.sh opencode`) for fast and free models such as GLM-5.3 Flash: process rules with a contract checklist, compaction of long and failing bash output (OpenCode lets a plugin change failing output too), read cache, local syntax check after edits (Python, JSON, JS), proof gate with auto-continue (at most 3 nudges), subagent tool denied by default. Shared state, so a plugin OpenCode creates twice or that is installed twice acts once. One self-contained generated file (`dist/codelander.js`).
- `codelander oc ...`: headless `opencode run` that continues the session when the proof gate asks.
- `bench/opencode_bench.py`: `replay` verifies every plugin feature in the real OpenCode against `bench/mockopenai.py`; `live` pairs plain and plugin runs on a live model with hidden-test grading. `bench/replay.py` gains a `rules` arm (rules only, no hooks: what Codex and Cursor get): 29% cheaper with caching, 41% without.
- `q.py`: errors, tracebacks and test summaries are kept before warnings when the line budget is tight (90 distinct `warning:` lines used to hide the one `FAIL:` line); `--max` now bounds the printed lines including the "omitted" markers; output is capped at `--max-bytes` (16000; one line at most a quarter of it), with a visible `[N bytes omitted]` marker, whole UTF-8 characters, and `--log` keeping the full output; short successful output is printed byte for byte with no header (failures, time-outs and missing commands keep the `exit=N` header and their diagnostics). The OpenCode plugin's compaction follows the same priority (parity tested).
- Skill rules: do not duplicate a test that already catches a bug; for a critical edge case no test covers, add one small permanent regression test that fails before the fix and passes after (SKILL.md, lean profile, generated adapters).

## 0.7.0

Same model, smaller bill. Measured with real Claude Code: 57% cheaper with caching, 70% without (72% / 80% on the large-context task), on the bundled tasks, all hidden tests passing (bench/RESULTS.md).

- `codelander lean --model <ID>`: fixed-model profile for any Claude model (Opus, Sonnet, Fable, ...). Trims the built-in tool set (`--tools`), skips foreign MCP servers (`--strict-mcp-config`), loads short model-agnostic rules. `codelander opus` stays as an alias.
- Compact output for every Bash command, not only test runs, and in every profile: builds, installs, linters and searches shrink to errors + summary or head + count; `cat`/`sed -n`/`git diff` and friends are never touched; full output kept in a private log. Registered in `hooks/hooks.json` (it previously ran only through the Opus launcher's `--settings`). Power `compact`.
- Quiet wrap (`hooks/quiet_wrap.py`): failing commands go through PostToolUseFailure, which cannot change output; known test/build/lint/install commands are rewritten via `updatedInput` to run through `q.py --log` (exit code kept, full log saved). The proof gate and `is_verification` see through the wrapper. On in the lean profile, `CODELANDER_WRAP=on` elsewhere.
- `q.py --log`: keep the full output in a private log when reducing.
- Read cache: an identical Read of an unchanged file already in context is skipped once; reset on startup, `/clear` and compaction. Power `readcache`.
- `codelander q -- <cmd>`: the quiet runner from the CLI, for Codex/GPT and other agents without hooks. Codex/Cursor rules teach it.
- `bench/replay.py` + `bench/mockapi.py`: same-model cost replay through the real Claude Code with hidden-test grading. `bench/run.py --same-model` pairs live runs (lean flags only on the Codelander arm).
- Repository repairs: added the missing `.claude-plugin/plugin.json` and `marketplace.json` (the plugin could not load without them), `README.md`, the `csv-dedupe-latest` starter code and hidden tests, the `big-file-fee-bug` reference solution, and executable bits. `bench/selftest.py` reproduces the published 11/59 before, 59/59 after.
- The Cursor installer recognises the 0.6 rule when upgrading.
