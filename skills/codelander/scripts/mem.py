#!/usr/bin/env python3
"""Codelander Memory: a per-project map so the agent stops re-reading code.

Every project gets its own folder under ~/.codelander/memory/ (override with
CODELANDER_HOME). It holds:

  index.json   every source file: line count, a one-line summary, and its
               symbols (functions, classes, types...) with line ranges
  MAP.md       the same map rendered for humans and agents
  notes        what the agent learned about a file, tied to the file's hash so
               a note is flagged stale when the file changes

The map is built by static parsing (no model calls, nothing leaves the
machine) and refreshed incrementally: unchanged files are skipped by mtime and
size, edited files are re-indexed by the PostToolUse hook.

    mem.py find <words...>       best-matching files, symbols with line ranges, notes
    mem.py show <path>           everything known about one file
    mem.py note <path|*> <text>  remember something (* = whole project)
    mem.py refresh               re-index changed files, rewrite MAP.md
    mem.py status                one-paragraph summary
    mem.py where                 print the memory folder
    mem.py forget --yes          delete this project's memory
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import time

VERSION = 1
PARSER = 2  # bump when symbol extraction changes; forces a re-index but keeps notes
MAX_FILES = int(os.environ.get("CODELANDER_MEM_MAX_FILES", "8000"))
MAX_BYTES = 1_000_000
IGNORE_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "bower_components", "dist", "build", "out", "target", "vendor",
    ".venv", "venv", "env", "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache", ".tox", ".nox",
    ".next", ".nuxt", ".svelte-kit", ".turbo", ".cache", ".parcel-cache", "coverage", ".idea", ".vscode",
    ".gradle", ".terraform", "Pods", "DerivedData", ".codelander",
}
SKIP_FILES = re.compile(
    r"(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|poetry\.lock|Cargo\.lock|Gemfile\.lock|composer\.lock|"
    r"go\.sum|uv\.lock|bun\.lockb)$|\.(min\.(js|css)|map|lock|png|jpe?g|gif|webp|ico|svg|pdf|zip|gz|tgz|bz2|xz|7z|"
    r"jar|war|class|o|so|dylib|dll|exe|bin|wasm|pyc|woff2?|ttf|otf|eot|mp[34]|mov|avi|wav|sqlite3?|db|parquet|"
    r"pkl|npy|npz|onnx|pt|ckpt|safetensors)$",
    re.IGNORECASE,
)

LANG = {
    ".py": "py", ".pyi": "py",
    ".js": "js", ".jsx": "js", ".mjs": "js", ".cjs": "js", ".ts": "js", ".tsx": "js", ".mts": "js", ".cts": "js",
    ".vue": "js", ".svelte": "js",
    ".go": "go", ".rs": "rs", ".rb": "rb", ".php": "php",
    ".java": "jvm", ".kt": "jvm", ".kts": "jvm", ".scala": "jvm", ".cs": "jvm", ".swift": "swift",
    ".c": "c", ".h": "c", ".cc": "c", ".cpp": "c", ".cxx": "c", ".hpp": "c", ".hh": "c", ".m": "c", ".mm": "c",
    ".md": "md", ".mdx": "md", ".sh": "sh", ".bash": "sh", ".zsh": "sh",
    ".sql": "sql", ".ex": "ex", ".exs": "ex", ".lua": "lua", ".dart": "dart",
}

KW = r"(?!(?:if|for|while|switch|catch|return|function|else|do|try|new|await|typeof|sizeof|with)\b)"
PATTERNS = {
    "py": [
        (r"^(?P<i>[ \t]{0,8})(?:async\s+)?def\s+(?P<n>\w+)", "fn"),
        (r"^(?P<i>[ \t]{0,8})class\s+(?P<n>\w+)", "class"),
        (r"^(?P<i>)(?P<n>[A-Z][A-Z0-9_]{2,})\s*[:=]", "const"),
    ],
    "js": [
        (r"^(?P<i>\s*)(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s*\*?\s*(?P<n>[\w$]+)", "fn"),
        (r"^(?P<i>\s*)(?:export\s+)?(?:default\s+)?(?:abstract\s+)?class\s+(?P<n>[\w$]+)", "class"),
        (r"^(?P<i>\s*)(?:export\s+)?(?:const|let|var)\s+(?P<n>[\w$]+)\s*(?::[^=]+)?=\s*(?:async\s+)?(?:\([^)]*\)|[\w$]+)\s*(?::[^=]+)?=>", "fn"),
        (r"^(?P<i>\s*)(?:export\s+)?(?:declare\s+)?(?:interface|type|enum)\s+(?P<n>[\w$]+)", "type"),
        (r"^(?P<i>[ \t]{2,4})(?:public\s+|private\s+|protected\s+|static\s+|async\s+|readonly\s+|get\s+|set\s+)*" + KW + r"(?P<n>[\w$]+)\s*\([^)]*\)\s*(?::[^{]+)?\{\s*$", "method"),
    ],
    "go": [
        (r"^(?P<i>)func\s+(?:\([^)]*\)\s*)?(?P<n>\w+)", "fn"),
        (r"^(?P<i>)type\s+(?P<n>\w+)\s+(?:struct|interface)", "type"),
    ],
    "rs": [
        (r"^(?P<i>\s*)(?:pub(?:\([\w:]+\))?\s+)?(?:async\s+)?(?:unsafe\s+)?(?:const\s+)?fn\s+(?P<n>\w+)", "fn"),
        (r"^(?P<i>\s*)(?:pub(?:\([\w:]+\))?\s+)?(?:struct|enum|trait|union|type)\s+(?P<n>\w+)", "type"),
        (r"^(?P<i>\s*)impl(?:<[^>]*>)?\s+(?P<n>[\w:<>, ]+?)\s*(?:for\s+[\w:<>]+\s*)?\{", "impl"),
    ],
    "rb": [
        (r"^(?P<i>\s*)def\s+(?P<n>(?:self\.)?[\w?!=]+)", "fn"),
        (r"^(?P<i>\s*)(?:class|module)\s+(?P<n>[\w:]+)", "class"),
    ],
    "php": [
        (r"^(?P<i>\s*)(?:public\s+|private\s+|protected\s+|static\s+|abstract\s+|final\s+)*function\s+(?P<n>\w+)", "fn"),
        (r"^(?P<i>\s*)(?:abstract\s+|final\s+)?(?:class|interface|trait|enum)\s+(?P<n>\w+)", "class"),
    ],
    "jvm": [
        (r"^(?P<i>\s*)(?:[\w@]+\s+)*(?:class|interface|enum|object|record|struct)\s+(?P<n>\w+)", "class"),
        (r"^(?P<i>\s*)(?:[\w@]+\s+)*fun\s+(?:<[^>]*>\s*)?(?:[\w.]+\.)?(?P<n>\w+)\s*\(", "fn"),
        (r"^(?P<i>\s*)(?:public|private|protected|internal|static|final|override|abstract|async|virtual|synchronized)\s+(?:[\w<>\[\],.?]+\s+)+" + KW + r"(?P<n>\w+)\s*\([^;]*$", "method"),
    ],
    "swift": [
        (r"^(?P<i>\s*)(?:[\w@]+\s+)*func\s+(?P<n>\w+)", "fn"),
        (r"^(?P<i>\s*)(?:[\w@]+\s+)*(?:class|struct|enum|protocol|extension|actor)\s+(?P<n>\w+)", "type"),
    ],
    "c": [
        (r"^(?P<i>)(?:static\s+|inline\s+|extern\s+|const\s+|unsigned\s+|struct\s+)*[\w:<>*&]+[\s*&]+" + KW + r"(?P<n>[\w:~]+)\s*\([^;]*$", "fn"),
        (r"^(?P<i>)(?:typedef\s+)?(?:struct|class|enum|union)\s+(?P<n>\w+)\s*\{?\s*$", "type"),
    ],
    "md": [(r"^(?P<i>)#{1,3}\s+(?P<n>.+?)\s*#*\s*$", "h")],
    "sh": [(r"^(?P<i>)(?:function\s+)?(?P<n>[\w-]+)\s*\(\)\s*\{", "fn")],
    "sql": [(r"(?i)^(?P<i>)create\s+(?:or\s+replace\s+)?(?:table|view|function|procedure|index|trigger)\s+(?:if\s+not\s+exists\s+)?(?P<n>[\w.\"]+)", "def")],
    "ex": [(r"^(?P<i>\s*)(?:defp?|defmacro)\s+(?P<n>[\w?!]+)", "fn"), (r"^(?P<i>\s*)defmodule\s+(?P<n>[\w.]+)", "module")],
    "lua": [(r"^(?P<i>\s*)(?:local\s+)?function\s+(?P<n>[\w.:]+)", "fn")],
    "dart": [(r"^(?P<i>\s*)(?:abstract\s+)?class\s+(?P<n>\w+)", "class")],
}
COMPILED = {k: [(re.compile(p), kind) for p, kind in v] for k, v in PATTERNS.items()}


# ---------------------------------------------------------------------------
# Locations
# ---------------------------------------------------------------------------


def project_root(cwd=None):
    cwd = os.path.abspath(cwd or os.getcwd())
    try:
        out = subprocess.run(
            ["git", "-C", cwd, "rev-parse", "--show-toplevel"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=5,
        )
        if out.returncode == 0 and out.stdout.strip():
            return os.path.abspath(out.stdout.strip())
    except Exception:
        pass
    return cwd


def memory_home():
    return os.path.abspath(os.path.expanduser(os.environ.get("CODELANDER_HOME") or "~/.codelander"))


def project_id(root):
    name = re.sub(r"[^\w.-]+", "-", os.path.basename(root.rstrip(os.sep)) or "root").strip("-") or "root"
    return "%s-%s" % (name, hashlib.sha1(root.encode("utf-8")).hexdigest()[:8])


def memory_dir(root):
    return os.path.join(memory_home(), "memory", project_id(root))


def too_broad(root):
    home = os.path.abspath(os.path.expanduser("~"))
    return root in ("/", home) or len(root.rstrip(os.sep).split(os.sep)) <= 1


# ---------------------------------------------------------------------------
# Indexing
# ---------------------------------------------------------------------------


def list_files(root):
    files = None
    try:
        out = subprocess.run(
            ["git", "-C", root, "ls-files", "-co", "--exclude-standard", "-z"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=20,
        )
        if out.returncode == 0:
            files = [f for f in out.stdout.decode("utf-8", "replace").split("\0") if f]
            files = [f for f in files if not (set(f.split("/")[:-1]) & IGNORE_DIRS)]
    except Exception:
        files = None
    if files is None:
        files = []
        for base, dirs, names in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d not in IGNORE_DIRS and not d.startswith("."))
            for n in sorted(names):
                files.append(os.path.relpath(os.path.join(base, n), root).replace(os.sep, "/"))
                if len(files) > MAX_FILES * 2:
                    break
    return [f for f in files if not SKIP_FILES.search(f)]


def file_hash(data):
    return hashlib.sha1(data).hexdigest()[:16]


def summarize(text, lang):
    head = text[:3000]
    if lang == "py":
        m = re.match(r'\s*(?:#![^\n]*\n)?(?:#[^\n]*\n)*\s*(?:[rRuU]?("""|\'\'\'))\s*(.+?)\s*(?:\n|\1)', head)
        if m:
            return m.group(2).strip()[:100]
    if lang in ("js", "jvm", "c", "go", "rs", "swift", "php", "dart"):
        m = re.match(r"\s*(?:/\*\*?\s*\n?\s*\*?\s*(.+?)\s*(?:\*/|\n)|//[/!]?\s*(.+?)\s*\n)", head)
        if m:
            s = (m.group(1) or m.group(2) or "").strip()
            if s and not re.match(r"(?i)(copyright|license|eslint|@ts-|prettier|SPDX)", s):
                return s[:100]
    if lang in ("sh", "rb", "ex", "py"):
        m = re.match(r"\s*(?:#![^\n]*\n)?\s*#\s*(.+?)\s*\n", head)
        if m and not re.match(r"(?i)(copyright|license|-\*-|frozen_string)", m.group(1)):
            return m.group(1)[:100]
    if lang == "md":
        m = re.search(r"^#\s+(.+)$", head, re.MULTILINE)
        if m:
            return m.group(1).strip()[:100]
    return ""


