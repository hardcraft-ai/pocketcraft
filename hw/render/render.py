#!/usr/bin/env python3
"""The pictures of the boards, the loose stack and the sketch of the device.

  THREE=path/to/node_modules/three BOARDS=folder/with/pocketcraft-main/... python3 render.py [boards] [stack] [device] [backs] [open]

Exports each board with kicad-cli, lays them out in scene.html with the case of ../case/parts, and has a headless Chrome draw it.
Needs KiCad 10, three.js (npm) and chrome-headless-shell (CHROME). Writes out/*.png. Everything stays on this machine.
"""
import http.server
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
THREE = Path(os.environ["THREE"]).expanduser()
BOARDS = Path(os.environ["BOARDS"]).expanduser()
KICAD = os.environ.get("KICAD_CLI", "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
CHROME = os.path.expanduser(os.environ.get("CHROME", "chrome-headless-shell"))
NAMES = ("main", "modem", "radio", "theme", "thermal", "body", "ports")
OUT, GLB = HERE / "out", HERE / "out" / "glb"
GLB.mkdir(parents=True, exist_ok=True)
what = sys.argv[1:] or ["boards", "stack", "device", "backs", "open"]


def export(name):
    board, to = BOARDS / f"pocketcraft-{name}" / f"pocketcraft-{name}.kicad_pcb", GLB / f"{name}.glb"
    if not to.exists() or to.stat().st_mtime < board.stat().st_mtime:
        subprocess.run([KICAD, "pcb", "export", "glb", "-f", "--user-origin", "0x0mm", "--subst-models", "--include-tracks",
                        "--include-pads", "--include-soldermask", "--include-silkscreen", "-o", to, board],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not to.exists():
            raise SystemExit(f"no 3D export of {board}")


class Files(http.server.BaseHTTPRequestHandler):
    roots = {"three": THREE, "glb": GLB, "parts": HERE.parent / "case" / "parts"}
    kinds = {".html": "text/html", ".js": "text/javascript", ".glb": "model/gltf-binary"}

    def log_message(self, *a):
        pass

    def do_GET(self):
        path = self.path.split("?")[0].lstrip("/")
        top, _, rest = path.partition("/")
        file = self.roots[top] / rest if top in self.roots else HERE / "scene.html"
        if not file.is_file():
            return self.send_error(404)
        self.send_response(200)
        self.send_header("content-type", self.kinds.get(file.suffix, "application/octet-stream"))
        self.end_headers()
        self.wfile.write(file.read_bytes())

    def do_POST(self):
        data, name = self.rfile.read(int(self.headers["content-length"])), os.path.basename(self.path)
        self.send_response(200)
        self.end_headers()
        if name == "done":
            threading.Thread(target=self.server.shutdown).start()
        elif name == "log":
            print(data.decode()[:500], flush=True)
        else:
            (OUT / name).write_bytes(data)
            print(name, len(data), flush=True)


for w in what:
    (OUT / f"{w}.png").unlink(missing_ok=True)       # an old picture must not pass for a new one
with ThreadPoolExecutor(3) as pool:
    list(pool.map(export, NAMES))


def draw(name):
    """One picture, in a browser of its own: all of them in one ran out of room on the graphics side and the last was not drawn."""
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Files)
    chrome = subprocess.Popen([CHROME, "--headless", "--use-angle=metal", "--remote-debugging-port=0",
                               f"http://127.0.0.1:{server.server_port}/scene.html?v={name}"], stderr=subprocess.DEVNULL)
    late = threading.Timer(90, server.shutdown)
    late.start()
    try:
        server.serve_forever()
    finally:
        late.cancel()
        chrome.terminate()
        try:
            chrome.wait(5)
        except subprocess.TimeoutExpired:
            chrome.kill()


with ThreadPoolExecutor(2) as pool:
    list(pool.map(draw, what))
missing = [w for w in what if not (OUT / f"{w}.png").exists()]
if missing:
    raise SystemExit(f"not drawn: {missing}")
