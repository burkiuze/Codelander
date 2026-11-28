// Generated from adapters/opencode/{codelander,lib}.js by scripts/build_adapters.py. Do not edit.
// Codelander for OpenCode: make a fast or free model (GLM-5.3 Flash and friends)
// work like a careful senior, without extra model calls unless a check is missing.
//
//   * rules:   a short process (contract checklist, reproduce, fix, verify, report)
//              added to the system prompt; small models lose on process, not on wits
//   * compact: long or failing bash output shrinks to errors + summary; full log saved
//   * cache:   re-reading an unchanged file range already in context is skipped once
//   * syntax:  after every edit, a free local syntax check (Python, JSON, JS) reports
//              errors at once instead of three turns later
//   * gate:    if the session ends with edits after the last passing check, the agent
//              is sent back (at most maxNudges times) to run the check and fix
//   * lean:    the subagent tool is off by default (it multiplies requests on rate
//              limited free tiers)
//
// Install: add to opencode.json   "plugin": ["file:///ABS/PATH/codelander.js"]
// or with options:                "plugin": [["file:///ABS/PATH/codelander.js", {"maxNudges": 2}]]
// Options: maxNudges (3), compactBytes (4000), rules (true), readCache (true),
//          syntaxCheck (true), gate (true), disableTask (true). Env CODELANDER=off disables all.

import { execFileSync } from "node:child_process"
import { createHash } from "node:crypto"
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { basename, extname, isAbsolute, join, resolve } from "node:path"


const RULES = `Codelander: you are a fast model; quality comes from process. Follow it on every coding task.
1. Understand: locate the code (grep, glob), then read the target definitions, their docstrings or README contract, and the tests. Before editing, write a short CHECKLIST of every promise the contract makes: inputs and types, edge cases (empty, None, zero, negative, boundaries, ties, duplicates), errors raised and their types, ordering, rounding, time zones, units.
2. Reproduce: when a test exists, run it before editing.
3. Fix: the smallest complete change that satisfies every checklist item. Never edit, skip or weaken tests to make them pass. Keep public names and signatures.
4. Verify: after your last edit, run the relevant tests. If anything fails, read the failure, fix, re-run. For checklist items no test covers, run a one-line ad-hoc check (for example python3 -c "...") and look at the actual output.
5. Report, short: DONE, CHANGED (files), VERIFIED (command and actual outcome), CHECKLIST (each item and how it was checked), RISK. Write NOT VERIFIED if you could not run a check.
Keep context clean: read each file range once (it stays in context); long command output arrives compacted with the path of the full log, read ranges of it when a detail is missing.`

