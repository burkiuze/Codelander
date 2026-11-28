import { test } from "node:test"
import assert from "node:assert/strict"
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { RULES, VERIFY_RE, clean, compact, kind, needsNudge, nudgeText, reduce, syntaxCheck } from "../../adapters/opencode/lib.js"
import { Codelander } from "../../adapters/opencode/codelander.js"

test("kind matches the Claude Code hook", () => {
  for (const c of ["npm install", "pytest -q", "make build && make test", "pytest | tail -40", "FOO=1 npm run lint"]) assert.equal(kind(c), "log", c)
  for (const c of ["rg -n foo", "git log --oneline", "find . -name '*.py'", "cat a | grep x"]) assert.equal(kind(c), "listing", c)
  for (const c of ["cat big.py", "sed -n 1,400p a.py", "git diff", "git show HEAD"]) assert.equal(kind(c), "verbatim", c)
})

test("reduce keeps errors with context and the tail", () => {
  const lines = clean(Array.from({ length: 500 }, (_, i) => (i === 200 ? "AssertionError: 1 != 2" : `line ${i}`)).join("\n") + "\nFAILED (failures=1)")
  const out = reduce(lines, 40, 15)
  assert.ok(out.length <= 45)
  assert.ok(out.includes("AssertionError: 1 != 2"))
  assert.equal(out[out.length - 1], "FAILED (failures=1)")
})

test("compact saves the full output and never touches verbatim reads", () => {
  const dir = mkdtempSync(join(tmpdir(), "cl-"))
  const text = Array.from({ length: 900 }, (_, i) => `compiling module_${i} ... ok`).join("\n") + "\nsrc/a.ts:3:1: error TS2322\nBuild failed"
  const out = compact(text, "npm run build", 4000, dir)
  assert.ok(out.length < text.length * 0.2)
  assert.match(out, /error TS2322/)
  const path = out.match(/Full output: (\S+)/)[1]
  assert.equal(readFileSync(path, "utf8"), text)
  assert.equal(compact(text, "cat build.log", 4000, dir), null)
  assert.equal(compact("short", "npm test", 4000, dir), null)
})

test("verification commands", () => {
  for (const c of ["pytest -q", "python3 -m unittest discover -s tests", "npm test", "go test ./...", "cargo test", "tsc --noEmit"]) assert.ok(VERIFY_RE.test(c), c)
  for (const c of ["ls", "cat a.py", "echo test", "git status"]) assert.ok(!VERIFY_RE.test(c), c)
})

test("syntax check finds a broken Python and JSON file", () => {
  const dir = mkdtempSync(join(tmpdir(), "cl-"))
  writeFileSync(join(dir, "a.py"), "def f(:\n  pass\n")
  writeFileSync(join(dir, "b.py"), "def f():\n  pass\n")
  writeFileSync(join(dir, "c.json"), "{bad")
  assert.match(String(syntaxCheck(join(dir, "a.py"))), /SyntaxError|invalid syntax/)
  assert.equal(syntaxCheck(join(dir, "b.py")), null)
  assert.ok(syntaxCheck(join(dir, "c.json")))
})

test("gate logic", () => {
  assert.equal(needsNudge({ lastEdit: 0 }), false)
  assert.equal(needsNudge({ lastEdit: 3, lastPass: 0 }), true)
  assert.equal(needsNudge({ lastEdit: 3, lastPass: 5 }), false)
  assert.equal(needsNudge({ lastEdit: 6, lastPass: 5 }), true)
  assert.match(nudgeText({ lastEdit: 2, lastCheck: { seq: 3, exit: 1, command: "pytest" } }), /failed \(pytest exited 1\)/)
})

async function session(options) {
  delete globalThis.__codelanderOpenCode
  const prompts = []
  const client = { session: { promptAsync: async (x) => prompts.push(x) } }
  const hooks = await Codelander({ client, directory: mkdtempSync(join(tmpdir(), "cl-")) }, options)
  return { hooks, prompts }
}

test("plugin: rules once, task denied, user task rule wins", async () => {
  const { hooks } = await session()
  const sys = { system: ["base"] }
  await hooks["experimental.chat.system.transform"]({}, sys)
  await hooks["experimental.chat.system.transform"]({}, sys)
  assert.equal(sys.system.filter((s) => s === RULES).length, 1)
  const cfg = {}
  await hooks.config(cfg)
  assert.equal(cfg.permission.task, "deny")
  const mine = { permission: { task: "allow" } }
  await hooks.config(mine)
  assert.equal(mine.permission.task, "allow")
})

