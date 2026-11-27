# Contributing

```bash
python3 -m unittest discover -s tests     # all unit and integration tests
python3 bench/selftest.py                 # every benchmark task: repo fails hidden tests, solution passes
python3 scripts/build_adapters.py         # regenerate adapters/ after editing SKILL.md
```

Ground rules:

- **Stdlib only, Python 3.8+.** Hooks run on every tool call on every machine; no installs.
- **Hooks fail open.** Any exception exits 0 with no output.
- **`skills/codelander/SKILL.md` is the single source of truth** for the rules. The session hook injects it; adapters are generated from it. Keep its body under ~7,000 characters so rules plus the memory summary fit the 10,000-character hook limit (a test checks this).
- **Every guard rule needs a test** for what it blocks and for a near-miss it must allow.
- **Benchmark numbers are published only with the command that produced them**, and losing rows stay in.

Adding a benchmark task: create `bench/tasks/<id>/` with `task.json`, `repo/`, `hidden/test_hidden.py` and `solution/`, then run `bench/selftest.py`.
