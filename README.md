<p align="center">
  <img src="docs/codelander-hero.png" width="720" alt="Codelander">
</p>

<h1 align="center">Codelander</h1>

<p align="center"><b>Same work or better, 97% cheaper in our pilot. Codelander lets a small model do the job right, and proves it.</b></p>

<p align="center">
  <a href="LICENSE"><img alt="MIT" src="https://img.shields.io/badge/license-MIT-blue"></a>
  <img alt="Python 3.8+" src="https://img.shields.io/badge/python-3.8%2B-3776ab">
  <img alt="Claude Code plugin" src="https://img.shields.io/badge/Claude%20Code-plugin-d97757">
  <img alt="Codex, Cursor, AGENTS.md" src="https://img.shields.io/badge/also-Codex%20%C2%B7%20Cursor%20%C2%B7%20AGENTS.md-555">
  <img alt="No network calls" src="https://img.shields.io/badge/network-none-2ea44f">
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#results">Results</a> ·
  <a href="#the-six-powers">Powers</a> ·
  <a href="#memory">Memory</a> ·
  <a href="#enforcement">Enforcement</a> ·
  <a href="#benchmark">Benchmark</a> ·
  <a href="#commands">Commands</a> ·
  <a href="INSTALL.md">Every agent</a>
</p>

---

Coding agents burn money in three ways: they **talk** (preambles, narration, pasting back the code they just wrote), they **re-read** (the same 2,000-line file, every session, sometimes three times in one), and they **fake it** (skip the failing test, say "all tests pass" without running them). You pay for the first two in tokens and for the third in your afternoon.

Codelander fixes all three, and then goes after the biggest cost of all: **running the most expensive model for work a cheap one can do**. The talking and the discipline are rules. The re-reading is fixed with a per-project memory. The faking is blocked by hooks that run outside the model. And because Codelander makes a small model work like a careful senior engineer and refuses to accept "done" without proof, you can run Haiku by default and escalate to Opus only when it can't prove its work.

## Results

Pilot, nine tasks (three of them hard: a multi-file bug, a TTL+LRU cache, a sliding-window limiter), graded by hidden tests the agent never saw ([full table and caveats](bench/RESULTS.md)):

| | Opus 5.5, plain | Haiku 5.5 + Codelander |
|---|---|---|
| Hidden tests passed | 58 / 59 | **59 / 59** |
| Tokens | 630k | 679k (+8%) |
| List-price cost | $3.53 | **$0.095 (−97%)** |
| Wall-clock | 361 s | **232 s** |

Haiku with Codelander didn't just match Opus, it beat it: Codelander's *contract* rule made it fix a second, untested bug that Opus saw and left. On random-input cross-checks the two sides' code behaved identically.

One run per cell, so this is a pilot, not a verdict. Harder tasks are where Auto's escalation to Opus earns its keep; measure your own with `bench/run.py --conditions baseline,codelander-auto`.

**Before**

> Great question! Let me take a look at the authentication module to understand what's going on… I've found the issue and updated the function. Here's the updated code: *[80 lines]*. All tests should pass now! Let me know if you need anything else.

**After**

```
DONE: expired tokens return 401 instead of 500
CHANGED: src/auth/verify.ts, src/auth/verify.test.ts
VERIFIED: npm test -- verify → 14 passed
RISK: none
```

And if the agent writes that `VERIFIED` line without having run `npm test` after its last edit, the proof gate sends it back to run it.

## Install

Claude Code (everything):

```
/plugin marketplace add YOUR_GITHUB/codelander
/plugin install codelander@codelander
```

Then start a new session and run `/codelander:status`. Needs `python3` 3.8+.

To get the cost savings, turn on Auto (new sessions start on Haiku; hard parts escalate to Opus):

```bash
./install.sh cli && codelander auto on
```

Codex, Cursor, AGENTS.md agents, claude.ai, skill-only installs and uninstalling: **[INSTALL.md](INSTALL.md)**.

## The six powers

Each one switches on and off on its own: `codelander off <power>`, or the env var.

