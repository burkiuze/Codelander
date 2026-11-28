import os
import re
import subprocess
import sys
import tempfile
import unittest

from helpers import SCRIPTS

Q = os.path.join(SCRIPTS, "q.py")


def q(*args):
    p = subprocess.run([sys.executable, Q] + list(args), stdout=subprocess.PIPE, text=True)
    return p.returncode, p.stdout


NOISY = (
    "import sys\n"
    "for i in range(500): print('\\x1b[32mchecked case %d ok\\x1b[0m' % i)\n"
    "print('Traceback (most recent call last):')\n"
    "print('  File \"app.py\", line 7, in f')\n"
    "print('AssertionError: expected 3, got 4')\n"
    "for i in range(300): print('progress')\n"
    "print('FAILED (failures=1)')\n"
    "sys.exit(1)\n"
)


class TestQ(unittest.TestCase):
    def test_short_output_untouched(self):
        code, out = q("--", sys.executable, "-c", "print('hello')")
        self.assertEqual(code, 0)
        self.assertEqual(out, "hello\n")  # successful, nothing cut: byte for byte, no header

    def test_short_failure_keeps_header_and_exit_code(self):
        code, out = q("--", sys.executable, "-c", "import sys; print('boom'); sys.exit(2)")
        self.assertEqual(code, 2)
        self.assertEqual(out, "exit=2 lines=1 time=%s\nboom\n" % re.search(r"time=(\S+)", out).group(1))

    def test_errors_outrank_warnings_when_the_budget_is_tight(self):
        # Regression: 90 distinct warnings used up the budget and hid the one real failure.
        script = ("import sys\n"
                  "for i in range(90): print('src/m%02d.py:%d:1: warning: unused variable v%d' % (i, i + 1, i))\n"
                  "print('FAIL: IMPORTANT DIAGNOSTIC')\n"
                  "for i in range(25): print('cleanup step %d done' % i)\n"
                  "sys.exit(1)\n")
        code, out = q("--", sys.executable, "-c", script)
        self.assertEqual(code, 1)
        self.assertIn("FAIL: IMPORTANT DIAGNOSTIC", out)
        self.assertIn("cleanup step 24 done", out)
        self.assertLessEqual(len(out.rstrip("\n").split("\n")), 62)

    def test_one_huge_line_is_capped_visibly_and_logged(self):
        # Regression: a single 24,000-character line passed through whole.
        for ch, n in (("x", 24000), ("ğ", 12000)):  # ASCII, and two-byte UTF-8 characters
            with tempfile.TemporaryDirectory() as tmp:
                p = subprocess.run([sys.executable, Q, "--log", "--", sys.executable, "-c", "print(%r * %d)" % (ch, n)],
                                   stdout=subprocess.PIPE, env=dict(os.environ, TMPDIR=tmp))
                self.assertEqual(p.returncode, 0)
                self.assertLessEqual(len(p.stdout), 16000 + 300)
                text = p.stdout.decode("utf-8")  # raises if a character was split
                self.assertRegex(text, r"\[\d+ bytes omitted\]")
                full = re.search(r"full=(\S+)", text).group(1)
                with open(full, encoding="utf-8") as fh:
                    self.assertEqual(fh.read(), ch * n + "\n")

    def test_long_output_keeps_signal_and_exit_code(self):
        code, out = q("--", sys.executable, "-c", NOISY)
        self.assertEqual(code, 1)
        lines = out.rstrip("\n").split("\n")
        self.assertLessEqual(len(lines), 62)
        self.assertIn("AssertionError: expected 3, got 4", out)
        self.assertIn('File "app.py", line 7', out)
        self.assertIn("FAILED (failures=1)", out)
        self.assertIn("repeated 299 more times", out)
        self.assertNotIn("\x1b[", out)
        self.assertIn("lines omitted", out)

    def test_shell_string(self):
        code, out = q("echo a && echo b && exit 3")
        self.assertEqual(code, 3)
        self.assertIn("a\nb", out)

    def test_missing_command(self):
        code, out = q("--", "definitely-not-a-command-xyz")  # one string: runs through the shell
        self.assertEqual(code, 127)
        self.assertTrue(out.startswith("exit=127 "))
        self.assertIn("definitely-not-a-command-xyz: not found", out)
        code, out = q("--", "definitely-not-a-command-xyz", "--flag")  # argv: q reports it
        self.assertEqual(code, 127)
        self.assertTrue(out.startswith("exit=127 "))
        self.assertIn("[q] command not found: definitely-not-a-command-xyz", out)

    def test_timeout_keeps_exit_code_and_diagnostic(self):
        code, out = q("--timeout", "1", "--", sys.executable, "-c", "import time; print('started', flush=True); time.sleep(5)")
        self.assertEqual(code, 124)
        self.assertTrue(out.startswith("exit=124 "))
        self.assertIn("[q] timed out after 1s", out)


if __name__ == "__main__":
    unittest.main()
