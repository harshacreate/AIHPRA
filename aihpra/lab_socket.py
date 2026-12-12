"""Single fixed operation over a Unix socket to the network-none fixture."""

import json
import os
import socket
import socketserver
from pathlib import Path
from .config_trial import run_trial, preview

SOCKET = "/run/aihpra-lab/trial.sock"
LIMIT = 49152


def request_trial(digest):
    if digest != preview()["digest"]:
        raise ValueError("Review the current fixture correction first.")
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(8)
        sock.connect(SOCKET)
        sock.sendall(digest.encode("ascii") + b"\n")
        with sock.makefile("rb") as stream:
            data = stream.readline(LIMIT + 1)
        if len(data) > LIMIT or not data.endswith(b"\n"):
            raise OSError("Fixture reply incomplete.")
        result = json.loads(data)
        if "routes" not in result:
            raise OSError("Fixture could not complete.")
        return result


class TrialHandler(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(2)
        line = self.rfile.readline(66)
        if line != preview()["digest"].encode() + b"\n":
            self.wfile.write(b'{"error":"unknown operation"}\n')
            return
        try:
            payload = run_trial(line.strip().decode("ascii"))
        except Exception:
            payload = {"error": "fixture unavailable"}
        self.wfile.write(json.dumps(payload).encode() + b"\n")


def serve():
    Path(SOCKET).unlink(missing_ok=True)
    os.umask(0o077)
    with socketserver.UnixStreamServer(SOCKET, TrialHandler) as server:
        server.serve_forever()


if __name__ == "__main__":
    serve()
