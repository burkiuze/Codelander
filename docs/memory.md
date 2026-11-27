# Codelander Memory

Coding agents re-read the same files every session, and often several times in one session. Each read goes into the context window and is paid for again on every following turn. Codelander Memory gives the agent a map of the project so it can jump straight to the lines it needs, and a place to leave notes for its future self.

## Where it lives

```
~/.codelander/                      (CODELANDER_HOME to move it)
└── memory/
    ├── shop-api-3f9a21c0/          one folder per project: <folder name>-<hash of its path>
    │   ├── index.json              the map: files, symbols, line ranges, notes
    │   ├── MAP.md                  the same map, readable
    │   └── sessions/               per-session read-gate state
    └── landing-site-7b02e4d1/      a new project gets a new folder automatically
```

Nothing is written into your repository, so there is nothing to `.gitignore` and nothing leaks into commits. The project is the git root of the directory Claude Code starts in, or that directory if it isn't a git repo. Your home directory and `/` are never indexed.

## What's in the map

For every source file (tracked or untracked-but-not-ignored, skipping `node_modules`, build output, lockfiles, binaries and anything over 1 MB):

- line count and a one-line summary (module docstring, leading comment, or first heading)
- symbols with line ranges: functions, classes, methods, types, interfaces, structs, impls, constants, SQL objects, Markdown headings

Languages: Python, JavaScript/TypeScript (incl. JSX/TSX, Vue, Svelte), Go, Rust, Ruby, PHP, Java, Kotlin, Scala, C#, Swift, C/C++/Objective-C, shell, SQL, Elixir, Lua, Dart, Markdown. Extraction is regex-based, not a full parser: fast and dependency-free, occasionally imperfect on unusual formatting. Line ranges run to the next symbol at the same or lower indentation.

The map is built by static parsing on your machine. No model calls, no network.

## How it stays current

| When | What happens |
|---|---|
| Session start (and after `/clear` or compaction) | Incremental refresh: files whose size and mtime are unchanged are skipped. Capped at 8 seconds; very large repos finish over later sessions |
| The agent edits or writes a file | That file is re-indexed (PostToolUse hook) |
| The agent reads a file that changed outside it | That file is re-indexed |
| `mem.py find` on a map older than 2 minutes | Incremental refresh first |
| You run `codelander mem refresh` | Full incremental pass, `MAP.md` rewritten |

## Notes

The map shows structure. Notes hold what structure can't: what a module is for, an invariant, a gotcha, where a flow starts.

```bash
mem.py note src/billing/charge.ts "amounts are integer cents; never floats"
mem.py note '*' "run tests with: make test-fast (make test needs docker)"
```

Each note records the file's hash when it was written. If the file changes, the note is shown as `stale` until it is rewritten, so the agent knows to trust the code over the note. Up to 12 notes are kept per file; repeating a note replaces it. `/codelander:remember` asks the agent to save what it learned in the current session.

## The read gate

The first time in a session the agent tries to read a large file whole (300+ lines, configurable) that is mapped and unchanged, the read is refused and the agent gets that file's map instead:

```
Codelander memory: src/billing/engine.py is 1,840 lines and already mapped. Read only the range you need
(Read with offset/limit). If you truly need the whole file, repeat this exact Read and it will go through.
src/billing/engine.py  1840L  — Billing engine.
  Ledger class L12-240 · post fn L30-88 · charge fn L250-310 · refund fn L312-360 · ...
```

Repeating the same read goes through, so the gate can cost at most one extra tool call per file per session. Ranged reads (`offset`/`limit`) and small files are never gated.

## Commands

```bash
mem.py find refund webhook     # best files, matching symbols with line ranges, notes
mem.py show src/billing/engine.py
mem.py note <path|*> "<fact>"
mem.py refresh
mem.py status
mem.py where                   # print this project's memory folder
mem.py forget --yes            # delete this project's memory
```

`mem.py` is at `skills/codelander/scripts/mem.py` in the plugin; with the CLI installed, `codelander mem ...` does the same.

## Switches

| Setting | Effect |
|---|---|
| `codelander off memory` / `CODELANDER_MEMORY=off` | No map, no notes, no read gate |
| `codelander off readgate` / `CODELANDER_READ_GATE=off` | Keep the map, never refuse reads |
| `CODELANDER_READ_GATE_LINES=600` | Gate only files of at least 600 lines (default 300, minimum 50) |
| `CODELANDER_MEM_MAX_FILES=20000` | Index more files (default 8000) |
| `.codelander-off` file in the project root | Codelander off for that project |

## Read a symbol

Use `codelander mem slice legacy/rates.py apply_fee` to print the definition and its source location. Slice reuses the indexed ranges when the file hash matches and parses the current bytes otherwise. Missing or ambiguous definitions return an error. Files resolving outside the project are excluded.
