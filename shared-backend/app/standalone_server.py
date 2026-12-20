"""Zero-dependency HTTP runner for shared-backend (uses identical core_router + SQLite).

Automatically used if uvicorn/fastapi are not yet installed, or during lightweight CI tests.
For full interactive Swagger UI (/docs), install requirements.txt and run:
    uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
"""

import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

os.environ.setdefault("APP_MODE", "local")
os.environ.setdefault("DEMO_MODE", "true")

from app.config import load_settings
from app.core_router import dispatch_request
from app.database import get_repository


class SharedBackendHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        print(f"[SHARED-API] {self.address_string()} - {format % args}")

    def _dispatch(self, method: str) -> None:
        parsed = urlparse(self.path)
        query_params = {k: v[0] for k, v in parse_qs(parsed.query).items()}
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw_body = self.rfile.read(length).decode("utf-8") if length > 0 else ""
        event = {
            "rawPath": parsed.path,
            "httpMethod": method,
            "headers": {k: v for k, v in self.headers.items()},
            "queryStringParameters": query_params,
            "body": raw_body,
            "requestContext": {"http": {"method": method, "path": parsed.path}},
        }
        resp = dispatch_request(event)
        self.send_response(int(resp.get("statusCode", 200)))
        for k, v in (resp.get("headers") or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if resp.get("body"):
            self.wfile.write(resp["body"].encode("utf-8"))

    def do_OPTIONS(self): self._dispatch("OPTIONS")
    def do_GET(self): self._dispatch("GET")
    def do_POST(self): self._dispatch("POST")
    def do_PUT(self): self._dispatch("PUT")
    def do_PATCH(self): self._dispatch("PATCH")
    def do_DELETE(self): self._dispatch("DELETE")


def create_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    get_repository(load_settings())
    return ThreadingHTTPServer((host, port), SharedBackendHandler)


if __name__ == "__main__":
    host = os.getenv("LOCAL_HOST", "127.0.0.1")
    port = int(os.getenv("LOCAL_PORT", "8000"))
    srv = create_server(host, port)
    print(f"[LOCAL DEMO MODE] Golden Hour 2.0 Shared Backend listening on http://{host}:{port}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        srv.server_close()
