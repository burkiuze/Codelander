---
description: Save what you learned this session to Codelander memory, so the next session doesn't re-read the code.
---

Look back over this session. For each file you came to understand beyond what its map shows (its purpose, an invariant, a gotcha, where a flow starts or ends), save one line:

`python3 "${CLAUDE_PLUGIN_ROOT}/skills/codelander/scripts/mem.py" note <path> "<fact>"`

Save project-wide facts (architecture, how to run tests, conventions) with `*` as the path. Skip anything the code or the map already makes obvious. At most 10 notes, each under 200 characters.

Reply with one line: `remembered: <n> notes`.
