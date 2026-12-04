"""Serve the operator workbench on IPv4 loopback using only the Python standard library."""
import argparse
import csv
import io
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
from urllib.parse import parse_qs, urlsplit
from urllib.request import Request, urlopen
import webbrowser
import zipfile

from studio import guest

ASSETS = Path(__file__).with_name("static")
EVIDENCE = guest.ROOT / "evidence/g3/20261129-native"
DOWNLOADS = {p: EVIDENCE / p for p in (
    "matched/manifest.json", "matched/results.json", "matched/audit.json", "matched/physics.csv.gz",
    "matched/requests.jsonl.gz", "matched/states.jsonl.gz", "paced/summary.json")}
MIME = {"index.html": "text/html; charset=utf-8", "app.js": "text/javascript; charset=utf-8",
        "style.css": "text/css; charset=utf-8", "lab.css": "text/css; charset=utf-8",
        "lab.js": "text/javascript; charset=utf-8", "vendor/three.module.js": "text/javascript; charset=utf-8",
        "vendor/three-LICENSE.txt": "text/plain; charset=utf-8"}


def encode(value):
    return json.dumps(value, allow_nan=False, separators=(",", ":")).encode()


class Workbench(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, port):
        super().__init__(("127.0.0.1", port), Handler)
        from studio.two_live import WorkbenchRuns
        self.live = WorkbenchRuns()
        self.url = f"http://127.0.0.1:{self.server_port}"
        self.health = {"online": False, "checking": True, "detail": "Checking the local QNX target."}
        self.health_lock = threading.Lock()
        self.login_lock = threading.Lock()
        self.login_process = None
        self.checked_at = 0.0
        self.check_target()

    def check_target(self):
        if not self.health_lock.acquire(blocking=False):
            return
        def check():
            try:
                result = subprocess.run(guest.wsl("check"), timeout=30, capture_output=True, text=True)
                if result.returncode:
                    raise ValueError("Open guest sign-in and check that the local VM is running.")
                info = json.loads(result.stdout)
                self.health = {**info, "checking": False, "detail": "Guest OS and controller digest verified."}
            except (OSError, ValueError, subprocess.TimeoutExpired):
                self.health = {"online": False, "checking": False,
                               "detail": "Guest unavailable. Check the VM, then open guest sign-in."}
            finally:
                self.checked_at = time.monotonic()
                self.health_lock.release()
        threading.Thread(target=check, name="qnx-health", daemon=True).start()

    def login(self):
        with self.login_lock:
            if self.login_process is None or self.login_process.poll() is not None:
                self.login_process = subprocess.Popen(guest.wsl("login"), creationflags=subprocess.CREATE_NEW_CONSOLE)
                proc = self.login_process
                def refresh():
                    proc.wait()
                    self.check_target()
                threading.Thread(target=refresh, daemon=True).start()


