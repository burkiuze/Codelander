import json
import os
import re
import subprocess
import sys
import unittest

from helpers import ROOT, run_hook


def load(rel):
    with open(os.path.join(ROOT, rel)) as fh:
        return json.load(fh)


class TestPackage(unittest.TestCase):
    def test_manifests(self):
        plugin = load(".claude-plugin/plugin.json")
        market = load(".claude-plugin/marketplace.json")
        self.assertEqual(plugin["name"], "codelander")
        self.assertRegex(plugin["version"], r"^\d+\.\d+\.\d+$")
        self.assertEqual(market["plugins"][0]["name"], plugin["name"])

    def test_hook_scripts_exist(self):
        hooks = load("hooks/hooks.json")["hooks"]
        self.assertEqual(set(hooks), {"SessionStart", "PreToolUse", "PostToolUse", "Stop"})
        for groups in hooks.values():
            for g in groups:
                for h in g["hooks"]:
                    script = h["args"][0].replace("${CLAUDE_PLUGIN_ROOT}", ROOT)
                    self.assertTrue(os.path.exists(script), script)

    def test_skill_frontmatter(self):
        with open(os.path.join(ROOT, "skills/codelander/SKILL.md")) as fh:
            text = fh.read()
        m = re.match(r"---\nname: codelander\ndescription: (.+)\n---\n", text)
        self.assertTrue(m)
        self.assertLess(len(m.group(1)), 1024)

    def test_injected_rules_fit_the_hook_limit(self):
        _, out = run_hook("session_start.py", {"cwd": ROOT})
        self.assertLess(len(out["hookSpecificOutput"]["additionalContext"]), 10000)

    def test_commands_have_descriptions(self):
        for name in os.listdir(os.path.join(ROOT, "commands")):
            with open(os.path.join(ROOT, "commands", name)) as fh:
                self.assertRegex(fh.read(), r"\A---\ndescription: .+\n---\n", name)

    def test_adapters_in_sync(self):
        p = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "build_adapters.py"), "--check"],
                           stdout=subprocess.PIPE, text=True)
        self.assertEqual(p.returncode, 0, p.stdout)
        with open(os.path.join(ROOT, "adapters", "AGENTS.md")) as fh:
            text = fh.read()
        self.assertNotIn("{{SKILL_DIR}}", text)
        self.assertNotIn("mem.py", text)

    def test_python38_syntax(self):
        import ast

        for base, _, files in os.walk(ROOT):
            if "/bench/results" in base or "/." in base:
                continue
            for f in files:
                if f.endswith(".py"):
                    with open(os.path.join(base, f)) as fh:
                        ast.parse(fh.read(), feature_version=(3, 8))


if __name__ == "__main__":
    unittest.main()
