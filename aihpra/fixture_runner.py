"""Fixed loopback lab. Run in the network-none lab service; accepts no target input."""

from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from threading import Thread
from .collect import Capture
from .assess import assess
from .assurance import snapshot, compare


def run():
    class Handler(BaseHTTPRequestHandler):
        stage = "before"

        def do_GET(self):
            if self.path != "/account":
                self.send_error(404)
                return
            self.send_response(404 if self.stage == "lost" else 200)
            self.send_header("Content-Type", "text/html")
            if self.stage == "after":
                self.send_header("Content-Security-Policy", "default-src 'self'")
            self.end_headers()
            self.wfile.write(b"<title>Assurance fixture</title>")

        def log_message(self, *args):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        captures = {}
        try:
            for stage in ("before", "after", "lost"):
                Handler.stage = stage
                conn = HTTPConnection("127.0.0.1", server.server_port, timeout=2)
                try:
                    conn.request("GET", "/account")
                    r = conn.getresponse()
                    cap = Capture(
                        "http://loopback.fixture",
                        r.status,
                        r.getheaders(),
                        r.read(4096).decode(),
                        True,
                        0,
                        "http://loopback.fixture/account",
                    )
                    captures[stage] = snapshot(assess(cap, "isolated-fixture"))
                finally:
                    conn.close()
        finally:
            server.shutdown()
            thread.join(2)
    return {
        stage: compare(captures["before"], captures[stage])
        for stage in ("after", "lost")
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
