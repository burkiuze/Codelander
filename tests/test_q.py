import os
import subprocess
import sys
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
        self.assertEqual(out.split("\n", 1)[1], "hello\n")
        self.assertTrue(out.startswith("exit=0 lines=1"))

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
        code, out = q("--", "definitely-not-a-command-xyz")
        self.assertEqual(code, 127)


if __name__ == "__main__":
    unittest.main()