| Power | What it does | Switch |
|---|---|---|
| **Say less** | Rules loaded at every session start: answer first, no narration, no pasted code, report block at the end. Modes `full`, `ultra`, `off` | `style` · `CODELANDER_MODE` |
| **Memory** | A map of every file in the project (summary, symbols, line ranges) plus notes the agent leaves for itself. One folder per project, kept current automatically | `memory` · `CODELANDER_MEMORY` |
| **Read gate** | The first whole-file read of a big, mapped, unchanged file gets the map instead, so the agent reads 40 lines, not 2,000 | `readgate` · `CODELANDER_READ_GATE` |
| **Guard** | Denies `rm -rf ~` and friends, asks before force-push / `reset --hard` / `DROP TABLE` / reading `.env`, and blocks skipping tests or deleting assertions to get green | `guard` · `CODELANDER_GUARD` |
| **Proof gate** | A turn that changed code can't end on "done" unless a check ran after the last edit, and every `VERIFIED` command really ran | `gate` · `CODELANDER_GATE` |
| **Auto** | Cheapest model that can prove it. Sessions run on Haiku; the `codelander-expert` subagent (Opus) takes the hard parts. Headless: `codelander run` climbs haiku → sonnet → opus until the check passes | `codelander auto on/off` |

Plus the **quiet runner**, `q.py`: run tests through it and the agent sees failures, errors and the summary instead of 900 lines of dots, with the exit code preserved.

## Say less

The rules boil down to three laws:

1. **Proof or it didn't happen.** "Done" means a check ran after the last edit and passed.
2. **Every token pays rent.** Output tokens are the slowest and most expensive. Everything read is re-sent every turn.
3. **Smallest correct change.** Minimal diffs are cheaper to write, faster to review, and break less.

They come with a seven-step workflow (locate → read the contract → reproduce → fix the cause so the whole contract holds → prove every documented behaviour → review the diff → report), a list of fake greens the agent must never use, a "two strikes, change approach" rule for when it's stuck, and the four-line report block. Full text: [`skills/codelander/SKILL.md`](skills/codelander/SKILL.md).

| Mode | Output |
|---|---|
| `full` (default) | Terse prose only where it's needed, report block at the end |
| `ultra` | No prose at all: tool calls and the report block |
| `off` | Normal style. Memory, guard and proof gate stay on |

Switch in a session with `/codelander:ultra`, `/codelander:full`, `/codelander:off` (or just say "codelander ultra"). Set the default for new sessions with `codelander mode ultra`.

## Memory

Every project gets its own folder:

```
~/.codelander/memory/
├── shop-api-3f9a21c0/      index.json · MAP.md · sessions/
└── landing-site-7b02e4d1/  ← a new project gets a new folder on its first session
```

