"""Exercise a second workbench on a free test port with the prepared QNX guest."""
import argparse
import json
from pathlib import Path
import socket
import subprocess
import time
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def run(port):
    url = f"http://127.0.0.1:{port}"
    launcher = [str(ROOT / "regain.cmd"), "--port", str(port)]
    with socket.socket() as check:
        check.bind(("127.0.0.1", port))

    def api(path, value=None):
        headers = {"Origin": url, "Content-Type": "application/json"}
        data = None if value is None else json.dumps(value).encode()
        with urlopen(Request(url + path, data=data, headers=headers), timeout=5) as response:
            return json.load(response)

    def wait(path, predicate, seconds):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            try:
                item = api(path)
                if predicate(item):
                    return item
            except OSError:
                pass
            time.sleep(.3)
        raise RuntimeError("No expected state before timeout at " + path)

    def stop(process):
        command = subprocess.run([*launcher, "--stop"], capture_output=True, text=True, timeout=50)
        if command.returncode or process.wait(timeout=15) != 0:
            raise RuntimeError("Clean shutdown failed: " + command.stdout + command.stderr)
        return command.stdout.strip()

    observations = []
    for iteration in (1, 2):
        # This test owns the server on the checked free test port.
        process = subprocess.Popen([*launcher, "--no-browser"], cwd=ROOT, stdout=subprocess.DEVNULL)
        try:
            health = wait("/api/health", lambda h: h.get("online"), 65)
            row = {"launch": iteration, "guest": health["os"] + " " + health["version"], "digest": health["digest"]}
            duplicate = subprocess.run([*launcher, "--no-browser"], capture_output=True, text=True, timeout=15)
            if duplicate.returncode or "already running" not in duplicate.stdout:
                raise RuntimeError("A duplicate launch did not reuse the workbench")
            row["duplicate_exit"] = duplicate.returncode
            if iteration == 1:
                api("/api/start", {"arm":"C", "profile":"restricted", "offset":0})
                active = wait("/api/live", lambda s: s["status"] == "running" and s["steps"] >= 4, 55)
                row.update(running_session=active["id"], observed_steps_before_shutdown=active["steps"])
            else:
                fresh = api("/api/live")
                if fresh["status"] != "idle" or fresh["samples"] or fresh["steps"]:
                    raise RuntimeError("Restart did not produce an idle operator session")
                row["restarted_state"] = fresh["status"]
            row["shutdown"] = stop(process)
            row["server_exit"] = process.returncode
            observations.append(row)
        finally:
            if process.poll() is None:
                stop(process)
    return observations


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    print(json.dumps(run(args.port), indent=2))
