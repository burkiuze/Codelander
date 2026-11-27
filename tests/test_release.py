import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from helpers import ROOT, SCRIPTS, run_hook
from test_proof_gate import DONE, Turn

sys.path.insert(0, SCRIPTS)
import mem


class TestRelease(unittest.TestCase):
    def test_incomplete_check_has_no_proof(self):
        turn = Turn().edit().bash("pytest -q")
        turn.entries.pop()
        self.assertEqual(turn.gate(DONE), "block")

    def test_project_off_applies_to_all_hook_entrypoints(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".codelander-off").touch()
            sub = root / "pkg"
            sub.mkdir()
            payload = dict(cwd=str(sub), tool_name="Edit", tool_input=dict(file_path="tests/test_a.py",
                           old_string="assert True", new_string="pass"))
            for script, args in [("guard.py", []), ("memory.py", ["post"]), ("session_start.py", [])]:
                self.assertEqual(run_hook(script, payload, args=args), (0, None))
            self.assertIsNone(Turn().edit().gate(DONE, cwd=str(sub)))

    def test_slice_uses_current_bytes_even_after_same_length_edit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "demo.py")
            path.write_text("def one():\n    return 1\n")
            memory = mem.Memory(root=tmp)
            memory.data = {"files": {"demo.py": mem.index_file(tmp, "demo.py")}}
            path.write_text("def two():\n    return 2\n")
            self.assertIn("return 2", memory.slice_symbol("demo.py", "two"))
            with self.assertRaises(SystemExit):
                memory.slice_symbol("demo.py", "one")

    def test_slice_rejects_ambiguous_and_external_definitions(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
            root = Path(tmp)
            (root / "a.py").write_text("def f(): pass\ndef f(): pass\n")
            target = Path(outside, "private.py")
            target.write_text("def f(): pass\n")
            (root / "linked.py").symlink_to(target)
            memory = mem.Memory(root=tmp)
            for name in ["a.py", "linked.py"]:
                with self.assertRaises(SystemExit):
                    memory.slice_symbol(name, "f")
            self.assertIsNone(mem.index_file(tmp, "linked.py"))

    def test_cursor_preserves_user_rule(self):
        with tempfile.TemporaryDirectory() as tmp:
            rule = Path(tmp, ".cursor/rules/codelander.mdc")
            rule.parent.mkdir(parents=True)
            rule.write_text("custom project rule")
            for extra in ([], ["--uninstall"]):
                result = subprocess.run(["bash", os.path.join(ROOT, "install.sh"), "cursor", tmp] + extra,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(rule.read_text(), "custom project rule")

    def test_project_adapters_install_repeat_and_uninstall(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            agents = project / "AGENTS.md"
            agents.write_text("Existing project rules\n")
            for target, dest in [("codex", agents), ("cursor", project / ".cursor/rules/codelander.mdc")]:
                cmd = ["bash", os.path.join(ROOT, "install.sh"), target, tmp]
                subprocess.run(cmd, check=True, stdout=subprocess.PIPE)
                initial = dest.read_bytes()
                self.assertIn(b"mem slice", initial)
                subprocess.run(cmd, check=True, stdout=subprocess.PIPE)
                self.assertEqual(dest.read_bytes(), initial)
                subprocess.run(cmd + ["--uninstall"], check=True, stdout=subprocess.PIPE)
            self.assertEqual(agents.read_text(), "Existing project rules\n")
            self.assertFalse(dest.exists())
