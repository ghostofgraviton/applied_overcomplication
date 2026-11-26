"""Dorm Judge UI server. Serves index.html and forwards /api/* to your FastAPI app.
Your API.py is NOT modified. Usage:  python serve.py   (API on :8000, UI on :3000)
Optional: python serve.py 3000 http://127.0.0.1:8000"""
import sys, os, urllib.request, urllib.error
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
API = (sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:8000").rstrip("/")
HERE = os.path.dirname(os.path.abspath(__file__))

class H(BaseHTTPRequestHandler):
    def _proxy(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n else None
        req = urllib.request.Request(API + self.path[4:], data=body, method=self.command)
        if self.headers.get("Content-Type"):
            req.add_header("Content-Type", self.headers["Content-Type"])
        try:
            r = urllib.request.urlopen(req, timeout=15)
            code, data, ct = r.status, r.read(), r.headers.get("Content-Type", "application/json")
        except urllib.error.HTTPError as e:
            code, data, ct = e.code, e.read(), e.headers.get("Content-Type", "application/json")
        except Exception:
            code, data, ct = 502, b'{"detail":"Cannot reach the API. Is uvicorn running on port 8000?"}', "application/json"
        self.send_response(code)
        self.send_header("Content-Type", ct)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if code != 204:
            self.wfile.write(data)

    def _handle(self):
        if self.path.startswith("/api/"):
            return self._proxy()
        with open(os.path.join(HERE, "index.html"), "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = do_PATCH = do_DELETE = _handle
    def log_message(self, *a): pass

print(f"Dorm Judge UI  ->  http://127.0.0.1:{PORT}   (API: {API})")
ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