def symbols_of(lines, lang):
    pats = COMPILED.get(lang)
    if not pats:
        return []
    found = []
    for no, line in enumerate(lines, 1):
        if len(line) > 400:
            continue
        for rx, kind in pats:
            m = rx.match(line)
            if m:
                indent = len(m.group("i").expandtabs(4)) if m.group("i") is not None else 0
                found.append([m.group("n").strip()[:80], kind, no, indent])
                break
    total = len(lines)
    out = []
    for i, (name, kind, start, indent) in enumerate(found):
        end = total
        for nxt in found[i + 1:]:
            if nxt[3] <= indent:
                end = nxt[2] - 1
                break
        while end > start and (not lines[end - 1].strip() or re.match(r"\s*(#|//|/\*|\*)", lines[end - 1])):
            end -= 1
        out.append([name, kind, start, end])
    return out


def index_file(root, rel):
    path = os.path.join(root, rel)
    try:
        if os.path.commonpath([os.path.realpath(root), os.path.realpath(path)]) != os.path.realpath(root):
            return None
        st = os.stat(path)
        if st.st_size > MAX_BYTES or not os.path.isfile(path):
            return None
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError:
        return None
    return parse_source(rel, st, data)


def parse_source(rel, st, data):
    if b"\0" in data[:8192]:
        return None
    text = data.decode("utf-8", "replace")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    lang = LANG.get(os.path.splitext(rel)[1].lower(), "")
    return {
        "hash": file_hash(data), "mtime_ns": st.st_mtime_ns, "size": st.st_size,
        "lines": len(lines), "lang": lang, "summary": summarize(text, lang), "symbols": symbols_of(lines, lang),
    }


# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------


class Memory:
    def __init__(self, cwd=None, root=None):
        self.root = os.path.abspath(root) if root else project_root(cwd)
        self.dir = memory_dir(self.root)
        self.path = os.path.join(self.dir, "index.json")
        self.data = None

    # -- persistence --------------------------------------------------------
    def exists(self):
        return os.path.exists(self.path)

    def load(self):
        if self.data is None:
            try:
                with open(self.path, encoding="utf-8") as fh:
                    self.data = json.load(fh)
                if self.data.get("version") != VERSION:
                    raise ValueError("old version")
                if self.data.get("parser") != PARSER:
                    self.data["files"], self.data["parser"] = {}, PARSER
            except Exception:
                self.data = {
                    "version": VERSION, "root": self.root, "name": os.path.basename(self.root),
                    "created": now(), "updated": None, "parser": PARSER, "files": {}, "notes": {}, "truncated": False,
                }
        return self.data

    def save(self):
        os.makedirs(self.dir, exist_ok=True)
        tmp = self.path + ".tmp%d" % os.getpid()
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh, separators=(",", ":"))
        os.replace(tmp, self.path)

    # -- indexing -----------------------------------------------------------
    def refresh(self, budget_s=None):
        d = self.load()
        started = time.time()
        files = d["files"]
        listed = list_files(self.root)
        d["truncated"] = len(listed) > MAX_FILES
        listed = listed[:MAX_FILES]
        seen, added, changed = set(listed), 0, 0
        for rel in listed:
            if budget_s and time.time() - started > budget_s:
                d["truncated"] = True
                break
            old = files.get(rel)
            try:
                st = os.stat(os.path.join(self.root, rel))
            except OSError:
                continue
            if old and old.get("mtime_ns") == st.st_mtime_ns and old["size"] == st.st_size:
                continue
            entry = index_file(self.root, rel)
            if entry is None:
                files.pop(rel, None)
                continue
            if old is None:
                added += 1
            elif old["hash"] != entry["hash"]:
                changed += 1
            files[rel] = entry
        removed = [r for r in files if r not in seen]
        for r in removed:
            del files[r]
        d["updated"] = now()
        self.save()
        self.write_map()
        return {"files": len(files), "added": added, "changed": changed, "removed": len(removed)}

    def update_file(self, abs_or_rel):
        rel = self.rel(abs_or_rel)
        if rel is None or SKIP_FILES.search(rel):
            return None
        d = self.load()
        entry = index_file(self.root, rel)
        if entry is None:
            d["files"].pop(rel, None)
        else:
            d["files"][rel] = entry
        self.save()
        return entry

    def rel(self, path):
        if not path:
            return None
        p = os.path.abspath(os.path.join(self.root, path)) if not os.path.isabs(path) else os.path.abspath(path)
        if not (p == self.root or p.startswith(self.root.rstrip(os.sep) + os.sep)):
            return None
        return os.path.relpath(p, self.root).replace(os.sep, "/")

    def fresh(self, rel):
        """The entry for rel if the file on disk still matches it."""
        e = self.load()["files"].get(rel)
        if not e:
            return None
        try:
            path = os.path.join(self.root, rel)
            if os.path.commonpath([os.path.realpath(self.root), os.path.realpath(path)]) != os.path.realpath(self.root):
                return None
            st = os.stat(path)
        except OSError:
            return None
        return e if (e.get("mtime_ns") == st.st_mtime_ns and e["size"] == st.st_size) else None

    def slice_symbol(self, path, symbol):
        rel = self.rel(path)
        if not rel or SKIP_FILES.search(rel):
            raise SystemExit("choose a text file inside this project")
        target = os.path.realpath(os.path.join(self.root, rel))
        if os.path.commonpath([os.path.realpath(self.root), target]) != os.path.realpath(self.root):
            raise SystemExit("file resolves outside this project")
        with open(target, "rb") as source:
            st = os.fstat(source.fileno())
            data = source.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise SystemExit("file exceeds the index size limit")
        entry = self.load()["files"].get(rel)
        if not entry or entry["hash"] != file_hash(data):
            entry = parse_source(rel, st, data)
        matches = [item for item in (entry or {}).get("symbols", []) if item[0] == symbol]
        if len(matches) != 1:
            raise SystemExit("expected one definition of %s in %s, found %d" % (symbol, rel, len(matches)))
        _, _, start, end = matches[0]
        lines = data.decode("utf-8", "replace").split("\n")
        return "%s:%d-%d\n%s" % (rel, start, end, "\n".join(lines[start - 1:end]))

    def fresh_enough(self, max_age_s=120):
        """Cheap staleness check for `find`: True if the map was refreshed in
        the last max_age_s seconds, so files edited outside the agent get
        picked up without re-walking the tree on every query."""
        updated = self.load().get("updated")
        if not updated:
            return False
        try:
            t = datetime.datetime.fromisoformat(updated)
            return (datetime.datetime.now(datetime.timezone.utc) - t).total_seconds() < max_age_s
        except ValueError:
            return False

    # -- notes --------------------------------------------------------------
    def add_note(self, target, text):
        d = self.load()
        rel = "*" if target in ("*", ".", "project") else self.rel(target)
        if rel is None:
            raise SystemExit("not inside this project: %s" % target)
        h = None
        if rel != "*":
            e = d["files"].get(rel) or self.update_file(rel)
            if e is None:
                raise SystemExit("no such indexed file: %s" % target)
            h = e["hash"]
        notes = d["notes"].setdefault(rel, [])
        text = " ".join(text.split())[:400]
        notes[:] = [n for n in notes if n["text"] != text]
        notes.append({"text": text, "hash": h, "at": now()})
        del notes[:-12]
        self.save()
        return rel

    def notes_for(self, rel):
        d = self.load()
        e = d["files"].get(rel)
        out = []
        for n in d["notes"].get(rel, []):
            stale = rel != "*" and (e is None or n.get("hash") != e["hash"])
            out.append((n["text"], stale))
        return out

    # -- queries ------------------------------------------------------------
    def find(self, query, limit=8):
        d = self.load()
        terms = [t.lower() for t in re.findall(r"[\w$.-]+", query) if len(t) > 1]
        if not terms:
            return []
        scored = []
        for rel, e in d["files"].items():
            low_path = rel.lower()
            base = os.path.splitext(os.path.basename(low_path))[0]
            notes = " ".join(n["text"] for n in d["notes"].get(rel, [])).lower()
            score, hits = 0.0, []
            for t in terms:
                if t == base:
                    score += 6
                elif t in low_path:
                    score += 3
                for s in e["symbols"]:
                    n = s[0].lower()
                    if n == t:
                        score += 6
                        hits.append(s)
                    elif t in n:
                        score += 2
                        hits.append(s)
                if t in (e.get("summary") or "").lower():
                    score += 2
                if t in notes:
                    score += 3
            if score:
                if e["lang"] == "md":
                    score *= 0.5
                scored.append((score, rel, hits))
        scored.sort(key=lambda x: (-x[0], x[1]))
        return [(rel, hits) for _, rel, hits in scored[:limit]]

    def render_entry(self, rel, hits=(), max_symbols=14):
        e = self.load()["files"].get(rel)
        if e is None:
            return "%s  (not indexed)" % rel
        head = "%s  %dL%s" % (rel, e["lines"], ("  — " + e["summary"]) if e.get("summary") else "")
        syms, seen = [], set()
        ordered = [s for s in e["symbols"] if s[1] != "const"] + [s for s in e["symbols"] if s[1] == "const"]
        for s in list(hits) + ordered:
            key = (s[0], s[2])
            if key in seen:
                continue
            seen.add(key)
            syms.append("%s %s L%d-%d" % (s[0], s[1], s[2], s[3]))
        lines = [head]
        if syms:
            more = len(syms) - max_symbols
            lines.append("  " + " · ".join(syms[:max_symbols]) + ("  (+%d more: mem show)" % more if more > 0 else ""))
        for text, stale in self.notes_for(rel):
            lines.append("  note%s: %s" % (" (stale: file changed since)" if stale else "", text))
        return "\n".join(lines)

    def summary(self, max_chars=1800):
        d = self.load()
        files = d["files"]
        code = sum(1 for e in files.values() if e["lang"] and e["lang"] != "md")
        lines = sum(e["lines"] for e in files.values())
        n_notes = sum(len(v) for v in d["notes"].values())
        tops = {}
        for rel in files:
            top = rel.split("/")[0] if "/" in rel else "."
            tops[top] = tops.get(top, 0) + 1
        layout = ", ".join("%s/ (%d)" % (k, v) if k != "." else "root (%d)" % v
                           for k, v in sorted(tops.items(), key=lambda kv: -kv[1])[:12])
        out = [
            "Project memory: %s — %d files mapped (%d code, %s lines), %d notes%s." % (
                d["name"], len(files), code, "{:,}".format(lines), n_notes, ", map truncated" if d.get("truncated") else ""),
            "Layout: " + layout,
        ]
        for text, _ in self.notes_for("*"):
            out.append("Project note: " + text)
        return "\n".join(out)[:max_chars]

    def write_map(self):
        d = self.load()
        groups = {}
        for rel in sorted(d["files"]):
            groups.setdefault(os.path.dirname(rel) or ".", []).append(rel)
        out = ["# Codelander memory: %s" % d["name"], "", "Root: `%s`  " % self.root,
               "Updated: %s · %d files" % (d.get("updated"), len(d["files"])), ""]
        proj = self.notes_for("*")
        if proj:
            out += ["## Project notes", ""] + ["- " + t for t, _ in proj] + [""]
        for g in sorted(groups):
            out += ["## %s" % g, ""]
            for rel in groups[g]:
                out.append(self.render_entry(rel, max_symbols=30))
            out.append("")
        os.makedirs(self.dir, exist_ok=True)
        with open(os.path.join(self.dir, "MAP.md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(out))


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main(argv=None):
    ap = argparse.ArgumentParser(prog="mem", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", help="project root (default: git root of the current directory)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("find")
    f.add_argument("terms", nargs="+")
    f.add_argument("--limit", type=int, default=8)
    s = sub.add_parser("show")
    s.add_argument("path")
    section = sub.add_parser("slice")
    section.add_argument("path")
    section.add_argument("symbol")
    n = sub.add_parser("note")
    n.add_argument("path")
    n.add_argument("text", nargs="+")
    sub.add_parser("refresh")
    sub.add_parser("status")
    sub.add_parser("where")
    sub.add_parser("map")
    fg = sub.add_parser("forget")
    fg.add_argument("--yes", action="store_true")
    a = ap.parse_args(argv)

    mem = Memory(root=a.root)
    if too_broad(mem.root) and a.cmd not in ("where",):
        print("codelander memory: %s is too broad to index (home or filesystem root). cd into a project." % mem.root)
        return 1
    if a.cmd == "where":
        print(mem.dir)
        return 0
    if a.cmd == "forget":
        if not a.yes:
            print("this deletes %s; re-run with --yes" % mem.dir)
            return 1
        import shutil

        shutil.rmtree(mem.dir, ignore_errors=True)
        print("forgot " + mem.root)
        return 0
    if a.cmd == "slice":
        print(mem.slice_symbol(a.path, a.symbol))
        return 0
    if not mem.exists() or a.cmd == "refresh":
        r = mem.refresh()
        if a.cmd == "refresh":
            print("indexed %(files)d files (+%(added)d new, %(changed)d changed, -%(removed)d removed)" % r)
            return 0
    if a.cmd == "find":
        if not mem.fresh_enough():
            mem.refresh()
        hits = mem.find(" ".join(a.terms), a.limit)
        if not hits:
            print("no match in memory for: %s (try other words, or rg)" % " ".join(a.terms))
            return 0
        print("\n".join(mem.render_entry(rel, h) for rel, h in hits))
    elif a.cmd == "show":
        rel = mem.rel(a.path)
        if rel and not mem.fresh(rel):
            mem.update_file(rel)
        print(mem.render_entry(rel or a.path, max_symbols=200))
    elif a.cmd == "note":
        rel = mem.add_note(a.path, " ".join(a.text))
        print("noted " + rel)
    elif a.cmd == "status":
        print(mem.summary())
        print("Memory folder: " + mem.dir)
    elif a.cmd == "map":
        mem.write_map()
        print(os.path.join(mem.dir, "MAP.md"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
