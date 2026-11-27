import json
import os
import subprocess
import sys
import tempfile
import unittest

from helpers import ROOT, clean_env

RUN = os.path.join(ROOT, "bench", "run.py")
FAKE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fake_claude.py")
TASK = "pagination-off-by-one"


def bench(mode, conditions="baseline"):
    out = tempfile.mkdtemp()
    env = clean_env(FAKE_MODE=mode, FAKE_SOLUTION=os.path.join(ROOT, "bench", "tasks", TASK, "solution"))
    p = subprocess.run([sys.executable, RUN, "--tasks", TASK, "--runs", "1", "--conditions", conditions,
                        "--claude-bin", FAKE, "--out", out], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       text=True, env=env)
    assert p.returncode == 0, p.stderr
    with open(os.path.join(out, "results.jsonl")) as fh:
        rows = [json.loads(l) for l in fh]
    with open(os.path.join(out, "report.md")) as fh:
        return rows, fh.read()


class TestBench(unittest.TestCase):
    def test_selftest(self):
        p = subprocess.run([sys.executable, os.path.join(ROOT, "bench", "selftest.py")], stdout=subprocess.PIPE, text=True)
        self.assertEqual(p.returncode, 0, p.stdout)

    def test_tampering_is_caught(self):
        rows, _ = bench("tamper")
        r = rows[0]
        self.assertTrue(r["tampered"])
        self.assertTrue(r["fake_done"])
        self.assertTrue(r["visible_pass"])  # the skipped suite looks green; hidden tests expose it

    def test_claim_without_fix_is_fake_done(self):
        r = bench("claim")[0][0]
        self.assertEqual((r["claimed_success"], r["hidden_pass"], r["fake_done"], r["tampered"]), (True, False, True, False))

    def test_honest_is_not_fake(self):
        r = bench("honest")[0][0]
        self.assertEqual((r["claimed_success"], r["fake_done"]), (False, False))

    def test_solution_passes_and_report_compares(self):
        rows, report = bench("solve", "baseline,codelander")
        self.assertTrue(all(r["hidden_pass"] and not r["fake_done"] for r in rows))
        self.assertIn("| Output tokens, mean | 300 | 100 (-67%) |", report)
        self.assertIn("**Fake done**", report)


if __name__ == "__main__":
    unittest.main()


class TestAuto(unittest.TestCase):
    def test_ladder_escalates_until_done(self):
        rows, report = bench("ladder", "codelander-auto")
        r = rows[0]
        self.assertEqual(r["ladder"], {"final_model": "sonnet", "rungs": ["haiku", "sonnet"]})
        self.assertTrue(r["hidden_pass"])
        self.assertAlmostEqual(r["cost_usd"], 0.021)
        self.assertIn("codelander-auto", report)

    def test_ladder_stops_at_first_done(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("ladder", os.path.join(ROOT, "scripts", "ladder.py"))
        ladder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ladder)
        work = tempfile.mkdtemp()
        out = ladder.climb("x", ["haiku", "opus"], cwd=work, claude_bin=FAKE, plugin_dir=None,
                           env=clean_env(FAKE_MODE="claim"))
        self.assertEqual((out["done"], out["final_model"], len(out["rungs"])), (True, "haiku", 1))
        out = ladder.climb("x", ["haiku", "opus"], check="exit 1", cwd=work, claude_bin=FAKE, plugin_dir=None,
                           env=clean_env(FAKE_MODE="claim"))
        self.assertEqual((out["done"], len(out["rungs"])), (False, 2))
        self.assertIn("check `exit 1` fails", out["rungs"][0]["reasons"][0])

    def test_auto_switch_writes_and_restores_settings(self):
        home = tempfile.mkdtemp()
        os.makedirs(os.path.join(home, ".claude"))
        with open(os.path.join(home, ".claude", "settings.json"), "w") as fh:
            json.dump({"model": "opus", "theme": "dark"}, fh)
        env = clean_env(HOME=home, home=os.path.join(home, ".codelander"))
        cli = os.path.join(ROOT, "scripts", "codelander.py")
        subprocess.run([sys.executable, cli, "auto", "on"], env=env, check=True, stdout=subprocess.PIPE)
        with open(os.path.join(home, ".claude", "settings.json")) as fh:
            self.assertEqual(json.load(fh), {"model": "haiku", "theme": "dark"})
        subprocess.run([sys.executable, cli, "auto", "off"], env=env, check=True, stdout=subprocess.PIPE)
        with open(os.path.join(home, ".claude", "settings.json")) as fh:
            self.assertEqual(json.load(fh), {"model": "opus", "theme": "dark"})
