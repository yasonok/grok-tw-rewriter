"""A small local web page for the rewriter.

One input box, one output area. The page is served from 127.0.0.1 only.
"""
from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import rewriter

HOST = "127.0.0.1"
DEFAULT_PORT = 8080

PAGE = """<!doctype html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<title>grok-tw-rewriter</title>
<style>
 body { font-family: system-ui, sans-serif; margin: 0; padding: 24px;
        background: #f6f7f9; color: #1c1f24; }
 h1 { font-size: 20px; margin: 0 0 16px; }
 .row { display: flex; gap: 16px; flex-wrap: wrap; }
 textarea, pre { width: 100%; min-height: 260px; box-sizing: border-box;
        padding: 12px; font-size: 15px; line-height: 1.7; border-radius: 8px;
        border: 1px solid #d5d9e0; background: #fff; }
 pre { white-space: pre-wrap; }
 .bar { margin: 12px 0; display: flex; gap: 12px; align-items: center; }
 button { padding: 8px 18px; font-size: 15px; border-radius: 8px;
        border: 0; background: #2f6feb; color: #fff; cursor: pointer; }
 label { font-size: 14px; color: #4a5058; }
 .note { font-size: 13px; color: #6b7280; margin-top: 8px; }
</style>
</head>
<body>
<h1>grok-tw-rewriter</h1>
<div class="bar">
  <button id="run">改寫</button>
  <label><input type="checkbox" id="offline"> 只跑離線規則</label>
</div>
<div class="row">
  <textarea id="input" placeholder="貼上要改寫的中文"></textarea>
  <pre id="output"></pre>
</div>
<p class="note" id="note"></p>
<script>
async function run() {
  const body = {
    text: document.getElementById('input').value,
    offline: document.getElementById('offline').checked
  };
  const response = await fetch('/rewrite', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(body)
  });
  const data = await response.json();
  document.getElementById('output').textContent = data.text || data.error || '';
  document.getElementById('note').textContent =
    (data.mode || '') + ' ' + (data.notes || []).join(' / ');
}
document.getElementById('run').addEventListener('click', run);
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    server_version = "grok-tw-rewriter"

    def log_message(self, fmt, *args):
        return

    def _send(self, body: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.rstrip("/") in ("", "/index.html"):
            self._send(PAGE.encode("utf-8"), "text/html; charset=utf-8")
            return
        self._send(b'{"error":"unknown endpoint"}',
                   "application/json; charset=utf-8", status=404)

    def do_POST(self):
        if self.path.rstrip("/") != "/rewrite":
            self._send(b'{"error":"unknown endpoint"}',
                       "application/json; charset=utf-8", status=404)
            return
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode("utf-8") if length else "{}"
        try:
            payload = json.loads(raw)
        except ValueError:
            payload = None
        if not isinstance(payload, dict):
            self._send(b'{"error":"body must be a JSON object"}',
                       "application/json; charset=utf-8", status=400)
            return
        text = str(payload.get("text") or "")
        offline = bool(payload.get("offline"))
        result = rewriter.rewrite(text, use_api=False if offline else None)
        body = json.dumps(result, ensure_ascii=False).encode("utf-8")
        self._send(body, "application/json; charset=utf-8")


def create_server(host: str = HOST, port: int = DEFAULT_PORT
                  ) -> ThreadingHTTPServer:
    """Create the web server. Only 127.0.0.1 is allowed."""
    if host != HOST:
        raise ValueError("this page only binds to %s" % HOST)
    return ThreadingHTTPServer((host, int(port)), Handler)


def main() -> None:
    parser = argparse.ArgumentParser(description="grok-tw-rewriter web page")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--host", default=HOST)
    args = parser.parse_args()
    server = create_server(args.host, args.port)
    print("grok-tw-rewriter on http://%s:%d" % (args.host, args.port))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
