"""A made-up model server for the tests: it speaks the chat form of OpenAI's API, as llama.cpp, Strata
and vLLM do, with streaming, tools, thinking and pictures. No model is behind it. What it "decides"
comes from a list of steps, one for each reply, so that a test knows what has to happen.

    python3 model_server.py --port 8099 [--host 0.0.0.0]

A test sends the steps, POST /test/steps: a list of {"say": text} or {"tool": name, "input": {...}},
each with an optional "think". After the last one it pauses. GET /test/log tells every real request
and its answer. POST /test/away {"seconds": n} makes it answer nothing for that long, as a model
server that was switched off. Standard library only."""

import argparse
import json
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from socketserver import TCPServer

MODEL = "made-up-model"
PIECE = 24
RENAMED = {"search": "archive_search", "read": "archive_read", "notes_add": "memory_append",
           "notes_replace": "memory_replace", "read_page": "web_fetch", "desktop": "computer"}


def text_of(message: dict) -> str:
    content = message.get("content")
    if isinstance(content, str):
        return content
    return "\n".join(part.get("text", "") for part in content or [] if isinstance(part, dict))


def has_picture(message: dict) -> bool:
    content = message.get("content")
    return isinstance(content, list) and any(part.get("type") == "image_url" for part in content)


def count(body: dict) -> int:
    return max(1, len(json.dumps(body.get("messages", []))) // 4 + len(json.dumps(body.get("tools", []))) // 4)


class Mind:
    def __init__(self):
        self.steps, self.log, self.at, self.away, self.lock = [], [], 0, 0.0, threading.Lock()

    def note(self, body: dict, answer: dict) -> None:
        if body:
            last = text_of(body["messages"][-1])[-4000:] if body.get("messages") else ""
            row = {"at": time.time(), "step": self.at, "tools": [t["function"]["name"] for t in body.get("tools", [])],
                   "model": body.get("model"), "tokens": count(body), "last": last, "picture": any(map(has_picture, body.get("messages", [])[-2:])),
                   "answer": answer}  # fmt: skip
            with self.lock:
                self.log.append(row)

    def answer(self, body: dict) -> dict:
        asked = text_of(body["messages"][-1])
        names = [tool["function"]["name"] for tool in body.get("tools", [])]
        if "connection_check" in names:
            return {"tool": "connection_check", "input": {"value": "ready"}, "check": True}
        if names == ["check"]:  # (the test of a cloud model, app/cloud_models.py)
            return {"tool": "check", "input": {"value": "red" if has_picture(body["messages"][-1]) else "ready"}, "check": True}
        if found := re.search(r"The secret word is (\S+)\. Remember", "\n".join(map(text_of, body["messages"]))):
            return {"say": found[1], "check": True}
        if "Which colour" in asked:
            return {"say": "Red." if has_picture(body["messages"][-1]) else "None.", "check": True}
        if "17 times 23" in asked:
            return {"think": "17 times 23 is 391.", "say": "391", "check": True}
        if "Count from 1" in asked:
            return {"say": "\n".join(map(str, range(1, 501))), "check": True}
        if asked in ("Say yes.",) or not names:
            return {"say": "Yes.", "check": True}
        with self.lock:
            step = self.steps[self.at] if self.at < len(self.steps) else None
            self.at += 1
        if step is None:
            step = {"tool": "pause", "input": {"minutes": 1}} if "pause" in names else {"say": "Resting."}
        if "tool" in step and step["tool"] not in names and RENAMED.get(step["tool"]) in names:
            step = {**step, "tool": RENAMED[step["tool"]]}
        return step


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_args) -> None:
        """Quiet."""

    def _json(self, value, status: int = 200) -> None:
        data = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _allowed(self) -> bool:
        key = self.server.key
        if key and self.headers.get("Authorization") != f"Bearer {key}":
            self._json({"error": {"message": "wrong key"}}, 401)
            return False
        return True

    def _gone(self) -> bool:
        """As a server that is not there: the connection is closed without a word."""
        if time.monotonic() < self.server.mind.away and not self.path.startswith("/test/"):
            self.close_connection = True
            self.connection.close()
            return True
        return False

    def do_GET(self) -> None:
        if self.path == "/test/log":
            return self._json(self.server.mind.log)
        if self._gone() or not self._allowed():
            return
        if self.path.rstrip("/") == "/v1/models":
            return self._json({"object": "list", "data": [
                {"id": name, "object": "model", "context_length": self.server.context} for name in self.server.models]})
        self._json({"error": {"message": "not here"}}, 404)

    def do_POST(self) -> None:
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        mind = self.server.mind
        if self.path == "/test/steps":
            with mind.lock:
                mind.steps, mind.at, mind.log = body, 0, []
            return self._json({"steps": len(body)})
        if self.path == "/test/away":
            mind.away = time.monotonic() + body["seconds"]
            return self._json({})
        if self._gone() or not self._allowed():
            return
        if self.path.rstrip("/") != "/v1/chat/completions":
            return self._json({"error": {"message": "not here"}}, 404)
        size = count(body)
        if size > self.server.context:
            return self._json({"error": {"message": "the request is longer than the context"}}, 400)
        step = self.server.mind.answer(body)
        if not step.get("check"):
            self.server.mind.note(body, step)
        time.sleep(step.get("wait", 0))
        pieces = [{"reasoning_content": step["think"][i:i + PIECE]} for i in range(0, len(step.get("think", "")), PIECE)]
        pieces += [{"content": step["say"][i:i + PIECE]} for i in range(0, len(step.get("say", "")), PIECE)]
        if "tool" in step:
            call = {"name": step["tool"], "arguments": json.dumps(step.get("input", {}))}
            pieces.append({"tool_calls": [{"index": 0, "id": f"call_{time.time_ns():x}", "type": "function", "function": call}]})
        reason = "tool_calls" if "tool" in step else "stop"
        written = sum(len(json.dumps(piece)) for piece in pieces) // 4 + 1
        usage = {"prompt_tokens": size, "completion_tokens": written, "total_tokens": size + written}
        whole = {"id": f"made-up-{time.time_ns():x}", "model": body.get("model", MODEL), "created": int(time.time())}
        if not body.get("stream"):
            message = {"role": "assistant", "content": step.get("say", "")}
            message |= {"tool_calls": pieces[-1]["tool_calls"]} if "tool" in step else {}
            choice = {"index": 0, "message": message, "finish_reason": reason}
            return self._json(whole | {"object": "chat.completion", "choices": [choice], "usage": usage})
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True

        def tell(choices, **more):
            chunk = whole | {"object": "chat.completion.chunk", "choices": choices} | more
            self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
            self.wfile.flush()

        try:
            for piece in pieces:
                tell([{"index": 0, "delta": piece, "finish_reason": None}])
                time.sleep(0.002)
            tell([{"index": 0, "delta": {}, "finish_reason": reason}])
            tell([], usage=usage)
            self.wfile.write(b"data: [DONE]\n\n")
        except OSError:
            pass


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def server_bind(self) -> None:
        """Without asking for this computer's name, as HTTPServer does: on a Mac that can take many seconds."""
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def serve(port: int, host: str = "127.0.0.1", context: int = 65536, key: str = "", models=(MODEL,)) -> ThreadingHTTPServer:
    server = Server((host, port), Handler)
    server.mind, server.context, server.key, server.models = Mind(), context, key, models
    return server


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8099)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--context", type=int, default=65536)
    parser.add_argument("--key", default="")
    given = parser.parse_args()
    serve(given.port, given.host, given.context, given.key).serve_forever()
