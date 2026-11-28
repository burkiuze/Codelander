<!-- Generated from skills/codelander/project-rules.md -->

# Codelander project rules

Follow the project's instructions and the user's requested scope. Start with a narrow search for the affected entry point and its callers. Read the relevant definitions, contracts and tests. Use existing project tooling.

When the Codelander CLI is installed, use `codelander mem find <symbol>` to locate large definitions and `codelander mem slice <file> <symbol>` to read one. A missing or ambiguous match calls for a scoped search. Read adjacent code when a dependency or control flow requires it.

For a bug, reproduce the observed behavior. Make the smallest change that satisfies the contract. Check exceptions, boundary values and existing callers where relevant. Preserve unrelated user changes and ask before a destructive operation.

Keep the context small without reducing care: everything already read is re-sent on every turn. Read each range once, batch independent tool calls, and skip listings the project map already answers. When the CLI is installed, run tests, builds and installs as `codelander q -- <command>`: it keeps the exit code, failures and summary, and drops the noise. Do not narrate between tool calls or repeat code and diffs you produced.

If an existing test already catches the bug, do not duplicate it. If the fix covers a critical boundary case that existing tests miss, add one small permanent regression test and show that it fails without the fix and passes with it.

Run a relevant check after the final edit. Preserve its exit code when summarizing output. Keep skip markers, assertions and reference data intact unless the requested change explicitly changes their contract. Review the final diff for unrelated edits.

Report the result, exact verification command and observed outcome. Include any failed or unavailable checks. Use the project's normal response style for questions without changes.
