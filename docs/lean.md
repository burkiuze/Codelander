# Lean profile: same model, smaller bill

`codelander lean --model <ID>` starts Claude Code on exactly the model you name. Nothing is downgraded and the effort level is yours. What changes is the size of every request.

## Where an agent's money goes

An agent session is a loop: each turn re-sends the system prompt, every tool definition and the whole conversation so far, then the model writes a little. Three things follow:

1. **Fixed prefix.** Tool definitions and system reminders ride along on every turn. Plain Claude Code 2.1.332 in `-p` mode sends 14 tool definitions (43 KB with the system prompt); with your MCP servers and skills it is more.
2. **Accumulation.** A 40 KB build log read on turn 3 is paid for again on turns 4, 5, 6 ... Caching makes re-reads cheaper, not free, and caches expire.
3. **Turns.** Each extra turn re-sends everything and adds model reasoning.

## What the profile does

| Piece | Effect | Off switch |
| --- | --- | --- |
| `--tools Bash,Read,Edit,Write,Glob,Grep` | 7 tool definitions instead of 14 (19 KB instead of 43 KB per turn) | `CODELANDER_LEAN_TOOLS=default` |
| `--strict-mcp-config` | MCP servers from other configs don't load | `CODELANDER_LEAN_MCP=keep` |
| `hooks/compact_output.py` | Bash output over 4 KB: errors with context and the summary tail (logs), or first 60 lines and a count (searches). Exit code untouched; full output saved to a private log whose path is in the result. `cat`, `sed -n`, `head`, `tail`, `git diff`, `git show` are never touched | `CODELANDER_COMPACT=off` |
| `hooks/quiet_wrap.py` | A failed command goes through PostToolUseFailure, which cannot change output, so known test, build, lint and install commands (single command, optional `cd dir &&` and `VAR=x` prefix, no pipes or chains) are rewritten via `updatedInput` to run through `q.py --log`: exit code kept, failures and summary shown, full log saved. The transcript keeps the command the model wrote. Grants no permission; guard and Claude Code's permission check still decide. On in the lean profile, `CODELANDER_WRAP=on` elsewhere | `CODELANDER_WRAP=off` |
| read cache (`hooks/memory.py read`) | Repeating an identical Read of an unchanged file is answered with a one-line note. Repeating it again goes through; startup, `/clear` and compaction reset the cache | `CODELANDER_READ_CACHE=off` |
| read gate + memory | First whole read of a big mapped file returns the symbol map with line ranges | `CODELANDER_READ_GATE=off` |
| `skills/codelander/lean.md` | Short, model-agnostic rules: keep full reasoning, batch independent calls, read each range once, no narration or self-diffs, short report | `CODELANDER_MODE=off` |
| guard, proof gate | Unchanged: no fake greens, no unverified "done" | `CODELANDER_GUARD=off`, `CODELANDER_GATE=off` |

## Quality

Nothing here reduces what the model sees of the problem: compacted output keeps error lines with context and the summary, and the full log stays one Read away; range reads cover every changed definition; the read cache only skips content already in context. The proof gate still requires a passing check after the last edit. The replay benchmark grades every arm with hidden tests and requires the reference fix to be applied byte for byte.

## Other models (GPT and friends)

Codex and other `AGENTS.md` agents get `adapters/codex/AGENTS.md`: the same reading and reporting discipline, plus `codelander q -- <command>` (quiet runner, exit code preserved) and `codelander mem find|slice` (symbol reader). There are no hooks there, so compaction happens only when the agent uses `codelander q`. The savings there come from the model following the rules and have not been measured.

## Note on permissions

In an interactive session with narrow allow rules (for example `Bash(npm test:*)`), Claude Code checks the rewritten command, so a wrapped run may ask for permission once. Allow it, or set `CODELANDER_WRAP=off`. Never add a blanket allow rule for `q.py`: that would let any command through without the guard's view of it.
