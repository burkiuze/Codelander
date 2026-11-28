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

import { basename, isAbsolute, join, resolve } from "node:path"
import { tmpdir } from "node:os"
import { mkdirSync, writeFileSync } from "node:fs"
import { RULES, VERIFY_RE, compact, digest, needsNudge, nudgeText, syntaxCheck } from "./lib.js"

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

