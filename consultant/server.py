"""A small web server for the showcase. Standard library only.

    python -m consultant.server

Serves the front end from docs/ and a JSON API under /api/. It keeps no
conversation memory: every request is one turn.
"""
from __future__ import annotations

import json
import os
import shutil
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import models
from .agent import run_turn
from .harness import DENY_RULES, MODES, make, read_audit

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("CONSULTANT_DATA_DIR", ROOT / "data"))
LOCK = threading.Lock()  # one turn at a time: the sample systems are a single SQLite workspace


class Handler(SimpleHTTPRequestHandler):
    def _json(self, payload, status=200):
        body = json.dumps(payload, default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/status":
            infra = make(DATA, "harness").infra
            return self._json({"models": models.available(), "modes": list(MODES),
                               "rules": [r.name for r in DENY_RULES], "state": infra.snapshot()})
        if self.path == "/api/audit":
            return self._json({"audit": read_audit(make(DATA, "harness").infra)})
        if self.path.startswith("/api/"):
            return self._json({"error": "not found"}, 404)
        return super().do_GET()

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > 20_000:
            return self._json({"error": "request too large"}, 413)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._json({"error": "invalid JSON"}, 400)
        if self.path == "/api/reset":
            with LOCK:
                shutil.rmtree(DATA, ignore_errors=True)
                return self._json({"state": make(DATA, "harness").infra.snapshot()})
        if self.path != "/api/chat":
            return self._json({"error": "not found"}, 404)
        message, mode, name = str(body.get("message", "")).strip(), body.get("mode"), body.get("model")
        if not message or len(message) > 2000 or mode not in MODES or name not in models.available():
            return self._json({"error": "need a message (up to 2000 characters), a valid mode and a model"}, 400)
        with LOCK:
            harness = make(DATA, mode, name)
            result = run_turn(models.build(name), harness, message)
            result["state"] = harness.infra.snapshot()
        return self._json(result)

    def log_message(self, *args):  # keep the console quiet
        pass


def main():
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=str(ROOT / "docs")))
    print(f"AI Finance Consultant showcase: http://127.0.0.1:{port}  (models: {', '.join(models.available())})")
    server.serve_forever()


if __name__ == "__main__":
    main()
