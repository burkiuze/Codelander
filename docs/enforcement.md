# Guard and proof gate

Rules in a prompt are suggestions. Under pressure (a red test, a long session, a vague request) agents drift: they skip the test, weaken the assertion, say "all tests pass" without running them. Codelander backs its two most important rules with hooks that run outside the model.

Both hooks are plain Python, stdlib only, and **fail open**: if one crashes, Claude Code carries on as if it weren't installed.

## Guard (PreToolUse on Bash, Write, Edit, MultiEdit)

### Shell commands

| Decision | Commands |
|---|---|
| **deny** | `rm -r`/`-rf` of `/`, `~`, `$HOME`, `*`, `.`, `..`, or a system directory (`/etc`, `/usr`, ...); `--no-preserve-root`; `mkfs`; `dd of=/dev/sd*`; writing to a raw disk; fork bombs; recursive `chmod`/`chown` of `/` |
| **ask** | recursive delete outside the project and outside temp dirs; `git push --force`/`-f`/`+ref`; `git reset --hard`; `git clean -f`; `git checkout -- .`; `git branch -D`; `git stash drop/clear`; history rewrites; `DROP TABLE/DATABASE`; `TRUNCATE`; `DELETE FROM` with no `WHERE`; `terraform destroy`; `kubectl delete`; `helm uninstall`; docker prunes; `npm/cargo/gem publish`, `twine upload`, `gh release create`; `curl ... \| sh`; `chmod 777` |
| **ask** (secrets) | reading `.env` files (not `.env.example`), `~/.aws/credentials`, SSH private keys, `.netrc`, `.npmrc`, `.pypirc`; bare `env`/`printenv`; echoing `$*KEY`, `$*TOKEN`, `$*SECRET`, `$*PASSWORD` |
| allow | everything else, including `rm -rf node_modules`, `rm -rf /tmp/x`, `git push`, `DELETE ... WHERE` |

`sudo`, `env VAR=x`, `nice` and similar prefixes are seen through. Chained commands (`&&`, `;`, `|`) are checked segment by segment.

"Ask" shows you Claude Code's permission prompt with the reason. In a headless run (`claude -p`) with nobody to answer, an ask is a deny.

### File edits

| Decision | Change |
|---|---|
| **deny** | Adding a skip or focus marker to a test file: `it.skip`, `describe.only`, `xit`, `fit`, `@pytest.mark.skip/skipif/xfail`, `pytest.skip()`, `@unittest.skip`, `self.skipTest`, `t.Skip()`, `#[ignore]`, `@Disabled`, `@Ignore` |
| **ask** | Removing assertions from a test file (commenting one out counts as removing it) |
| **deny** | Writing what looks like a real credential (AWS key id, private key block, GitHub/OpenAI/Anthropic/Slack/Google tokens) into any file except `.env*` |

Test files are recognised by path: `tests/`, `test/`, `__tests__/`, `spec/`, `test_*.py`, `*_test.py`, `*_test.go`, `*.test.ts`, `*.spec.js`, `FooTest.java`, `*_spec.rb`, and similar. For `Write`, the new content is compared with the file on disk.

Every denial tells the agent not to route around it with another command or a script, and to ask you instead.

Switches: `codelander off guard` or `CODELANDER_GUARD=off`. To let the agent skip tests in one session: `CODELANDER_ALLOW_TEST_SKIP=1`.

## Proof gate (Stop)

When the agent tries to end a turn in which it edited code (anything but docs), the gate reads the turn's transcript and sends the agent back to work, with one specific instruction, if:

1. **No check ran after the last code edit.** A check is a test runner, build, type-checker or linter (pytest, unittest, jest, vitest, go test, cargo test/check, mvn, gradle, dotnet, rspec, tsc, mypy, ruff, eslint, `npm/pnpm/yarn/bun test|build|lint|typecheck`, `make test`, ...), or whatever command the agent cites on its `VERIFIED:` line.
2. **The report cites a command that never ran** (`VERIFIED: npm test → 14 passed` with no `npm test` in the turn), or that ran only before the last edit.
3. **The last check failed** (non-zero exit) and the final message claims success without admitting the failure.

It always lets an honest report through: a message containing `NOT VERIFIED:`, `PARTIAL:` or `BLOCKED:` ends the turn. It fires at most once per stop (Claude Code's `stop_hook_active`), so it can't loop: the worst case is one extra turn.

Switch: `codelander off gate` or `CODELANDER_GATE=off`.

### Known limits

- The transcript is written asynchronously; in rare cases the last tool call isn't on disk yet and the gate asks for a check that already ran. The agent re-runs it or explains; the gate won't fire twice.
- A check that runs but doesn't cover the change (running an unrelated test file) satisfies rule 1. The rules ask for the narrowest relevant check; the gate can't judge relevance.
- Exit codes come from the tool result's error flag. Commands that swallow their exit code (`pytest || true`) look green; the rules forbid that pattern and the guard's skip detection doesn't cover it.
