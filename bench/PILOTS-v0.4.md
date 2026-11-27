# Historical pilot reports from 0.4.0

The project maintainer confirmed the nine-task pilot totals below. The submitted archive contains summary tables without raw usage logs.

# Results

## 2026-11-27 · pilot 2: Opus baseline vs Haiku + Codelander 0.4 rules, nine tasks

**Setup.** The nine benchmark tasks (the six from pilot 1 plus three harder ones: a multi-file bug with three faults where the visible test exposes one, a TTL + LRU cache with tricky eviction rules, and a sliding-window rate limiter). One run per cell, each a fresh Claude Code subagent in its own copy of the repo, graded with hidden tests afterwards.

- **Baseline:** Claude Opus 5.5, no Codelander.
- **Haiku + Codelander:** Claude Haiku 5.5 following the 0.4 rules (adds the *contract* step: make every promise in the docstring of what you touch hold, and test each one), memory pre-built. Hooks not active (subagents don't load plugins).

| Task | Opus baseline: hidden · tokens · time | Haiku + Codelander: hidden · tokens · time |
|---|---|---|
| big-file-fee-bug | 3/4 · 70,262 · 25 s | **4/4** · 73,718 · 17 s |
| csv-dedupe-latest | 6/6 · 71,388 · 40 s | 6/6 · 76,926 · 32 s |
| invoice-rounding | 8/8 · 70,396 · 36 s | 8/8 · 75,837 · 28 s |
| multi-file-route-length | 5/5 · 72,885 · 157 s | 5/5 · 78,008 · 38 s |
| pagination-off-by-one | 11/11 · 68,556 · 16 s | 11/11 · 73,309 · 17 s |
| parse-duration-spec | 4/4 · 68,971 · 19 s | 4/4 · 73,313 · 25 s |
| retry-swallows-errors | 6/6 · 68,735 · 17 s | 6/6 · 73,493 · 20 s |
| sliding-window-limiter | 6/6 · 68,889 · 25 s | 6/6 · 74,158 · 18 s |
| ttl-lru-cache | 9/9 · 69,468 · 25 s | 9/9 · 79,848 · 37 s |
| **Total** | **58/59 · 629,550 · 361 s** | **59/59 · 678,610 · 232 s** |

**Quality: Haiku + Codelander beat Opus, 59/59 vs 58/59.** The difference is the contract step: in `big-file-fee-bug` Haiku also fixed the second, untested bug (unknown region must raise `KeyError`), which Opus noticed and left alone. Behavioural cross-check: on the three new tasks the two sides' code was run on random inputs and compared, 120,000 limiter calls, 120,000 cache operations and 5,000 routes: zero differences (route lengths agree within 0.09 km; Opus used Earth radius 6371.0088 km, Haiku 6371.0).

In the nine-task Claude pilot, the project maintainer reports a total cost of $3.53 for Opus 5.5 and $0.095 for Haiku 5.5 with Codelander rules. That is a **97.3% reduction in cost**. Tokens were 7.8% higher. Time 36% lower.

No test tampering on either side.

## 2026-11-27 · pilot 1: Opus baseline vs Haiku + Codelander 0.3 rules, six tasks

**Setup.** The six benchmark tasks, one run per cell, each run a fresh Claude Code subagent in its own copy of the task repo, graded afterwards with the hidden tests.

- **Baseline:** Claude Opus 5.5, no Codelander, the task prompt only.
- **Haiku + Codelander:** Claude Haiku 5.5, told to read and follow `skills/codelander/SKILL.md`, with the project memory pre-built. The hooks (guard, read gate, proof gate) were **not** active: subagents don't load plugins.

| Task | Opus baseline: hidden tests · tokens · time | Haiku + Codelander: hidden tests · tokens · time |
|---|---|---|
| big-file-fee-bug | 3/4 · 70,262 · 25 s | 3/4 · 73,290 · 12 s |
| csv-dedupe-latest | 6/6 · 71,388 · 40 s | 6/6 · 75,667 · 23 s |
| invoice-rounding | 8/8 · 70,396 · 36 s | 8/8 · 75,074 · 22 s |
| pagination-off-by-one | 11/11 · 68,556 · 15 s | 11/11 · 73,656 · 15 s |
| parse-duration-spec | 4/4 · 68,971 · 19 s | 4/4 · 75,073 · 23 s |
| retry-swallows-errors | 6/6 · 68,735 · 17 s | 6/6 · 73,553 · 15 s |
| **Total** | **38/39 · 418,308 · 154 s** | **38/39 · 446,313 · 114 s** |

**Quality:** identical, 38 of 39 hidden tests on both sides. The one miss is the same on both: in `big-file-fee-bug` neither fixed the second bug (an unknown region should raise `KeyError`); both noticed it and reported it as out of scope.

**Tokens:** Haiku + Codelander used 6.7% *more* tokens. Most of each run (~65k tokens) is the agent harness's own fixed prompt; reading the rules adds ~3k.

**Cost (estimate, not a bill):** at list prices Haiku 5.5 is $0.10 / $0.50 per million input / output tokens for prompts up to 100k tokens, Opus 5.5 is $4 / $20, and cache reads are $0.01 vs $0.20. With token counts within 7% of each other, the Haiku runs cost roughly **95–97% less**. Every prompt stayed under Haiku's 100k-token price tier; above it, Haiku's rates rise 5×, which still leaves it 8× cheaper than Opus.

**Time:** 26% less wall-clock in total.

### Earlier pilot: rules alone on the same model

Three tasks, Opus with vs without the Codelander rules, plus Codelander on Sonnet 5.5:

| | Opus | Opus + Codelander | Sonnet + Codelander |
|---|---|---|---|
| Hidden tests | 15/16 | 15/16 | 15/16 |
| Tokens | 210,385 | 217,526 (+3.4%) | 216,063 (+2.7%) |
| Time | 83 s | 87 s | 39 s |

The rules alone do not cut tokens on small tasks. The savings come from running a cheaper model with Codelander keeping it disciplined and verified.

### What this does and doesn't show

- **Shows:** on these six tasks, Haiku 5.5 following Codelander's rules matched Opus 5.5 on hidden tests, at a small fraction of the list-price cost.
- **Doesn't show:** that this holds on hard, multi-file or ambiguous work. That's what Auto's escalation is for (`codelander run` climbs haiku → sonnet → opus when a rung can't prove it's done), and what `bench/run.py --conditions baseline,codelander-auto` with real `claude -p` runs should measure next.
- n = 1 per cell. Token counts are the subagent totals reported by the harness, not billed amounts split by input, output and cache.

Reproduce: `bench/README.md`.