const SIGNAL_RE = /(error|fail|failed|failure|exception|traceback|panic|fatal|assert|expected|received|cannot|can't|unable|undefined|not found|no such|denied|segmentation|warning:|^E\s|^FAIL|^ERROR|✕|✖|✗|×|not ok\b|^\s*at .+:\d+|File ".+", line \d+|:\d+:\d+: )/i
const CRITICAL_RE = /(error|fail|failed|failure|exception|traceback|panic|fatal|assert|segmentation|^E\s|^FAIL|^ERROR|✕|✖|✗|×|not ok\b|^\s*at .+:\d+|File ".+", line \d+)/i
const SUMMARY_RE = /(\b\d+ (passed|failed|errors?|skipped|tests?|examples?|failures?)\b|^Ran \d+ tests?|^(OK|FAILED)\b|Tests?:\s|Test Suites?:|test result:|^ok\s|^FAIL\s|^PASS\s|Summary|exit code)/i
const ANSI_RE = /\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07/g
const VERIFY_RE = new RegExp([
  String.raw`\b(pytest|py\.test|nose2|tox|nox|jest|vitest|mocha|ava|karma|rspec|phpunit|ctest|bats)\b`,
  String.raw`\bunittest\b`, String.raw`\bplaywright\s+test\b`, String.raw`\bcypress\s+run\b`,
  String.raw`\bgo\s+(test|vet|build)\b`, String.raw`\bcargo\s+(test|check|build|clippy|nextest)\b`,
  String.raw`\bmvn\w*\s+([\w:-]+\s+)*(test|verify|package|compile)\b`, String.raw`\bgradlew?\s+([\w:-]+\s+)*(test|check|build)\b`,
  String.raw`\bdotnet\s+(test|build)\b`, String.raw`\b(rake|mix|swift|deno|zig)\s+(test|build|check)\b`,
  String.raw`\bmake(\s+-\S+)*(\s+(test|tests|check|build|all|lint|ci))?\s*($|[;&|])`,
  String.raw`\b(npm|pnpm|yarn|bun)\s+(run\s+)?(test|tests|build|lint|typecheck|type-check|check|tsc|ci|verify)\b`,
  String.raw`\bnpx\s+(tsc|jest|vitest|eslint|mocha|playwright)\b`,
  String.raw`\b(tsc|mypy|pyright|ruff|flake8|pylint|eslint|biome|shellcheck|golangci-lint)\b`,
  String.raw`\bnode\s+--test\b`,
  String.raw`\bpython[0-9.]*\s+(-\w+\s+)*-m\s+(pytest|unittest|mypy|ruff|py_compile|compileall|doctest)\b`,
  String.raw`\bpython[0-9.]*\s+\S*test\S*\.py\b`,
].join("|"))
const VERBATIM = new Set(["cat", "sed", "head", "tail", "less", "more", "bat", "nl", "awk", "jq", "yq", "xxd", "od", "diff", "cut", "sort", "uniq", "wc", "column", "tr", "base64", "strings", "echo", "printf"])
const LISTING = new Set(["rg", "grep", "egrep", "fgrep", "ag", "ack", "find", "fd", "ls", "tree", "locate", "du"])

function clean(raw) {
  const lines = String(raw).replace(/\r\n/g, "\n").replace(ANSI_RE, "").split("\n").map((l) => (l.includes("\r") ? l.slice(l.lastIndexOf("\r") + 1) : l).trimEnd())
  while (lines.length && !lines[lines.length - 1]) lines.pop()
  const out = []
  let prev = null, reps = 0
  for (const line of lines) {
    if (line === prev) { reps++; continue }
    if (reps) out.push(`  … (previous line repeated ${reps} more times)`)
    out.push(line); prev = line; reps = 0
  }
  if (reps) out.push(`  … (previous line repeated ${reps} more times)`)
  return out
}

function reduce(lines, maxLines = 40, tail = 15) {
  // Same as q.py: critical lines first, then their context, then plain signals (warnings).
  if (lines.length <= maxLines) return lines
  tail = Math.min(tail, Math.floor(maxLines / 2))
  const bodyEnd = lines.length - tail
  const keep = new Set()
  for (let i = bodyEnd; i < lines.length; i++) keep.add(i)
  let budget = maxLines - tail
  const critical = [], signal = []
  for (let i = 0; i < bodyEnd; i++) {
    if (CRITICAL_RE.test(lines[i]) || SUMMARY_RE.test(lines[i])) critical.push(i)
    else if (SIGNAL_RE.test(lines[i])) signal.push(i)
  }
  const order = []
  const groups = [critical.map((i) => [i]), critical.map((i) => [i - 1, i + 1, i + 2]), signal.map((i) => [i - 1, i, i + 1, i + 2])]
  for (const picks of groups) for (const group of picks) for (const j of group) {
    if (budget > 0 && j >= 0 && j < bodyEnd && !keep.has(j)) { keep.add(j); order.push(j); budget-- }
  }
  let out = render(lines, keep)
  while (out.length > maxLines && order.length) { keep.delete(order.pop()); out = render(lines, keep) }
  return out
}

function render(lines, keep) {
  const out = []
  let last = -1
  for (const i of [...keep].sort((a, b) => a - b)) {
    if (i !== last + 1) out.push(`  … (${i - last - 1} lines omitted)`)
    out.push(lines[i]); last = i
  }
  return out
}

function kind(command) {
  const kinds = []
  for (const seg of String(command || "").split(/&&|\|\||;|\||\n/)) {
    let words = seg.trim().split(/\s+/).filter(Boolean)
    while (words.length && (/^(sudo|env|nice|time|timeout|command|nohup|stdbuf|xargs)$/.test(words[0]) || /^\w+=/.test(words[0]) || words[0].startsWith("-"))) words = words.slice(1)
    if (!words.length) continue
    const exe = basename(words[0]), sub = words[1] || ""
    if (VERBATIM.has(exe) || (exe === "git" && /^(diff|show|blame|cat-file)$/.test(sub))) kinds.push("verbatim")
    else if (LISTING.has(exe) || (exe === "git" && /^(log|grep|ls-files|status|reflog|branch|tag)$/.test(sub))) kinds.push("listing")
    else kinds.push("log")
  }
  for (const k of ["log", "listing", "verbatim"]) if (kinds.includes(k)) return k
  return "log"
}

function compact(output, command, limit = 4000, logDir = join(tmpdir(), "codelander-oc")) {
  const text = String(output ?? "")
  if (Buffer.byteLength(text) < limit) return null
  const how = kind(command)
  if (how === "verbatim") return null
  const lines = clean(text)
  let shown
  if (how === "listing") {
    if (lines.length <= 65) return null
    shown = [...lines.slice(0, 60), `  … (${lines.length - 60} more lines)`]
  } else shown = reduce(lines, 40, 15)
  const body = shown.join("\n")
  if (body.length + 200 > text.length * 0.65) return null
  mkdirSync(logDir, { recursive: true, mode: 0o700 })
  const path = join(logDir, `out-${Date.now()}-${Math.random().toString(36).slice(2, 8)}.log`)
  writeFileSync(path, text, { mode: 0o600 })
  return `[codelander] ${lines.length} lines compacted to ${shown.length}. Full output: ${path} (read a range if you need more)\n${body}`
}

function digest(path) {
  try { return createHash("sha1").update(readFileSync(path)).digest("hex") } catch { return null }
}

function syntaxCheck(path) {
  const ext = extname(path).toLowerCase()
  const run = (cmd, args) => {
    try { execFileSync(cmd, args, { stdio: "pipe", timeout: 10000 }); return null }
    catch (e) {
      if (e.code === "ENOENT") return null
      return String((e.stderr && e.stderr.toString()) || e.message).trim().split("\n").slice(-6).join("\n")
    }
  }
  if (ext === ".py") return run("python3", ["-c", "import ast,sys; ast.parse(open(sys.argv[1],encoding='utf-8').read(), sys.argv[1])", path])
  if (ext === ".json") { try { JSON.parse(readFileSync(path, "utf8")); return null } catch (e) { return String(e.message) } }
  if ([".js", ".mjs", ".cjs"].includes(ext)) return run("node", ["--check", path])
  return null
}

function nudgeText(state) {
  const failed = state.lastCheck && state.lastCheck.seq > state.lastEdit && state.lastCheck.exit !== 0
  const why = failed
    ? `the last check after your edits failed (${state.lastCheck.command} exited ${state.lastCheck.exit})`
    : "you edited files after the last passing check, so the change is unverified"
  return `Codelander proof gate: ${why}. Run the most relevant tests now (and an ad-hoc check for any checklist item they do not cover). If anything fails, fix it and re-run. Then give the short report: DONE, CHANGED, VERIFIED (command and actual outcome), CHECKLIST, RISK. Do not edit or weaken tests.`
}

function needsNudge(state) {
  if (!state || !state.lastEdit) return false
  const passed = state.lastPass && state.lastPass > state.lastEdit
  return !passed
}

export const Codelander = async ({ client, directory }, options = {}) => {
  if (String(process.env.CODELANDER || "").toLowerCase() === "off") return {}
  const opt = { maxNudges: 3, compactBytes: 4000, rules: true, readCache: true, syntaxCheck: true, gate: true, disableTask: true, ...options }
  const headless = process.env.CODELANDER_OC_HEADLESS === "1"
  const stateDir = process.env.CODELANDER_OC_STATE || join(tmpdir(), "codelander-oc")
  // OpenCode may create the plugin more than once per process (and it may be installed both
  // globally and in a config), so session state is shared and each tool call counts once.
  const shared = (globalThis.__codelanderOpenCode ||= { sessions: new Map(), calls: new Set(), idle: new Map() })
  const sessions = shared.sessions
  const S = (id) => {
    if (!sessions.has(id)) sessions.set(id, { seq: 0, lastEdit: 0, lastPass: 0, lastCheck: null, reads: new Map(), nudges: 0, edited: [] })
    return sessions.get(id)
  }
  const abs = (p) => (isAbsolute(p) ? p : resolve(directory || process.cwd(), p))
  const saveState = (id, st, pending) => {
    try {
      mkdirSync(stateDir, { recursive: true, mode: 0o700 })
      writeFileSync(join(stateDir, `${id}.json`), JSON.stringify({ sessionID: id, pending, nudges: st.nudges, edited: st.edited, lastCheck: st.lastCheck }))
    } catch {}
  }

  return {
    config: async (cfg) => {
      // Subagents multiply requests on rate-limited free tiers. A user's own task rule wins.
      if (!opt.disableTask) return
      const perm = cfg.permission
      if (typeof perm === "string") cfg.permission = { "*": perm, task: "deny" }
      else if (!perm || perm.task === undefined) cfg.permission = { ...(perm || {}), task: "deny" }
    },

    "experimental.chat.system.transform": async (_input, output) => {
      if (opt.rules && !output.system.some((s) => String(s).includes("Codelander: you are a fast model"))) output.system.push(RULES)
    },

    "tool.execute.before": async (input, output) => {
      if (!opt.readCache || input.tool !== "read" || !output.args || !output.args.filePath) return
      const st = S(input.sessionID)
      const full = abs(output.args.filePath)
      const key = `${full}|${output.args.offset ?? ""}|${output.args.limit ?? ""}`
      const seen = st.reads.get(key)
      if (seen && !seen.skipped && seen.hash && seen.hash === digest(full)) {
        seen.skipped = true
        throw new Error(`Codelander read cache: ${basename(full)} (same range) is unchanged since you read it earlier in this session; that content is already in your context above. If it is not, repeat this exact read and it will go through.`)
      }
    },

    "tool.execute.after": async (input, output) => {
      const callKey = `${input.sessionID}:${input.callID}:${input.tool}`
      if (shared.calls.has(callKey)) return
      shared.calls.add(callKey)
      const st = S(input.sessionID)
      const args = input.args || {}
      st.seq++
      if (input.tool === "read" && args.filePath) {
        const full = abs(args.filePath)
        st.reads.set(`${full}|${args.offset ?? ""}|${args.limit ?? ""}`, { hash: digest(full) })
      }
      if (["edit", "write", "patch", "apply_patch", "multiedit"].includes(input.tool)) {
        st.lastEdit = st.seq
        const file = args.filePath || args.path
        if (file) {
          const full = abs(file)
          if (!st.edited.includes(full)) st.edited.push(full)
          if (opt.syntaxCheck) {
            const err = syntaxCheck(full)
            if (err) output.output = `${output.output ?? ""}\n[codelander] syntax error in ${basename(full)} after this edit:\n${err}`
          }
        }
      }
      if (input.tool === "bash") {
        const command = String(args.command || "")
        const exit = output.metadata && typeof output.metadata.exit === "number" ? output.metadata.exit : null
        if (VERIFY_RE.test(command)) {
          st.lastCheck = { seq: st.seq, command, exit }
          if (exit === 0) st.lastPass = st.seq
        }
        const small = compact(output.output, command, opt.compactBytes)
        if (small) output.output = (exit !== null && exit !== 0 ? `exit=${exit}\n` : "") + small
      }
    },

    event: async ({ event }) => {
      if (!opt.gate || !event || event.type !== "session.idle") return
      const id = event.properties && event.properties.sessionID
      if (!id || !sessions.has(id)) return
      const now = Date.now()
      if (now - (shared.idle.get(id) || 0) < 1500) return
      shared.idle.set(id, now)
      const st = S(id)
      if (!needsNudge(st) || st.nudges >= opt.maxNudges) { saveState(id, st, null); return }
      st.nudges++
      const text = nudgeText(st)
      saveState(id, st, text)
      if (headless) return
      try { await client.session.promptAsync({ path: { id }, body: { parts: [{ type: "text", text }] } }) } catch {}
    },
  }
}