def bundle(data):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("run.json", encode(data))
        snap = data.get("run", data)
        samples = snap.get("samples", [])
        if samples:
            table = io.StringIO(newline="")
            keys = [k for k, v in samples[0].items() if not isinstance(v, (dict, list))]
            writer = csv.DictWriter(table, fieldnames=keys, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(samples)
            archive.writestr("telemetry.csv", table.getvalue())
    return out.getvalue()


class Handler(BaseHTTPRequestHandler):
    server_version = "ReGainStudio/1"

    def log_message(self, fmt, *args):
        if getattr(self, "path", "").startswith(("/api/live", "/api/health")):
            return
        super().log_message(fmt, *args)

    def send_data(self, data, kind, status=200, filename=None, *, policy=None):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", policy or "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def reply(self, value, status=200):
        self.send_data(encode(value), "application/json", status)

    def local(self):
        return self.headers.get("Host") == self.server.url.removeprefix("http://")

    def do_GET(self):
        if not self.local():
            return self.reply({"error": "Use the workbench loopback address."}, 403)
        url = urlsplit(self.path)
        path = url.path
        query = parse_qs(url.query)
        try:
            if path == "/replay":
                # The self-contained page pins its inline JS and CSS by digest in a CSP meta tag.
                page = guest.ROOT / "site/index.html"
                return self.send_data(page.read_bytes(), MIME["index.html"], policy="frame-ancestors 'none'; object-src 'none'")
            if path == "/" or path[1:] in MIME:
                name = path[1:] or "index.html"
                return self.send_data((ASSETS / name).read_bytes(), MIME[name])
            if path == "/api/health":
                if time.monotonic() - self.server.checked_at > 60:
                    self.server.check_target()
                return self.reply({"app": "regain-studio-g4", **self.server.health})
            if path == "/api/live":
                result = self.server.live.snapshot()
                after = int(query.get("after", ["0"])[0])
                if after and query.get("id") == [result["id"]]:
                    result = {**result, "samples": [s for s in result["samples"] if s["seq"] > after]}
                return self.reply(result)
            if path == "/api/preview":
                offset = float(query.get("offset", ["0"])[0])
                if query.get("roles") == ["two-prosthesis"]:
                    from studio.two_live import preview
                    return self.reply(preview(query.get("direction", ["right-to-left"])[0], offset))
                from studio.scene_pose import one_limb_preview
                return self.reply(one_limb_preview(offset))
            if path in ("/api/comparison", "/export/comparison.json"):
                from studio.comparison import comparison
                data = encode(comparison(query.get("profile", ["restricted"])[0],
                                         float(query.get("offset", ["0"])[0]),
                                         int(query.get("repeat", ["0"])[0])))
                return self.send_data(data, "application/json", filename="regain-g3-selection.json"
                                      if path.startswith("/export") else None)
            if path == "/export/live.zip":
                data = self.server.live.export()
                if not self.server.live.snapshot()["id"]:
                    return self.reply({"error": "Start a run to export its evidence."}, 409)
                return self.send_data(bundle(data), "application/zip", filename="regain-live-evidence.zip")
            if path.startswith("/evidence/") and path[10:] in DOWNLOADS:
                file = DOWNLOADS[path[10:]]
                return self.send_data(file.read_bytes(), "application/octet-stream", filename=file.name)
            return self.reply({"error": "Unknown workbench resource."}, 404)
        except (KeyError, ValueError, TypeError) as error:
            return self.reply({"error": str(error)}, 400)
        except (RuntimeError, OSError) as error:
            return self.reply({"error": str(error)}, 409)

    def do_POST(self):
        if not self.local() or self.headers.get("Origin") != self.server.url:
            return self.reply({"error": "Use the local workbench to operate a run."}, 403)
        try:
            size = int(self.headers.get("Content-Length", "-1"))
            if not 0 <= size <= 1024 or self.headers.get_content_type() != "application/json":
                return self.reply({"error": "Expected a bounded JSON request."}, 400)
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError("Expected an object.")
            path = self.path
            if path == "/api/shutdown" and not data:
                self.server.live.stop()
                self.reply({"stopping": True})
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return
            if path == "/api/start":
                return self.reply(self.server.live.start(data))
            actions = {"/api/stop": self.server.live.stop, "/api/fault": self.server.live.fault,
                       "/api/stop-policy": lambda: self.server.live.fault("policy"),
                       "/api/stop-left": lambda: self.server.live.fault("left"),
                       "/api/stop-right": lambda: self.server.live.fault("right"),
                       "/api/reset": self.server.live.reset, "/api/check": self.server.check_target,
                       "/api/login": self.server.login}
            if path in actions and not data:
                return self.reply(actions[path]() or {})
            return self.reply({"error": "Unknown workbench action."}, 404)
        except (ValueError, TypeError) as error:
            return self.reply({"error": str(error)}, 400)
        except (RuntimeError, OSError) as error:
            return self.reply({"error": str(error)}, 409)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--stop", action="store_true", help="Cleanly stop the local workbench on this port.")
    args = ap.parse_args()
    if not 1024 <= args.port <= 65535:
        ap.error("Choose a port from 1024 to 65535.")
    url = f"http://127.0.0.1:{args.port}"
    if args.stop:
        try:
            with urlopen(url + "/api/health", timeout=3) as response:
                if json.loads(response.read(1024)).get("app") != "regain-studio-g4":
                    raise ValueError("This port belongs to another application.")
            req = Request(url + "/api/shutdown", data=b"{}", headers={"Origin": url, "Content-Type": "application/json"})
            with urlopen(req, timeout=5) as response:
                if not json.loads(response.read(1024)).get("stopping"):
                    raise ValueError("Workbench did not acknowledge shutdown.")
        except (OSError, ValueError) as error:
            print(f"Could not stop the workbench at {url}. {error}", file=sys.stderr)
            return 1
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            with socket.socket() as probe:
                probe.settimeout(0.4)
                if probe.connect_ex(("127.0.0.1", args.port)) != 0:
                    break
            time.sleep(0.2)
        else:
            print("Shutdown accepted, but the server port is still in use.", file=sys.stderr)
            return 1
        print("Workbench stopped.")
        return 0
    try:
        server = Workbench(args.port)
    except OSError as error:
        try:
            with urlopen(url + "/api/health", timeout=2) as response:
                existing = json.loads(response.read(1024)).get("app") == "regain-studio-g4"
        except (OSError, ValueError):
            existing = False
        if not existing:
            print(f"Cannot launch at {url}. {error}", file=sys.stderr)
            return 1
        print("ReGain is already running at " + url, flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        return 0
    except ImportError as error:
        print(f"ReGain project prerequisite unavailable ({error}). See README.md.", file=sys.stderr)
        return 2
    print(f"ReGain Research Studio  |  SIMULATION ONLY\n{url}\nCtrl+C ends this workbench and stops the active native run.", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.live.close()
        server.server_close()
    print("ReGain workbench stopped.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
