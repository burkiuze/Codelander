import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

from helpers import HOOKS, ROOT, run_hook

sys.path.insert(0, HOOKS)
import compact_output  # noqa: E402

BENCH = os.path.join(ROOT, "bench")
sys.path.insert(0, BENCH)
import mockapi  # noqa: E402


def bash(command, stdout, stderr="", **extra):
    resp = dict(stdout=stdout, stderr=stderr, interrupted=False, isImage=False, **extra)
    return {"tool_name": "Bash", "tool_input": {"command": command}, "tool_response": resp, "cwd": ROOT}


def compacted(result):
    code, out = result
    assert code == 0
    return out["hookSpecificOutput"]["updatedToolOutput"] if out else None


class TestCompact(unittest.TestCase):
    def test_kinds(self):
        k = compact_output.kind
        for cmd in ("npm install", "pytest -q", "make build && make test", "cargo build", "pip install -r r.txt",
                    "pytest | tail -40", "FOO=1 npm run lint"):
            self.assertEqual(k(cmd), "log", cmd)
        for cmd in ("rg -n foo", "git log --oneline", "find . -name '*.py'", "ls -R", "cat a | grep x"):
            self.assertEqual(k(cmd), "listing", cmd)
        for cmd in ("cat big.py", "sed -n 1,400p a.py", "git diff", "git show HEAD", "head -c 9000 x"):
            self.assertEqual(k(cmd), "verbatim", cmd)

    def test_build_log_keeps_errors_tail_and_full_copy(self):
        noise = "".join("compiling module_%04d ... ok\n" % i for i in range(900))
        text = noise[:20000] + "src/app.ts:12:5: error TS2322: Type 'string' is not assignable\n" + noise[20000:] + \
            "Build failed with 1 error\n"
        with tempfile.TemporaryDirectory() as tmp:
            new = compacted(run_hook("compact_output.py", bash("npm run build", text, exitCode=2), TMPDIR=tmp))
            self.assertLess(len(new["stdout"]), len(text) * 0.2)
            self.assertIn("error TS2322", new["stdout"])
            self.assertIn("Build failed with 1 error", new["stdout"])
            self.assertEqual(new["exitCode"], 2)
            log, = Path(tmp).glob("codelander-out-*.log")
            self.assertEqual(log.read_text(), text)
            self.assertIn(str(log), new["stdout"])

    def test_listing_keeps_head_and_count(self):
        text = "".join("src/f%04d.py:1:import os\n" % i for i in range(800))
        with tempfile.TemporaryDirectory() as tmp:
            new = compacted(run_hook("compact_output.py", bash("rg -n 'import os'", text), TMPDIR=tmp))
        self.assertIn("src/f0000.py", new["stdout"])
        self.assertIn("740 more lines", new["stdout"])

    def test_verbatim_short_and_off_are_untouched(self):
        big = "x = 1\n" * 3000
        self.assertIsNone(compacted(run_hook("compact_output.py", bash("cat app.py", big))))
        self.assertIsNone(compacted(run_hook("compact_output.py", bash("npm test", "ok\n" * 10))))
        self.assertIsNone(compacted(run_hook("compact_output.py", bash("npm install", big), CODELANDER_COMPACT="off")))
        self.assertIsNone(compacted(run_hook("compact_output.py", bash("npm install", big, backgroundTaskId="b1"))))

    def test_registered_in_plugin_hooks(self):
        with open(os.path.join(HOOKS, "hooks.json")) as fh:
            post = json.load(fh)["hooks"]["PostToolUse"]
        self.assertTrue(any(g["matcher"] == "Bash" and "compact_output.py" in g["hooks"][0]["args"][0] for g in post))


class TestQuietWrap(unittest.TestCase):
    def wrap(self, command, **env):
        payload = {"tool_name": "Bash", "tool_input": {"command": command, "description": "d"}, "cwd": ROOT}
        code, out = run_hook("quiet_wrap.py", payload, **env)
        self.assertEqual(code, 0)
        return out and out["hookSpecificOutput"]["updatedInput"]

    def test_runners_wrapped_only_in_lean_or_when_asked(self):
        self.assertIsNone(self.wrap("pytest -q"))
        new = self.wrap("cd pkg && pytest -q -k 'a and b'", CODELANDER_PROFILE="lean")
        self.assertIn("q.py --log -- bash -c", new["command"])
        self.assertEqual(new["description"], "d")
        import codelander_lib as lib
        self.assertEqual(lib.unwrap(new["command"]), "cd pkg && pytest -q -k 'a and b'")
        self.assertTrue(self.wrap("npm test", CODELANDER_WRAP="on"))
        self.assertIsNone(self.wrap("npm test", CODELANDER_PROFILE="lean", CODELANDER_WRAP="off"))

    def test_never_wraps_pipelines_chains_or_other_commands(self):
        for cmd in ("pytest | tail -5", "pytest; rm -rf x", "echo a && pytest", "rm -rf build", "cat x",
                    "pytest > out.txt", "npm test &", "pytest $(echo -q)"):
            self.assertIsNone(self.wrap(cmd, CODELANDER_PROFILE="lean"), cmd)

    def test_wrapped_run_keeps_exit_code_failure_and_log(self):
        import subprocess
        sys.path.insert(0, HOOKS)
        import quiet_wrap
        script = "for i in $(seq 400); do echo noise $i; done; echo 'AssertionError: 1 != 2'; echo 'FAILED (failures=1)'; exit 3"
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "run tests.sh").write_text(script)
            p = subprocess.run(quiet_wrap.wrapped("FOO=1 bash 'run tests.sh'"), shell=True, text=True, cwd=tmp,
                               stdout=subprocess.PIPE, env=dict(os.environ, TMPDIR=tmp))
            self.assertEqual(p.returncode, 3)
            self.assertIn("AssertionError: 1 != 2", p.stdout)
            self.assertIn("FAILED (failures=1)", p.stdout)
            self.assertLess(len(p.stdout), 2000)
            log, = Path(tmp).glob("codelander-out-*.log")
            self.assertIn("noise 400", log.read_text())

    def test_proof_gate_sees_through_the_wrapper(self):
        sys.path.insert(0, HOOKS)
        import quiet_wrap
        from test_proof_gate import DONE, Turn
        self.assertIsNone(Turn().edit().bash(quiet_wrap.wrapped("pytest -q")).gate(DONE))
        self.assertEqual(Turn().edit().bash(quiet_wrap.wrapped("pytest -q"), failed=True).gate(DONE), "block")


class TestReadCache(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.dir = tempfile.mkdtemp()
        self.file = os.path.join(self.dir, "a.py")
        Path(self.file).write_text("def f():\n    return 1\n")

    def read(self, sid="s1", **inp):
        payload = {"tool_name": "Read", "session_id": sid, "cwd": self.dir,
                   "tool_input": dict(file_path=self.file, **inp)}
        pre = run_hook("memory.py", payload, args=["read"], home=self.home)
        if pre[1] is None:
            run_hook("memory.py", payload, args=["post"], home=self.home)
        return pre[1] and pre[1]["hookSpecificOutput"]["permissionDecision"]

    def test_repeat_of_unchanged_range_is_skipped_once(self):
        self.assertIsNone(self.read())
        self.assertEqual(self.read(), "deny")
        self.assertIsNone(self.read())  # explicit repeat goes through

    def test_change_other_range_or_other_session_reads_again(self):
        self.assertIsNone(self.read())
        self.assertIsNone(self.read(offset=1, limit=1))
        self.assertIsNone(self.read(sid="s2"))
        Path(self.file).write_text("def f():\n    return 2\n")
        self.assertIsNone(self.read())

    def test_compaction_or_clear_resets(self):
        self.assertIsNone(self.read())
        run_hook("session_start.py", {"cwd": self.dir, "session_id": "s1", "source": "compact"},
                 home=self.home, CODELANDER_MEMORY="off")
        self.assertIsNone(self.read())

    def test_off(self):
        payload = {"tool_name": "Read", "session_id": "s1", "cwd": self.dir, "tool_input": {"file_path": self.file}}
        run_hook("memory.py", payload, args=["post"], home=self.home, CODELANDER_READ_CACHE="off")
        self.assertEqual(run_hook("memory.py", payload, args=["read"], home=self.home, CODELANDER_READ_CACHE="off"),
                         (0, None))


class TestReplayScripts(unittest.TestCase):
    def test_scripted_edits_reproduce_every_reference_solution(self):
        import common
        import replay
        for task in common.load_tasks():
            for f in replay.change_plan(task):
                if f["edits"] is None:
                    continue
                text = f["before"]
                for old, new in f["edits"]:
                    self.assertEqual(text.count(old), 1, task["id"])
                    text = text.replace(old, new, 1)
                self.assertEqual(text, f["after"], task["id"])

    def test_lean_and_plain_make_the_same_edits_and_checks(self):
        import common
        import replay
        for task in common.load_tasks():
            plain, lean = replay.plain_script(task, "/w"), replay.lean_script(task, "/w")
            calls = lambda s, names: [c for st in s for c in (st.get("calls") or ([st] if "tool" in st else []))
                                      if c.get("tool") in names]
            self.assertEqual(calls(plain, ("Edit", "Write")), calls(lean, ("Edit", "Write")), task["id"])
            self.assertEqual(calls(plain, ("Bash",))[-2]["input"], calls(lean, ("Bash",))[-1]["input"])
            self.assertIn("VERIFIED:", lean[-1]["text"])


class TestMockApi(unittest.TestCase):
    def test_step_index_and_blocks(self):
        body = {"tools": [{"name": "Bash"}], "messages": [{"role": "user"}, {"role": "assistant"}, {"role": "user"}]}
        self.assertTrue(mockapi.is_main(body))
        self.assertFalse(mockapi.is_main({"tools": []}))
        self.assertEqual(mockapi.step_index(body), 1)
        blocks = mockapi.blocks_for({"tool": "Bash", "input": {"command": "ls"}, "say": "hi"}, 3)
        self.assertEqual([b["type"] for b in blocks], ["text", "tool_use"])
        self.assertEqual(mockapi.blocks_for({"text": "DONE"}, 0), [{"type": "text", "text": "DONE"}])
        two = mockapi.blocks_for({"calls": [{"tool": "Read", "input": {"file_path": "a"}},
                                            {"tool": "Read", "input": {"file_path": "b"}}]}, 2)
        self.assertEqual(len({b["id"] for b in two}), 2)


if __name__ == "__main__":
    unittest.main()
