import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest

from helpers import ROOT

sys.path.insert(0, os.path.join(ROOT, "scripts"))
import opencode_run  # noqa: E402

NODE = shutil.which("node")
BUNDLE = os.path.join(ROOT, "adapters", "opencode", "dist", "codelander.js")


@unittest.skipUnless(NODE, "node not installed")
class TestPluginJs(unittest.TestCase):
    def test_node_unit_tests(self):
        p = subprocess.run([NODE, "--test", os.path.join(ROOT, "tests", "opencode", "lib.test.mjs")],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120)
        self.assertEqual(p.returncode, 0, p.stdout[-2000:])

    def test_bundle_exports_only_the_plugin(self):
        # OpenCode calls every export of a plugin file; a non-function export breaks loading.
        code = "import(%s).then(m => console.log(JSON.stringify(Object.entries(m).map(([k, v]) => [k, typeof v]))))"
        p = subprocess.run([NODE, "-e", code % json.dumps("file://" + BUNDLE)], stdout=subprocess.PIPE, text=True,
                           timeout=60)
        self.assertEqual(json.loads(p.stdout), [["Codelander", "function"]])

    def test_python_and_js_compaction_agree(self):
        sys.path.insert(0, os.path.join(ROOT, "skills", "codelander", "scripts"))
        import q
        text = "\n".join("AssertionError: x" if i in (100, 333) else 'File "a.py", line 3' if i == 334
                         else "ok %d" % i if i % 50 == 0 else "step %d" % i for i in range(700))
        text += "\nRan 9 tests\nFAILED (errors=2)"
        lib = "file://" + os.path.join(ROOT, "adapters", "opencode", "lib.js")
        code = ("import(%s).then(m => { const t = require('fs').readFileSync(0, 'utf8'); "
                "console.log(JSON.stringify(m.reduce(m.clean(t), 40, 15))) })") % json.dumps(lib)
        p = subprocess.run([NODE, "-e", code], input=text, stdout=subprocess.PIPE, text=True, timeout=60)
        self.assertEqual(json.loads(p.stdout), q.reduce(q.clean(text), 40, 15))


FAKE = textwrap.dedent("""\
    #!/usr/bin/env python3
    import json, os, sys
    state = os.environ["CODELANDER_OC_STATE"]
    log = os.path.join(state, "calls.jsonl")
    os.makedirs(state, exist_ok=True)
    with open(log, "a") as fh:
        fh.write(json.dumps(sys.argv[1:]) + "\\n")
    calls = sum(1 for _ in open(log))
    sid = "ses_fake"
    print(json.dumps({"type": "text", "sessionID": sid, "part": {"type": "text", "text": "reply %d" % calls}}))
    if calls <= int(os.environ.get("FAKE_NUDGES", "1")):
        json.dump({"sessionID": sid, "pending": "Codelander proof gate: run the tests"}, open(os.path.join(state, sid + ".json"), "w"))
    else:
        json.dump({"sessionID": sid, "pending": None}, open(os.path.join(state, sid + ".json"), "w"))
""")


class TestHeadlessWrapper(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.fake = os.path.join(self.tmp, "opencode")
        with open(self.fake, "w") as fh:
            fh.write(FAKE)
        os.chmod(self.fake, 0o755)
        self.state = os.path.join(self.tmp, "state")

    def run_wrapper(self, nudges, *args):
        env = dict(os.environ, CODELANDER_OC_STATE=self.state, FAKE_NUDGES=str(nudges), CODELANDER_OPENCODE_BIN=self.fake)
        p = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "opencode_run.py")] + list(args), env=env,
                           stdout=subprocess.PIPE, text=True, timeout=60)
        calls = [json.loads(line) for line in open(os.path.join(self.state, "calls.jsonl"))]
        return p, calls

    def test_continues_the_same_session_with_the_nudge(self):
        p, calls = self.run_wrapper(1, "-m", "opencode/glm-5.3-flash-free", "fix it")
        self.assertEqual(p.returncode, 0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0], ["run", "--format", "json", "-m", "opencode/glm-5.3-flash-free", "fix it"])
        self.assertEqual(calls[1][:4], ["run", "--format", "json", "-s"])
        self.assertIn("ses_fake", calls[1])
        self.assertEqual(calls[1][-3:], ["-m", "opencode/glm-5.3-flash-free", "Codelander proof gate: run the tests"])
        self.assertIn("reply 1", p.stdout)
        self.assertIn("proof gate", p.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.state, "ses_fake.json")))

    def test_no_pending_means_one_run_and_rounds_are_capped(self):
        _, calls = self.run_wrapper(0, "task")
        self.assertEqual(len(calls), 1)
        shutil.rmtree(self.state)
        _, calls = self.run_wrapper(99, "task")
        self.assertEqual(len(calls), opencode_run.MAX_ROUNDS)

    def test_raw_json_passthrough(self):
        p, _ = self.run_wrapper(0, "--format", "json", "task")
        self.assertEqual(json.loads(p.stdout.splitlines()[0])["type"], "text")


@unittest.skipUnless(os.environ.get("CODELANDER_OC_E2E") == "1", "set CODELANDER_OC_E2E=1 (needs the opencode binary)")
class TestOpenCodeEndToEnd(unittest.TestCase):
    def test_replay_verifies_every_plugin_feature(self):
        out = os.path.join(tempfile.mkdtemp(), "r.json")
        p = subprocess.run([sys.executable, os.path.join(ROOT, "bench", "opencode_bench.py"), "replay", "--out", out],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=900)
        self.assertEqual(p.returncode, 0, p.stdout[-3000:])


if __name__ == "__main__":
    unittest.main()
