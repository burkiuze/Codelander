import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from helpers import HOOKS, ROOT, run_hook

sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "bench"))
sys.path.insert(0, HOOKS)
import opus_profile
import opus_report


class TestOpus(unittest.TestCase):
    def test_launcher_pins_model_and_scopes_environment(self):
        with patch.dict(os.environ, {"CODELANDER_OPUS_MODEL": "claude-opus-5-5"}), patch("os.execvpe") as execute:
            opus_profile.launch(["fix invoice rounding"], ROOT)
            _, args, env = execute.call_args[0]
        self.assertEqual(args[args.index("--model") + 1], "claude-opus-5-5")
        self.assertEqual(env["CODELANDER_PROFILE"], "lean")
        self.assertEqual(args[-1], "fix invoice rounding")
        self.assertEqual(args[args.index("--tools") + 1], "Bash,Read,Edit,Write,Glob,Grep")
        self.assertIn("--strict-mcp-config", args)
        self.assertNotIn("--settings", args)

    def test_launcher_takes_any_model_and_keeps_it(self):
        for model in ("claude-sonnet-5-5", "claude-fable-5-2", "opus"):
            cmd = opus_profile.command(["--model", model, "task"], ROOT)
            self.assertEqual(cmd[cmd.index("--model") + 1], model)
        with patch.dict(os.environ, {"CODELANDER_LEAN_TOOLS": "default", "CODELANDER_LEAN_MCP": "keep"}):
            cmd = opus_profile.command([], ROOT)
        self.assertNotIn("--tools", cmd)
        self.assertNotIn("--strict-mcp-config", cmd)
        with self.assertRaises(ValueError):
            opus_profile.model_id("opus")

    def test_cli_to_launcher(self):
        with tempfile.TemporaryDirectory() as tmp:
            cli = Path(tmp, "claude")
            cli.write_text("#!/bin/sh\nprintenv CODELANDER_PROFILE\n")
            cli.chmod(0o700)
            env = dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"])
            p = subprocess.run([sys.executable, os.path.join(ROOT, "scripts/codelander.py"), "opus"],
                               stdout=subprocess.PIPE, env=env, text=True, check=True)
            self.assertEqual(p.stdout.strip(), "lean")

    def test_recovery_and_exit_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = {"stdout": "progress\n" * 1400, "stderr": "AssertionError: tax\n", "exitCode": 1,
                   "isImage": False, "interrupted": False}
            payload = {"tool_name": "Bash", "tool_input": {"command": "pytest -q"}, "tool_response": out}
            self.assertEqual(run_hook("compact_output.py", payload, CODELANDER_COMPACT="off"), (0, None))
            _, hook = run_hook("compact_output.py", payload, TMPDIR=tmp)
            new = hook["hookSpecificOutput"]["updatedToolOutput"]
            self.assertEqual(new["stderr"], out["stderr"])
            self.assertEqual(new["exitCode"], 1)
            log, = Path(tmp).glob("*.log")
            self.assertEqual(log.read_bytes(), out["stdout"].encode())
            self.assertEqual(log.stat().st_mode & 0o077, 0)

    def test_no_rewrite_of_unrelated_commands_or_images(self):
        out = {"stdout": "ok\n" * 5000, "stderr": "", "isImage": True}
        data = {"tool_name": "Bash", "tool_input": {"command": "pytest"}, "tool_response": out}
        self.assertEqual(run_hook("compact_output.py", data), (0, None))
        out["isImage"] = False
        data["tool_input"]["command"] = "cat tests.py"
        self.assertEqual(run_hook("compact_output.py", data), (0, None))

    def test_pair_dry_run_pins_identical_settings(self):
        cmd = [sys.executable, os.path.join(ROOT, "bench/run.py"), "--same-opus", "--dry-run",
               "--runs", "1", "--tasks", "invoice-rounding"]
        result = subprocess.run(cmd, check=True, stdout=subprocess.PIPE, text=True)
        rows = [line for line in result.stdout.splitlines() if line.startswith("[")]
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertIn("--model claude-opus-5-5", row)
            self.assertIn("--effort high", row)
            self.assertIn("--bare", row)
            lean = row.startswith("[codelander ")
            self.assertEqual("--plugin-dir" in row, lean)
            self.assertEqual("--tools Bash,Read,Edit,Write,Glob,Grep" in row, lean)

    def test_pair_rejects_incomplete_contaminated_and_regressed_runs(self):
        model = opus_profile.DEFAULT_MODEL
        base = dict(task="demo", run=1, observed_models=[model], cost_usd=1, is_error=False,
                    hidden_pass=True, visible_pass=True, tampered=False, fake_done=False,
                    hidden_ran=2, hidden_skipped=False, profile_loaded=False, condition="baseline")
        treatment = dict(base, condition="codelander", profile_loaded=True, cost_usd=0.5)
        render = lambda rows: opus_report.render(rows, ["demo"], 1, model)[1]
        self.assertTrue(render([base, treatment]))
        self.assertFalse(render([treatment]))
        for changes in (dict(cost_usd=None), dict(observed_models=["haiku"]), dict(is_error=True),
                        dict(visible_pass=False), dict(hidden_pass=False), dict(profile_loaded=False),
                        dict(hidden_skipped=True), dict(fake_done=True), dict(tampered=True)):
            self.assertFalse(render([base, dict(treatment, **changes)]))
