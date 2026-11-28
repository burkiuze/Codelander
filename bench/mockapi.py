#!/usr/bin/env python3
"""Scripted stand-in for the Anthropic Messages API, for offline replays.

Claude Code is pointed at this server with ANTHROPIC_BASE_URL. The "model"
is a fixed script: the main agent's Nth request gets step N of the script
(a tool call or the final text). Every request body is recorded, so the real
harness, the real hooks and the real tool outputs decide how much context is
sent on every turn. Side requests (titles, summaries, token counts) get a
short text reply and are recorded separately.

    python3 bench/mockapi.py --script steps.json --log requests.jsonl --port 0

A script is a JSON list. Each step is one assistant turn, either
    {"tool": "Bash", "input": {"command": "..."}, "say": "optional text"}
    {"calls": [{"tool": "Read", "input": {...}}, ...], "say": "..."}   parallel calls
or  {"text": "final report"}
"""

import argparse
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def is_main(body):
    names = {t.get("name") for t in body.get("tools") or [] if isinstance(t, dict)}
    return "Bash" in names or "Read" in names


def step_index(body):
    return sum(1 for m in body.get("messages", []) if m.get("role") == "assistant")


def blocks_for(step, idx):
    out = []
    if step.get("say"):
        out.append({"type": "text", "text": step["say"]})
    calls = step.get("calls") or ([{"tool": step["tool"], "input": step["input"]}] if "tool" in step else [])
    for j, call in enumerate(calls):
        out.append({"type": "tool_use", "id": "toolu_%03d_%d" % (idx, j), "name": call["tool"], "input": call["input"]})
    if not calls and "text" in step:
        out.append({"type": "text", "text": step["text"]})
    return out


def sse(handler, blocks, stop, model, out_tokens, msg_id="msg_mock"):
    def ev(kind, data):
        handler.wfile.write(("event: %s\ndata: %s\n\n" % (kind, json.dumps(data))).encode())
    handler.send_response(200)
    handler.send_header("Content-Type", "text/event-stream")
    handler.send_header("Cache-Control", "no-cache")
    handler.end_headers()
    ev("message_start", {"type": "message_start", "message": {
        "id": msg_id, "type": "message", "role": "assistant", "model": model, "content": [],
        "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}})
    for i, b in enumerate(blocks):
        if b["type"] == "text":
            ev("content_block_start", {"type": "content_block_start", "index": i, "content_block": {"type": "text", "text": ""}})
            ev("content_block_delta", {"type": "content_block_delta", "index": i, "delta": {"type": "text_delta", "text": b["text"]}})
        else:
            ev("content_block_start", {"type": "content_block_start", "index": i, "content_block": {
                "type": "tool_use", "id": b["id"], "name": b["name"], "input": {}}})
            ev("content_block_delta", {"type": "content_block_delta", "index": i, "delta": {
                "type": "input_json_delta", "partial_json": json.dumps(b["input"])}})
        ev("content_block_stop", {"type": "content_block_stop", "index": i})
    ev("message_delta", {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None},
                         "usage": {"output_tokens": out_tokens}})
    ev("message_stop", {"type": "message_stop"})


class Handler(BaseHTTPRequestHandler):
    server_version = "mockapi"

    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b"{}")

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        try:
            body = json.loads(raw or b"{}")
        except ValueError:
            body = {}
        srv = self.server
        path = self.path.split("?")[0]
        if path.endswith("/count_tokens"):
            self._json({"input_tokens": max(1, len(raw) // 4)})
            return
        main = path.endswith("/messages") and is_main(body)
        idx = step_index(body) if main else -1
        with srv.lock:
            srv.count += 1
            msg_id = "msg_mock_%06d" % srv.count
            srv.log.write(json.dumps({"path": path, "main": main, "step": idx, "bytes": len(raw), "body": body}) + "\n")
            srv.log.flush()
        if main:
            step = srv.script[idx] if idx < len(srv.script) else {"text": "DONE: script exhausted"}
        else:
            step = {"text": "ok"}
        blocks = blocks_for(step, idx)
        stop = "tool_use" if any(b["type"] == "tool_use" for b in blocks) else "end_turn"
        out_tokens = max(1, len(json.dumps(blocks)) // 4)
        model = body.get("model", "mock")
        if body.get("stream"):
            sse(self, blocks, stop, model, out_tokens, msg_id)
        else:
            self._json({"id": msg_id, "type": "message", "role": "assistant", "model": model, "content": blocks,
                        "stop_reason": stop, "stop_sequence": None,
                        "usage": {"input_tokens": 1, "output_tokens": out_tokens}})

    def _json(self, obj):
        data = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def serve(script, log_path, port=0):
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    srv.script = script
    srv.lock = threading.Lock()
    srv.count = 0
    srv.log = open(log_path, "a", encoding="utf-8")
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    with open(a.script) as fh:
        srv = serve(json.load(fh), a.log, a.port)
    print("listening on %d" % srv.server_address[1], flush=True)
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        srv.shutdown()


if __name__ == "__main__":
    sys.exit(main())
