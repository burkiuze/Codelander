"""Lean, fixed-model launcher: same model, smaller bill.

    codelander lean [--model ID] [prompt]      any Claude model (default claude-opus-5-5)
    codelander opus [prompt]                   alias of `lean` with the default Opus model

The model you choose is the model that runs; nothing is downgraded. What
changes is what each request carries:

  * --tools trims the built-in tool set to what coding needs (Bash, Read,
    Edit, Write, Glob, Grep). Every tool definition is re-sent on every turn.
    CODELANDER_LEAN_TOOLS=default keeps Claude Code's full set.
  * --strict-mcp-config skips MCP servers from your other configs, whose tool
    schemas are also re-sent every turn. CODELANDER_LEAN_MCP=keep keeps them.
  * the Codelander plugin: compact output, read cache, read gate, project
    memory, short model-agnostic rules, guard and proof gate.

All settings are scoped to the child process.
"""
import os
import re
import sys

DEFAULT_MODEL = "claude-opus-5-5"
LEAN_TOOLS = "Bash,Read,Edit,Write,Glob,Grep"
FULL_ID = re.compile(r"claude-[a-z]+-[0-9]+(?:-[0-9]+)+(?:\[[0-9a-z]+\])?")


def model_id(value, strict=True):
    """Full model IDs only when strict (paired benchmarks must name one model)."""
    value = (value or "").strip()
    if FULL_ID.fullmatch(value) or (not strict and re.fullmatch(r"[\w.\-\[\]]+", value)):
        return value
    raise ValueError("use a full Claude model ID, for example " + DEFAULT_MODEL)


def flags(model, strict=True):
    out = ["--model", model_id(model, strict)]
    tools = os.environ.get("CODELANDER_LEAN_TOOLS", LEAN_TOOLS).strip()
    if tools and tools != "default":
        out += ["--tools", tools]
    if os.environ.get("CODELANDER_LEAN_MCP", "").strip().lower() != "keep":
        out.append("--strict-mcp-config")
    return out


def parse(args):
    model = os.environ.get("CODELANDER_MODEL") or os.environ.get("CODELANDER_OPUS_MODEL") or DEFAULT_MODEL
    rest = list(args)
    if rest[:1] == ["--model"] and len(rest) > 1:
        model, rest = rest[1], rest[2:]
    elif rest and rest[0].startswith("--model="):
        model, rest = rest[0].split("=", 1)[1], rest[1:]
    return model, rest


def command(args, root):
    model, rest = parse(args)
    cmd = ["claude", "--plugin-dir", root] + flags(model, strict=False)
    if rest:
        cmd += ["--", " ".join(rest)]
    return cmd


def launch(args, root):
    try:
        cmd = command(args, root)
        os.execvpe("claude", cmd, dict(os.environ, CODELANDER_PROFILE="lean"))
    except (ValueError, OSError) as exc:
        print("codelander lean: %s" % exc, file=sys.stderr)
        return 1
