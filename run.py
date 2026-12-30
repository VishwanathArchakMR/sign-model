"""Run the conversation workspace on this computer."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import re
from threading import Lock
from urllib.parse import urlsplit
import webbrowser

from conversation import ROOT, Session
from frames import count_frames, WIDTH, HEIGHT, MAX_FRAMES

ASSETS = {"/capture.js": ("capture.js", "text/javascript"),
          "/": ("index.html", "text/html"), "/app.css": ("app.css", "text/css"),
          "/app.js": ("app.js", "text/javascript")}


class Handler(BaseHTTPRequestHandler):
    timeout = 20

    def log_message(self, *_):
        pass  # No captions, video names or request paths in access logs.

    def send(self, code, payload, mime="application/json", content_range=None):
        if not isinstance(payload, bytes):
            payload = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy", "default-src 'self'; media-src 'self' blob:; "
                         "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        if mime == "video/mp4":
            self.send_header("Accept-Ranges", "bytes")
        if content_range:
            self.send_header("Content-Range", content_range)
        self.end_headers()
        self.wfile.write(payload)

    def local(self):
        return self.headers.get("Host") == self.server.address

    def video(self, data):
        header = self.headers.get("Range")
        if not header:
            return self.send(200, data, "video/mp4")
        span = re.fullmatch(r"bytes=(\d{1,10})-(\d{0,10})", header)
        n = len(data)
        start = int(span[1]) if span else n
        end = min(n-1, int(span[2])) if span and span[2] else n-1
        if start > end:
            return self.send(416, b"", "video/mp4", f"bytes */{n}")
        self.send(206, data[start:end+1], "video/mp4", f"bytes {start}-{end}/{n}")

    def do_GET(self):
        if not self.local():
            return self.send(403, {})
        path = urlsplit(self.path).path
        session = self.server.session
        if path in ASSETS:
            file, mime = ASSETS[path]
            return self.send(200, (ROOT / "ui" / file).read_bytes(), mime+"; charset=utf-8")
        if path == "/config":
            return self.send(200, dict(session.describe(), width=WIDTH, height=HEIGHT, limit=MAX_FRAMES))
        match = re.fullmatch(r"/(video|sample)/(\d+)", path)
        if not match or match[2] not in session.samples:
            return self.send(404, {})
        try:
            if match[1] == "video":
                return self.video(session.video(match[2]))
            with self.server.lock:
                result = session.sample(match[2])
            self.send(200, result)
        except (OSError, RuntimeError, ValueError, KeyError):
            self.send(422, {"error": "Check the clip and landmark files in your checkout."})

    def do_POST(self):
        if not self.local() or self.headers.get("Origin") != "http://" + self.server.address:
            return self.send(403, {})
        if self.path != "/recognize" or self.server.session.engine is None:
            return self.send(404, {})
        if self.headers.get("Content-Type") != "application/octet-stream" or "Transfer-Encoding" in self.headers:
            return self.send(415, {})
        try:
            size = int(self.headers.get("Content-Length", ""))
            count_frames(size)
        except ValueError:
            return self.send(413, {"error": "Record a single short phrase."})
        if not self.server.lock.acquire(blocking=False):
            return self.send(409, {"error": "Another turn is processing. Try again shortly."})
        try:
            payload = self.rfile.read(size)
            if len(payload) != size:
                return self.send(400, {})
            result = self.server.session.recognize(payload)
        except (ImportError, OSError, RuntimeError, ValueError):
            return self.send(422, {"error": "Check the MediaPipe installation and heavy pose asset, then retry."})
        finally:
            self.server.lock.release()
        self.send(200, result)


def serve(session, port=0):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.address = f"127.0.0.1:{server.server_port}"
    server.session = session
    server.lock = Lock()
    return server


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", action="store_true", help="Load CPU weights for new turns")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--no-browser", action="store_true")
    options = parser.parse_args()
    try:
        session = Session(options.model)
    except ImportError as exc:
        parser.error(f"{exc}. Install the recognition dependencies or omit --model.")
    with serve(session, options.port) as server:
        url = "http://" + server.address + "/"
        print(url, flush=True)
        if not options.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