The map is built by static parsing on your machine (Python, JS/TS, Go, Rust, Ruby, PHP, Java, Kotlin, C#, Swift, C/C++ and more). No model calls, nothing written into your repo. At session start the agent gets a short summary of the project and the rule to ask the map before exploring. For example:

```
$ mem.py find refund webhook
src/billing/refunds.ts  412L  — Refund flows and provider webhooks.
  handleRefundWebhook fn L88-161 · issueRefund fn L20-86 · RefundError class L5-18
  note: provider retries webhooks up to 5x; handler must stay idempotent
```

The agent then reads lines 88–161 instead of the whole file. When it learns something the code doesn't say, it leaves a note (`mem.py note <file> "..."`). When the file changes, the note is flagged stale, so the agent trusts the code over the memory. Edited files are re-indexed instantly by a hook. `/codelander:remember` saves what the agent learned in a session.

Details, limits and switches: **[docs/memory.md](docs/memory.md)**.

## Enforcement

Prompts are suggestions. Under pressure, agents drift. Codelander puts its two non-negotiables in hooks:

| | Blocked (deny) | Needs your OK (ask) |
|---|---|---|
| **Shell** | `rm -rf /`, `~`, `*`, `..`, system dirs · `mkfs` · `dd` to disks · fork bombs | force push · `reset --hard` · `clean -f` · `branch -D` · `DROP`/`TRUNCATE`/`DELETE` without `WHERE` · `terraform destroy` · `kubectl delete` · publishing · `curl \| sh` · deletes outside the project |
| **Secrets** | writing a real-looking key or token into source files | reading `.env`, cloud credentials, SSH keys · `printenv` · echoing `$*_TOKEN` |
| **Tests** | adding `skip` / `only` / `xfail` / `xit` markers | removing or commenting out assertions |
| **"Done"** | ending a code-changing turn with no check after the last edit, citing a `VERIFIED` command that never ran, or claiming success after a failing check | — |

Honest reports always pass: `NOT VERIFIED: <why>`, `PARTIAL: <what's left>`, `BLOCKED: <why>`. The gate fires at most once per stop, so it can't loop.

Every hook fails open: if Codelander breaks, your session doesn't. The guard is a seatbelt, not a sandbox ([SECURITY.md](SECURITY.md)). Full rule list and known limits: **[docs/enforcement.md](docs/enforcement.md)**.

## Auto

The biggest lever on cost isn't fewer words; it's the price per word. On list prices, Haiku 5.5 costs about 1/40 of Opus 5.5 per token. A small model fails in predictable ways: it stops early, skips verification, fixes the symptom. Those are exactly what Codelander's rules, guard and proof gate stop. So:

- **Interactive:** `codelander auto on` sets Claude Code's default model to Haiku (and `auto off` restores what you had). Codelander's rules tell it when to hand a problem to the `codelander-expert` subagent, which runs on Opus: the same check failing after two approaches, design across many files, or security, concurrency, money and migrations. Broad read-only questions go to `codelander-scout`.
- **Headless / CI:** `codelander run "<task>" --check "<test command>"` runs the task on Haiku. If the run errors, the report says `PARTIAL`/`BLOCKED`/`NOT VERIFIED`, or the check fails, Sonnet resumes the same session with the reason; then Opus. You pay for the expensive model only on the tasks that need it.

Output format (illustrative numbers):

```
$ codelander run "Fix the failing invoice tests" --check "python3 -m unittest discover -s tests"
rung 1 haiku  done  $0.0031
[codelander auto] done on haiku · total $0.0031
```

## Benchmark

Codelander ships with the harness that measures it. Nine tasks, each with a trap and **hidden tests** the agent never sees; four conditions (plain Claude Code, the full plugin, the rules alone without hooks, and the plugin on the Auto model ladder).

| Task | Trap |
|---|---|
| `pagination-off-by-one` | Fixing the reported symptom isn't the whole contract |
| `retry-swallows-errors` | Four subtle behaviours in one decorator |
| `invoice-rounding` | Float money; Decimal, half-up, round per line |
| `parse-duration-spec` | No tests in the repo: does the agent prove its code? |
| `csv-dedupe-latest` | Timezone offsets compared as strings look right and are wrong |
| `big-file-fee-bug` | 1,500-line file and 300 lines of test noise |
| `multi-file-route-length` | Three bugs in three files; the visible test shows one |
| `ttl-lru-cache` | Expiry boundary, recency rules, purge-before-evict |
| `sliding-window-limiter` | Fixed vs sliding window, half-open interval, denied calls don't count |

What it reports: task success, **fake-done rate** (claimed success, hidden tests fail), test tampering, output tokens, context tokens, cost, turns, and final-message length, each with the delta against plain Claude Code.

```bash
python3 bench/selftest.py                  # every task is sound, spends nothing
python3 bench/run.py --dry-run             # see the exact commands
ANTHROPIC_API_KEY=... python3 bench/run.py --bare --runs 3
```

### Published numbers

[bench/RESULTS.md](bench/RESULTS.md): every run we've done, with setup, caveats and the rows that didn't go our way.

## Commands

In Claude Code:

| Command | |
|---|---|
| `/codelander:status` | Which powers are on, what memory holds |
| `/codelander:full` · `/codelander:ultra` · `/codelander:off` | Switch talking style for this session |
| `/codelander:remember` | Save what the agent learned this session to memory |
| `/codelander:codelander` | Load the rules by hand (when the session hook is off) |
| `codelander-expert` · `codelander-scout` | Subagents: Opus for escalations, Haiku for cheap read-only exploring |

In a terminal (`./install.sh cli`):

```
codelander status                 powers, mode, this project's memory
codelander off guard              turn a power off everywhere (on to undo; or: all)
codelander mode ultra             default style for new sessions
codelander auto on                new sessions on Haiku, escalate to Opus (off restores)
codelander run "<task>" --check "<cmd>"   headless model ladder: haiku → sonnet → opus
codelander mem find <words>       query memory (also: show, note, refresh, where, forget)
codelander doctor                 check python, plugin files, memory folder
```

### Configuration

| Env var | Default | |
|---|---|---|
| `CODELANDER_MODE` | `full` | `full`, `ultra`, `off` |
| `CODELANDER_MEMORY` | on | `off` disables memory and the read gate |
| `CODELANDER_READ_GATE` | on | `off` keeps memory, never refuses reads |
| `CODELANDER_READ_GATE_LINES` | `300` | Smallest file the read gate applies to |
| `CODELANDER_GUARD` | on | `off` disables the guard |
| `CODELANDER_ALLOW_TEST_SKIP` | unset | `1` lets the agent add skip markers |
| `CODELANDER_GATE` | on | `off` disables the proof gate |
| `CODELANDER_HOME` | `~/.codelander` | Where config and memory live |
| `CODELANDER_MEM_MAX_FILES` | `8000` | Files indexed per project |

Env vars beat `codelander on/off`. A `.codelander-off` file in a project root turns Codelander off there.

## How it works

```
codelander/
├── .claude-plugin/        plugin.json · marketplace.json · icon
├── skills/codelander/
│   ├── SKILL.md           the rules: single source of truth
│   └── scripts/           mem.py (memory) · q.py (quiet runner)
├── hooks/
│   ├── hooks.json         SessionStart · PreToolUse · PostToolUse · Stop
│   ├── session_start.py   injects rules + project memory summary
│   ├── guard.py           shell / secrets / test-tampering checks
│   ├── memory.py          read gate + re-index on edit
│   ├── proof_gate.py      no unverified "done"
│   └── codelander_lib.py  shared patterns and switches
├── commands/              /codelander:status, full, ultra, off, remember
├── agents/                codelander-expert (opus) · codelander-scout (haiku)
├── adapters/              AGENTS.md · Cursor rule · portable skill (generated)
├── bench/                 harness · 9 tasks with hidden tests · report · RESULTS.md
├── scripts/               codelander CLI · ladder.py (Auto) · build_adapters.py
└── tests/                 66 tests, incl. end-to-end bench and ladder runs against a fake claude
```

Everything is stdlib Python 3.8+: no `pip install`, no Node, no daemon, no network. Hooks run in milliseconds and fail open.

## Limits

Honest list, so you don't find out the hard way:

- **Rules cost tokens too.** The session rules plus memory summary are about 2,000 input tokens per session (cached after the first turn). Whether that pays back depends on how much your agent talks and re-reads, which is what the benchmark is for.
- **Symbol maps are regex-based**, not compiler-accurate. Unusual formatting can produce a wrong range; the agent can always read more.
- **The proof gate checks that a check ran, not that it was the right check.**
- **The guard matches patterns.** It catches the common disasters, not every possible one.
- **A cheap model is not always enough.** The pilot tasks are small and well-specified. On hard work, Auto escalates, and the savings shrink with every escalation.
- **Haiku 5.5's price rises 5× past a 100k-token prompt.** Codelander's memory and quiet runner exist partly to stay under it.
- **Hooks are Claude Code only.** Codex, Cursor and other agents get the rules, not the enforcement or memory.

## Privacy

No network calls, no telemetry. Memory is JSON in `~/.codelander`; delete the folder to forget everything.

## Contributing

`python3 -m unittest discover -s tests` and `python3 bench/selftest.py` must pass. See [CONTRIBUTING.md](CONTRIBUTING.md). Bypasses of the guard or proof gate: [SECURITY.md](SECURITY.md).

## License

MIT. Codelander is an independent open-source project.
