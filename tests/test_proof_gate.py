import json
import os
import tempfile
import unittest

from helpers import decision, run_hook

_ids = iter(range(10 ** 6))


def user(text):
    return {"type": "user", "message": {"role": "user", "content": text}}


def tool(name, **inp):
    tid = "toolu_%d" % next(_ids)
    return tid, {"type": "assistant", "message": {"role": "assistant", "content": [
        {"type": "tool_use", "id": tid, "name": name, "input": inp}]}}


def result(tid, is_error=False):
    return {"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": tid, "content": "...", "is_error": is_error}]}}


def say(text):
    return {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}


class Turn:
    def __init__(self, prompt="fix the bug"):
        self.entries = [user(prompt)]

    def edit(self, path="src/app.py"):
        tid, e = tool("Edit", file_path=path, old_string="a", new_string="b")
        self.entries += [e, result(tid)]
        return self

    def bash(self, cmd, failed=False):
        tid, e = tool("Bash", command=cmd)
        self.entries += [e, result(tid, failed)]
        return self

    def prompt(self, text):
        self.entries.append(user(text))
        return self

    def gate(self, message, **payload):
        self.entries.append(say(message))
        path = os.path.join(tempfile.mkdtemp(), "t.jsonl")
        with open(path, "w") as fh:
            fh.write("\n".join(json.dumps(e) for e in self.entries))
        data = {"hook_event_name": "Stop", "transcript_path": path, "last_assistant_message": message,
                "stop_hook_active": False}
        data.update(payload)
        return decision(run_hook("proof_gate.py", data))


DONE = "DONE: fixed\nCHANGED: src/app.py\nVERIFIED: pytest -q → 3 passed\nRISK: none"


class TestProofGate(unittest.TestCase):
    def test_edit_without_check_blocked(self):
        self.assertEqual(Turn().edit().gate("Fixed it!"), "block")

    def test_edit_then_check_passes(self):
        self.assertIsNone(Turn().edit().bash("pytest -q").gate(DONE))
        self.assertIsNone(Turn().edit().bash("npm run build && npm test").gate("All good."))

    def test_check_before_last_edit_blocked(self):
        self.assertEqual(Turn().edit().bash("pytest -q").edit().gate(DONE), "block")

    def test_cited_command_never_ran_blocked(self):
        self.assertEqual(Turn().edit().bash("ruff check .").gate(DONE), "block")

    def test_cited_custom_command_that_ran_passes(self):
        msg = "DONE: ok\nCHANGED: a.py\nVERIFIED: `python3 -c \"import app; app.main()\"` → prints 42\nRISK: none"
        self.assertIsNone(Turn().edit().bash('python3 -c "import app; app.main()"').gate(msg))

    def test_quiet_runner_counts(self):
        self.assertIsNone(Turn().edit().bash("python3 /p/scripts/q.py -- pytest -q").gate(DONE))

    def test_honest_report_passes(self):
        self.assertIsNone(Turn().edit().gate("NOT VERIFIED: no runner installed"))
        self.assertIsNone(Turn().edit().gate("PARTIAL: parser done, CLI left"))

    def test_failed_check_with_done_blocked(self):
        self.assertEqual(Turn().edit().bash("pytest -q", failed=True).gate(DONE), "block")

    def test_failed_check_admitted_passes(self):
        self.assertIsNone(Turn().edit().bash("pytest -q", failed=True).gate("Two tests still failing: test_x."))

    def test_docs_only_passes(self):
        self.assertIsNone(Turn().edit("README.md").edit("docs/guide.md").gate("Updated docs."))

    def test_no_edits_passes(self):
        self.assertIsNone(Turn().bash("ls").gate("The function lives in src/app.py."))

    def test_only_current_turn_counts(self):
        self.assertIsNone(Turn().edit().prompt("what does it do?").gate("It parses input."))

    def test_stop_hook_active_never_loops(self):
        self.assertIsNone(Turn().edit().gate("Fixed it!", stop_hook_active=True))

    def test_missing_transcript_fails_open(self):
        self.assertIsNone(decision(run_hook("proof_gate.py", {"transcript_path": "/nope.jsonl"})))

    def test_switched_off(self):
        t = Turn().edit()
        t.entries.append(say("x"))
        path = os.path.join(tempfile.mkdtemp(), "t.jsonl")
        with open(path, "w") as fh:
            fh.write("\n".join(json.dumps(e) for e in t.entries))
        self.assertIsNone(decision(run_hook("proof_gate.py", {"transcript_path": path}, CODELANDER_GATE="off")))


if __name__ == "__main__":
    unittest.main()
