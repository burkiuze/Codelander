# Installing Codelander

Requirements: **Python 3.8+** on `PATH` as `python3` (hooks and memory are stdlib-only Python). Git is optional but makes memory respect `.gitignore`.

Replace `YOUR_GITHUB/codelander` below with the repository you install from.

## Claude Code (full: rules, memory, guard, proof gate)

Inside Claude Code:

```
/plugin marketplace add YOUR_GITHUB/codelander
/plugin install codelander@codelander
```

Or one step on Claude Code 2.1.275+:

```
/plugin install codelander --marketplace YOUR_GITHUB/codelander
```

From a terminal:

```bash
claude plugin marketplace add YOUR_GITHUB/codelander
claude plugin install codelander@codelander
```

From a local clone: `./install.sh claude`. To try it for one session without installing: `claude --plugin-dir /path/to/codelander`.

Start a new session and run `/codelander:status`.

## Claude Code, skill only (no hooks)

```bash
./install.sh skill        # copies skills/codelander to ~/.claude/skills/codelander
```

You get the rules (say "codelander" to load them), the quiet runner and the memory commands, but no automatic memory, guard or proof gate.

## Claude web, desktop and mobile

Add `adapters/portable/SKILL.md` as a skill in Claude's settings. This carries the rules only; memory, the guard and the proof gate need Claude Code.

## Codex

```bash
./install.sh codex        # adds the rules to ~/.codex/AGENTS.md between codelander markers
```

## Any agent that reads AGENTS.md (Aider, Jules, Amp, OpenCode, ...)

```bash
./install.sh agents /path/to/project
```

## Cursor

```bash
./install.sh cursor /path/to/project     # .cursor/rules/codelander.mdc, always applied
```

## The `codelander` command

```bash
./install.sh cli          # symlinks ~/.local/bin/codelander
codelander status
codelander doctor
```

## Uninstall

Add `--uninstall` to any target, e.g. `./install.sh codex --uninstall`; only the Codelander block is removed from shared files. In Claude Code: `/plugin uninstall codelander@codelander`. Memory stays in `~/.codelander` until you delete it (`codelander mem forget --yes` for one project).

## Windows

Hooks call `python3`. On Windows, install Python from python.org and make sure `python3` resolves (or create an alias). `install.sh` needs Git Bash or WSL; the plugin install commands above work anywhere Claude Code does.