test("plugin: read cache skips one identical re-read of an unchanged file", async () => {
  const { hooks } = await session()
  const dir = mkdtempSync(join(tmpdir(), "cl-"))
  const file = join(dir, "x.py")
  writeFileSync(file, "x = 1\n")
  const call = { tool: "read", sessionID: "s", callID: "1" }
  await hooks["tool.execute.before"](call, { args: { filePath: file } })
  await hooks["tool.execute.after"]({ ...call, args: { filePath: file } }, { output: "x = 1", metadata: {} })
  await assert.rejects(hooks["tool.execute.before"](call, { args: { filePath: file } }), /read cache/)
  await hooks["tool.execute.before"](call, { args: { filePath: file } })
  writeFileSync(file, "x = 2\n")
  await hooks["tool.execute.after"]({ ...call, args: { filePath: file } }, { output: "x = 2", metadata: {} })
})

test("plugin: failing output compacted, edits gated, passing check clears the gate", async () => {
  const { hooks, prompts } = await session()
  const dir = mkdtempSync(join(tmpdir(), "cl-"))
  const file = join(dir, "y.py")
  writeFileSync(file, "def f(:\n")
  const edit = { output: "ok", metadata: {} }
  await hooks["tool.execute.after"]({ tool: "write", sessionID: "s", callID: "1", args: { filePath: file } }, edit)
  assert.match(edit.output, /syntax error in y.py/)
  const noisy = { output: Array.from({ length: 800 }, (_, i) => `line ${i}`).join("\n") + "\nFAILED (failures=2)", metadata: { exit: 1 } }
  await hooks["tool.execute.after"]({ tool: "bash", sessionID: "s", callID: "2", args: { command: "pytest -q" } }, noisy)
  assert.match(noisy.output, /^exit=1\n\[codelander\]/)
  assert.match(noisy.output, /FAILED \(failures=2\)/)
  await hooks.event({ event: { type: "session.idle", properties: { sessionID: "s" } } })
  assert.equal(prompts.length, 1)
  assert.match(prompts[0].body.parts[0].text, /proof gate: the last check after your edits failed/)
  await hooks["tool.execute.after"]({ tool: "bash", sessionID: "s", callID: "3", args: { command: "pytest -q" } }, { output: "1 passed", metadata: { exit: 0 } })
  await hooks.event({ event: { type: "session.idle", properties: { sessionID: "s" } } })
  assert.equal(prompts.length, 1)
})

test("plugin: nudges are capped", async () => {
  const { hooks, prompts } = await session({ maxNudges: 2 })
  await hooks["tool.execute.after"]({ tool: "edit", sessionID: "s", callID: "1", args: { filePath: "/nonexistent/z.txt" } }, { output: "", metadata: {} })
  for (let i = 0; i < 5; i++) { globalThis.__codelanderOpenCode.idle.clear(); await hooks.event({ event: { type: "session.idle", properties: { sessionID: "s" } } }) }
  assert.equal(prompts.length, 2)
})

test("plugin: two copies in one process act once per call and once per idle", async () => {
  const { hooks: a, prompts } = await session()
  const b = await Codelander({ client: { session: { promptAsync: async (x) => prompts.push(x) } }, directory: tmpdir() }, {})
  const out = { output: Array.from({ length: 800 }, (_, i) => `line ${i}`).join("\n"), metadata: { exit: 1 } }
  const call = { tool: "bash", sessionID: "d", callID: "9", args: { command: "pytest" } }
  await a["tool.execute.after"]({ tool: "edit", sessionID: "d", callID: "8", args: { filePath: "/nope/q.txt" } }, { output: "", metadata: {} })
  await a["tool.execute.after"](call, out)
  await b["tool.execute.after"](call, out)
  assert.equal(out.output.match(/\[codelander\]/g).length, 1)
  await a.event({ event: { type: "session.idle", properties: { sessionID: "d" } } })
  await b.event({ event: { type: "session.idle", properties: { sessionID: "d" } } })
  assert.equal(prompts.length, 1)
})
