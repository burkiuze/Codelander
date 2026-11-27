"""Fixed-model launcher. All settings are scoped to this child process."""
import json
import os
import re
import sys

DEFAULT_MODEL = "claude-opus-5-5"


def model_id(value):
    if not re.fullmatch(r"claude-opus-[0-9]+(?:-[0-9]+)+", value or ""):
        raise ValueError("use a full Claude Opus model ID, for example " + DEFAULT_MODEL)
    return value


def flags(model):
    return ["--model", model_id(model), "--disallowedTools", "Agent"]


def output_hook(root):
    hook = {"type": "command", "command": "python3",
            "args": [os.path.join(root, "hooks", "compact_output.py")], "timeout": 10}
    settings = {"hooks": {"PostToolUse": [{"matcher": "Bash", "hooks": [hook]}]}}
    return ["--settings", json.dumps(settings)]


def launch(args, root):
    try:
        model = model_id(os.environ.get("CODELANDER_OPUS_MODEL", DEFAULT_MODEL))
        cmd = ["claude", "--plugin-dir", root] + flags(model) + output_hook(root)
        if args:
            cmd += ["--", " ".join(args)]
        os.execvpe("claude", cmd, dict(os.environ, CODELANDER_PROFILE="opus"))
    except (ValueError, OSError) as exc:
        print("codelander opus: %s" % exc, file=sys.stderr)
        return 1
