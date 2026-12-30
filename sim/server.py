#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""PocketCraft simulator: the phone on a web page, and the AI's interface beside it. Python 3.10+, nothing to install.

    python3 sim/server.py            prints the page's address and the key of a first AI, named "assistant"

It listens on this computer only. POST /ai takes an AI's request; the rest belongs to the owner's page.
"""
import argparse
import json
import pathlib
import secrets
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from device import CONFIRMABLE, Device, Refused  # noqa: E402

PAGE = (pathlib.Path(__file__).parent / "phone.html").read_text(encoding="utf-8")
OWNER = {"unpair", "decide", "revoke", "answer", "alarm", "dial", "hang_up", "alarm_clock", "online", "home",
         "clear_dose", "world", "confirm_use", "set_confirm"}


def make_server(device, port, owner_key):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        timeout = 60

        def log_message(self, *_):
            pass

        def send(self, code, body, kind="application/json"):
            data = body.encode() if isinstance(body, str) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; "
                             "script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(data)

        def local(self):
            """Refuse other names for this computer (DNS rebinding)."""
            port = self.server.server_address[1]
            if self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}"):
                return True
            self.close_connection = True
            self.send(403, {"error": "wrong host"})
            return False

        def key(self):
            kind, _, key = (self.headers.get("Authorization") or "").partition(" ")
            return key if kind == "Bearer" else ""

        def is_owner(self):
            return secrets.compare_digest(self.key().encode(), owner_key.encode())

        def do_GET(self):
            if not self.local():
                return
            if self.path == "/":
                self.send(200, PAGE, "text/html")
            elif self.path == "/state" and self.is_owner():
                self.send(200, device.state())
            else:
                self.send(404, {"error": "not found"})

        def do_POST(self):
            if not self.local():
                return
            try:
                length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                length = -1
            if not 0 <= length <= 16384:
                self.close_connection = True
                return self.send(413, {"error": "at most 16 kB, with Content-Length"})
            try:
                body = json.loads(self.rfile.read(length))
            except (ValueError, RecursionError):
                return self.send(400, {"error": "not JSON"})
            if self.path == "/ai":
                return self.send(200, device.handle(self.key(), body))
            if self.path != "/owner" or not self.is_owner():
                return self.send(404, {"error": "not found"})
            try:
                if not isinstance(body, dict):
                    raise TypeError
                action = body.pop("action", None)
                if action == "pair":
                    return self.send(200, {"key": device.pair(body.get("name", ""))})
                if action not in OWNER:
                    raise TypeError
                device.owner(action, **body)
                return self.send(200, device.state())
            except Refused as e:
                return self.send(400, {"error": str(e)})
            except TypeError:
                return self.send(400, {"error": "unknown action or arguments"})

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    return server


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8470)
    ap.add_argument("--confirm", nargs="*", choices=CONFIRMABLE, default=[], metavar="RIGHT",
                    help="ask the person before every use of these rights: calls, messages (default: none, for development)")
    args = ap.parse_args()
    device, owner_key = Device(confirm=args.confirm), secrets.token_urlsafe(24)
    server = make_server(device, args.port, owner_key)
    base = f"http://127.0.0.1:{server.server_address[1]}"
    print(f"The phone:   {base}/#{owner_key}\nThe AI:      POST {base}/ai\nIts key:     {device.pair('assistant')}\n"
          "Keep the phone's address to yourself: it is the owner's key. Ctrl-C stops.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
