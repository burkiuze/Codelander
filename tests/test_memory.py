import os
import subprocess
import sys
import tempfile
import time
import unittest

from helpers import SCRIPTS, clean_env, decision, run_hook

sys.path.insert(0, SCRIPTS)
import mem  # noqa: E402

BIG_PY = '"""Billing engine."""\n\n' + "\n".join(
    "def charge_%d(amount):\n    return amount * %d\n\n" % (i, i) for i in range(200)
) + "\nclass Ledger:\n    def post(self, entry):\n        return entry\n"


def make_project():
    root = os.path.realpath(tempfile.mkdtemp(prefix="proj-"))
    files = {
        "billing.py": BIG_PY,
        "web/server.ts": "// HTTP server.\nexport async function handleRequest(req: Req) {\n  return 1\n}\n\n"
                         "export class Router {\n  route(path: string) {\n    return path\n  }\n}\n"
                         "export const parseQuery = (q: string) => q.split('&')\n"
                         "export interface Req { url: string }\n",
        "cmd/main.go": "package main\n\n// Entry point.\nfunc main() {\n}\n\nfunc (s *Server) Start() error {\n\treturn nil\n}\n"
                       "\ntype Server struct {\n}\n",
        "README.md": "# Demo project\n\n## Setup\n",
        "node_modules/x/index.js": "function ignored() {}\n",
        "package-lock.json": "{}",
        "logo.png": "\x89PNG\x00\x00",
    }
    for rel, text in files.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as fh:
            fh.write(text)
    return root


