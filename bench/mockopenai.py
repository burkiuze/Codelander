#!/usr/bin/env python3
"""Scripted stand-in for an OpenAI-compatible Chat Completions API.

The OpenCode counterpart of mockapi.py: point an OpenAI-compatible provider
at it, and the main agent's Nth request gets step N of a fixed script while
every request body is recorded. Steps use the same shape as mockapi.py:

    {"tool": "bash", "input": {...}, "say": "..."}
    {"calls": [{"tool": "read", "input": {...}}, ...]}
    {"text": "final report"}

A step may also say {"when": "gate"}: it is only played when the latest user
message is a Codelander proof-gate nudge (used to test auto-continue).
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def is_main(body):
    return bool(body.get("tools"))


def step_index(body):
    return sum(1 for m in body.get("messages", []) if m.get("role") == "assistant")


def chunk(model, delta, finish=None, cid="chatcmpl-mock"):
    return {"id": cid, "object": "chat.completion.chunk", "created": 0, "model": model,
            "choices": [{"index": 0, "delta": delta, "finish_reason": finish}]}


def calls_of(step):
    return step.get("calls") or ([{"tool": step["tool"], "input": step["input"]}] if "tool" in step else [])


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self._json({"object": "list", "data": [{"id": "flash", "object": "model"}]})

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        try:
            body = json.loads(raw or b"{}")
        except ValueError:
            body = {}
        srv = self.server
        main = is_main(body)
        idx = step_index(body) if main else -1
        with srv.lock:
            srv.count += 1
            cid = "chatcmpl-mock-%06d" % srv.count
            srv.log.write(json.dumps({"path": self.path, "main": main, "step": idx, "bytes": len(raw),
                                      "body": body}) + "\n")
            srv.log.flush()
        if main:
            step = srv.script[idx] if idx < len(srv.script) else {"text": "DONE: script exhausted"}
        else:
            step = {"text": "Codelander task"}
        model = body.get("model", "flash")
        calls = calls_of(step)
        if not body.get("stream"):
            msg = {"role": "assistant", "content": step.get("say") or step.get("text") or ""}
            if calls:
                msg["tool_calls"] = [{"id": "call_%d_%d" % (idx, j), "type": "function",
                                      "function": {"name": c["tool"], "arguments": json.dumps(c["input"])}}
                                     for j, c in enumerate(calls)]
            self._json({"id": cid, "object": "chat.completion", "created": 0, "model": model,
                        "choices": [{"index": 0, "message": msg, "finish_reason": "tool_calls" if calls else "stop"}],
                        "usage": {"prompt_tokens": len(raw) // 4, "completion_tokens": 10, "total_tokens": len(raw) // 4 + 10}})
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()

        def send(obj):
            self.wfile.write(("data: %s\n\n" % json.dumps(obj)).encode())

        send(chunk(model, {"role": "assistant", "content": ""}, cid=cid))
        text = step.get("say") or ("" if calls else step.get("text", ""))
        if text:
            send(chunk(model, {"content": text}, cid=cid))
        for j, c in enumerate(calls):
            send(chunk(model, {"tool_calls": [{"index": j, "id": "call_%d_%d" % (idx, j), "type": "function",
                                               "function": {"name": c["tool"], "arguments": json.dumps(c["input"])}}]},
                       cid=cid))
        send(chunk(model, {}, "tool_calls" if calls else "stop", cid=cid))
        usage = {"id": cid, "object": "chat.completion.chunk", "created": 0, "model": model, "choices": [],
                 "usage": {"prompt_tokens": len(raw) // 4, "completion_tokens": 10, "total_tokens": len(raw) // 4 + 10}}
        send(usage)
        self.wfile.write(b"data: [DONE]\n\n")

    def _json(self, obj):
        data = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def serve(script, log_path, port=0):
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    srv.script, srv.lock, srv.count = script, threading.Lock(), 0
    srv.log = open(log_path, "a", encoding="utf-8")
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv
