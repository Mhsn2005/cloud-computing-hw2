import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import perf_counter

from app import queue


def serve(host: str, port: int, data_dir: str, backend=queue) -> None:
    path = Path(data_dir) / "queue.txt"
    path.parent.mkdir(parents=True, exist_ok=True)

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, message, content_type="text/plain; charset=utf-8"):
            if hasattr(backend, "observe"):
                backend.observe(self.command, self.path, status, self.started)
            body = message.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            self.started = perf_counter()
            if self.path == "/metrics" and hasattr(backend, "metrics"):
                self.reply(200, backend.metrics(), "text/plain; version=0.0.4")
            elif self.path == "/health":
                self.reply(200, "ok")
            else:
                self.reply(404, "not found")

        def do_POST(self):
            self.started = perf_counter()
            if self.path == "/join":
                try:
                    size = int(self.headers.get("Content-Length", "0"))
                    if not 0 < size <= 8192:
                        raise ValueError("invalid length")
                    data = json.loads(self.rfile.read(size))
                    result = backend.join(path, data["name"])
                except (KeyError, TypeError, ValueError):
                    self.reply(400, "invalid name")
                    return
                except ConnectionError:
                    self.reply(503, "database unavailable")
                    return
                self.reply(200, str(result))
            elif self.path == "/next":
                try:
                    result = backend.take(path)
                except LookupError:
                    self.reply(404, "empty")
                    return
                except ConnectionError:
                    self.reply(503, "database unavailable")
                    return
                self.reply(200, result)
            else:
                self.reply(404, "not found")

    class Server(ThreadingHTTPServer):
        request_queue_size = 256

    with Server((host, port), Handler) as server:
        server.serve_forever()


def main():
    serve("0.0.0.0", int(os.getenv("PORT", "8000")), os.getenv("DATA_DIR", "/data"))


if __name__ == "__main__":
    main()