class TestIndex(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        os.environ["CODELANDER_HOME"] = self.home
        self.root = make_project()
        self.m = mem.Memory(root=self.root)
        self.m.refresh()

    def tearDown(self):
        os.environ.pop("CODELANDER_HOME", None)

    def test_new_project_gets_its_own_folder(self):
        self.assertTrue(self.m.dir.startswith(os.path.join(self.home, "memory")))
        self.assertTrue(os.path.basename(self.m.dir).startswith(os.path.basename(self.root) + "-"))
        other = mem.Memory(root=make_project())
        self.assertNotEqual(other.dir, self.m.dir)
        self.assertTrue(os.path.exists(os.path.join(self.m.dir, "index.json")))
        self.assertTrue(os.path.exists(os.path.join(self.m.dir, "MAP.md")))

    def test_ignores_vendor_lockfiles_binaries(self):
        files = self.m.load()["files"]
        self.assertEqual(sorted(files), ["README.md", "billing.py", "cmd/main.go", "web/server.ts"])

    def test_symbols_and_ranges(self):
        f = self.m.load()["files"]
        py = {s[0]: s for s in f["billing.py"]["symbols"]}
        self.assertEqual(py["charge_0"][1:], ["fn", 3, 4])
        self.assertEqual(py["Ledger"][1], "class")
        self.assertEqual(py["post"][1], "fn")
        self.assertEqual(f["billing.py"]["summary"], "Billing engine.")
        ts = {s[0]: s[1] for s in f["web/server.ts"]["symbols"]}
        self.assertEqual(ts, {"handleRequest": "fn", "Router": "class", "route": "method", "parseQuery": "fn", "Req": "type"})
        self.assertEqual(f["web/server.ts"]["summary"], "HTTP server.")
        go = {s[0]: s[1] for s in f["cmd/main.go"]["symbols"]}
        self.assertEqual(go, {"main": "fn", "Start": "fn", "Server": "type"})

    def test_find_ranks_symbol_hits(self):
        hits = self.m.find("handleRequest")
        self.assertEqual(hits[0][0], "web/server.ts")
        out = self.m.render_entry(*hits[0])
        self.assertIn("handleRequest fn L2-4", out)
        self.assertEqual(self.m.find("Ledger")[0][0], "billing.py")
        self.assertEqual(self.m.find("zzzz-nothing"), [])

    def test_notes_survive_and_go_stale(self):
        self.m.add_note("billing.py", "charges are in cents; never floats")
        self.m.add_note("*", "run tests with make test")
        self.assertEqual(self.m.notes_for("billing.py"), [("charges are in cents; never floats", False)])
        self.assertIn("run tests with make test", self.m.summary())
        self.assertEqual(self.m.find("cents")[0][0], "billing.py")
        time.sleep(1.1)
        with open(os.path.join(self.root, "billing.py"), "a") as fh:
            fh.write("\ndef refund(x):\n    return -x\n")
        self.m.update_file("billing.py")
        self.assertEqual(self.m.notes_for("billing.py"), [("charges are in cents; never floats", True)])
        self.assertIn("stale", self.m.render_entry("billing.py"))
        self.assertIn("refund", [s[0] for s in self.m.load()["files"]["billing.py"]["symbols"]])

    def test_incremental_refresh(self):
        r = self.m.refresh()
        self.assertEqual((r["added"], r["changed"], r["removed"]), (0, 0, 0))
        os.remove(os.path.join(self.root, "README.md"))
        with open(os.path.join(self.root, "new.py"), "w") as fh:
            fh.write("def fresh():\n    pass\n")
        r = self.m.refresh()
        self.assertEqual((r["added"], r["removed"]), (1, 1))

    def test_home_is_too_broad(self):
        self.assertTrue(mem.too_broad(os.path.expanduser("~")))
        self.assertTrue(mem.too_broad("/"))
        self.assertFalse(mem.too_broad(self.root))

    def test_cli(self):
        env = clean_env(home=self.home)
        run = lambda *a: subprocess.run([sys.executable, os.path.join(SCRIPTS, "mem.py"), "--root", self.root] + list(a),
                                        stdout=subprocess.PIPE, text=True, env=env).stdout
        self.assertIn("handleRequest fn L2-4", run("find", "request", "handler"))
        self.assertIn("noted web/server.ts", run("note", os.path.join(self.root, "web/server.ts"), "routes live here"))
        self.assertIn("note: routes live here", run("show", "web/server.ts"))
        self.assertIn("4 files mapped", run("status"))


class TestHooks(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.root = make_project()
        env = clean_env(home=self.home)
        subprocess.run([sys.executable, os.path.join(SCRIPTS, "mem.py"), "--root", self.root, "refresh"],
                       stdout=subprocess.PIPE, env=env, check=True)
        self.big = os.path.join(self.root, "billing.py")

    def read(self, session="s1", **inp):
        payload = {"tool_name": "Read", "tool_input": dict({"file_path": self.big}, **inp), "cwd": self.root,
                   "session_id": session}
        return run_hook("memory.py", payload, args=["read"], home=self.home)

    def test_first_full_read_gets_map_then_goes_through(self):
        code, out = self.read()
        self.assertEqual(decision((code, out)), "deny")
        reason = out["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertIn("billing.py", reason)
        self.assertIn("charge_0 fn L3-4", reason)
        self.assertIsNone(decision(self.read()))
        self.assertEqual(decision(self.read(session="s2")), "deny")

    def test_ranged_reads_and_small_files_pass(self):
        self.assertIsNone(decision(self.read(offset=10, limit=20)))
        small = {"tool_name": "Read", "tool_input": {"file_path": os.path.join(self.root, "cmd/main.go")},
                 "cwd": self.root, "session_id": "s"}
        self.assertIsNone(decision(run_hook("memory.py", small, args=["read"], home=self.home)))

    def test_changed_file_passes(self):
        time.sleep(1.1)
        with open(self.big, "a") as fh:
            fh.write("\n# changed\n")
        self.assertIsNone(decision(self.read()))

    def test_switches(self):
        self.assertIsNone(decision(run_hook("memory.py", {"tool_name": "Read", "tool_input": {"file_path": self.big},
                                                          "cwd": self.root}, args=["read"], home=self.home,
                                            CODELANDER_READ_GATE="off")))

    def test_post_edit_reindexes(self):
        time.sleep(1.1)
        with open(os.path.join(self.root, "web/server.ts"), "a") as fh:
            fh.write("export function shutdown() {}\n")
        run_hook("memory.py", {"tool_name": "Edit", "tool_input": {"file_path": os.path.join(self.root, "web/server.ts")},
                               "cwd": self.root}, args=["post"], home=self.home)
        os.environ["CODELANDER_HOME"] = self.home
        try:
            syms = [s[0] for s in mem.Memory(root=self.root).load()["files"]["web/server.ts"]["symbols"]]
        finally:
            os.environ.pop("CODELANDER_HOME")
        self.assertIn("shutdown", syms)

    def test_session_start_builds_memory_for_new_project(self):
        root = make_project()
        code, out = run_hook("session_start.py", {"cwd": root, "source": "startup"}, home=self.home)
        ctx = out["hookSpecificOutput"]["additionalContext"]
        self.assertLess(len(ctx), 10000)
        self.assertIn("## Memory", ctx)
        self.assertIn("4 files mapped", ctx)
        self.assertIn(os.path.join(SCRIPTS, "mem.py"), ctx)
        self.assertNotIn("{{SKILL_DIR}}", ctx)
        self.assertNotIn("plugin-only", ctx)

    def test_session_start_modes(self):
        root = make_project()
        _, out = run_hook("session_start.py", {"cwd": root}, home=self.home, CODELANDER_MODE="ultra")
        self.assertIn("Current mode: ultra", out["hookSpecificOutput"]["additionalContext"])
        _, out = run_hook("session_start.py", {"cwd": root}, home=self.home, CODELANDER_MODE="off")
        ctx = out["hookSpecificOutput"]["additionalContext"]
        self.assertNotIn("Report block", ctx)
        self.assertIn("## This project", ctx)
        _, out = run_hook("session_start.py", {"cwd": root}, home=self.home, CODELANDER_MODE="off", CODELANDER_MEMORY="off")
        self.assertIsNone(out)
        open(os.path.join(root, ".codelander-off"), "w").close()
        self.assertEqual(run_hook("session_start.py", {"cwd": root}, home=self.home), (0, None))

    def test_session_start_skips_home_dir(self):
        _, out = run_hook("session_start.py", {"cwd": os.path.expanduser("~")}, home=self.home)
        self.assertNotIn("## Memory", out["hookSpecificOutput"]["additionalContext"])


if __name__ == "__main__":
    unittest.main()
