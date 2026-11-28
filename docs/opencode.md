# OpenCode plugin: make a free model work like a careful senior

`adapters/opencode/codelander.js` turns OpenCode with a fast or free model (GLM-5.3 Flash, `opencode/glm-5.3-flash-free`) into a disciplined agent. It does not make a small model as smart as Opus. It removes the reasons small models lose on everyday tasks: stopping before running the tests, missing a promise in the docstring, drowning in noisy output, and getting lost in the repo. It makes no extra model calls unless a check is missing, and then at most three.

## Install

```bash
./install.sh opencode          # copies adapters/opencode/dist/codelander.js to ~/.config/opencode/plugins/
./install.sh cli               # optional: the `codelander` command, for headless runs
opencode                       # the TUI picks the plugin up; choose GLM-5.3 Flash Free with /models
codelander oc -m opencode/glm-5.3-flash-free "fix the failing invoice test"   # headless, with the proof gate
```

Or list it in `opencode.json`: `"plugin": ["file:///ABS/PATH/adapters/opencode/dist/codelander.js"]`, with options as `[["file:///...", {"maxNudges": 2}]]`.

## What it does

| Piece | Hook | Effect | Option |
| --- | --- | --- | --- |
| Process rules | `experimental.chat.system.transform` | Contract checklist before editing (every promise of the docstring/spec: edge cases, errors, ordering, rounding, time zones), reproduce, smallest complete fix, verify with tests plus an ad-hoc check for uncovered items, short report with the checklist | `rules` |
| Compact output | `tool.execute.after` (bash) | Output over 4 KB, including failing runs (exit code kept as `exit=N`): error lines with context and the summary tail; listings: first 60 lines and a count; full output saved to a private log whose path is shown. `cat`, `sed -n`, `git diff` and friends untouched | `compactBytes` |
| Read cache | `tool.execute.before` (read) | An identical re-read of an unchanged file range is refused once with a one-line note; repeating it goes through | `readCache` |
| Syntax check | `tool.execute.after` (edit, write, patch) | Python (AST parse), JSON, JS (`node --check`) checked locally after every edit; an error is appended to the tool result at once | `syntaxCheck` |
| Proof gate | `event` (`session.idle`) | Session ends with edits after the last passing check, or with a failing last check: the agent is sent back to run the tests and fix, at most `maxNudges` (3) times. TUI: sent directly. Headless: `codelander oc` continues the same session | `gate`, `maxNudges` |
| No subagents | `config` | `permission.task = "deny"` unless you set your own rule: subagents multiply requests on rate-limited free tiers | `disableTask` |

`CODELANDER=off` disables everything for one run. The plugin is one self-contained file generated from `adapters/opencode/{codelander,lib}.js` by `scripts/build_adapters.py` (OpenCode calls every export of a plugin file, so helpers live apart and are inlined).

## Verified

`python3 bench/opencode_bench.py replay` runs the real OpenCode (1.19.6) against `bench/mockopenai.py`, a scripted OpenAI-compatible model, on the invoice task: the model reads a file twice, runs a noisy failing command, writes a syntax error, writes the fix and claims done without testing. With the plugin every piece fires (rules in the system prompt, `task` tool gone, repeat read refused, failing output compacted, syntax error reported, proof gate sends the agent back, it runs the tests and reports verified) and the hidden tests pass 8/8; without it none fires. Average request size: 46.4 KB plain, 32.2 KB with the plugin. Node unit tests: `node --test tests/opencode/lib.test.mjs`; the Python and JS compaction give identical results on the same input (tested).

## Not yet measured: quality on a live free model

This sandbox cannot reach OpenCode Zen, Z.ai or OpenRouter, so how much closer the plugin brings GLM-5.3 Flash to a top model is not measured yet. Run it on your machine (free, needs only OpenCode):

```bash
python3 bench/opencode_bench.py live --model opencode/glm-5.3-flash-free --trials 3
```

It pairs plain OpenCode with OpenCode + Codelander on the same model, task and trial (9 tasks with hidden tests that target docstring edge cases), checks test tampering, and records requests and tokens from OpenCode's own events. A globally installed plugin is switched off in the plain arm. Free tiers are rate limited; the plugin's extra requests come only from the proof gate. Other providers: `--model zai/glm-5.3-flash --config-extra '{"provider": {...}}'`.

## Notes

The gate counts a check as passing only when a recognised test, build or type-check command exits 0 after the last edit. Ad-hoc `python3 -c` checks help the model but do not satisfy the gate. A task with no test command at all will use the nudges and then stop; the report must say NOT VERIFIED.
