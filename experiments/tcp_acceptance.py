"""T23. Exercise the private P1 ingress and retain its terminal receipts."""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
from uuid import uuid4

from experiments.g3_transport import native_command
from protocol.native_loop import _read_body, _read_exact

ADDRESS = ("127.0.0.1", 45223)


@contextmanager
def launch():
    session = "t23-" + uuid4().hex
    cmd = native_command(session, "C", 100, 0.8, p1=True, transport="tcp")
    with tempfile.TemporaryFile() as log, subprocess.Popen(
            cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log, bufsize=0) as process:
        token = secrets.token_bytes(32)
        process.stdin.write(token)
        try:
            yield process, token, log, session
        finally:
            process.stdin.close()
            if process.poll() is None:
                try:
                    process.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    process.kill()


def authenticate(sock, token):
    sock.sendall(len(token).to_bytes(4, "big") + token)


def closed(sock):
    try:
        data = sock.recv(1)
    except (ConnectionResetError, ConnectionAbortedError):
        return
    if data:
        raise ValueError("unexpected reply from refused connection")


def run_case(case):
    with launch() as (process, token, log, session):
        if _read_exact(process.stdout, 7) != b"LISTEN\n":
            raise ValueError("missing listener announcement")
        conflict = {}
        if case == "port-in-use":
            with launch() as (other, _, other_log, _):
                rc = other.wait(timeout=8)
                other_log.seek(0)
                line = next((s for s in other_log.read().decode().splitlines() if s.startswith("TCP listen:")), "")
                if rc == 0 or not line or other.stdout.read():
                    raise ValueError("occupied listener was not refused")
                conflict = {"conflicting_exit": rc, "conflicting_diagnostic": line}
        with socket.create_connection(ADDRESS, timeout=4) as sock:
            if case == "missing-token":
                sock.shutdown(socket.SHUT_WR)
            else:
                authenticate(sock, bytes(b ^ 255 for b in token) if case == "wrong-token" else token)
            if case not in ("wrong-token", "missing-token"):
                with sock.makefile("rb", buffering=0) as stream:
                    ready = json.loads(_read_body(stream))
                if ready.get("type") != "READY" or ready.get("session_id") != session:
                    raise ValueError("missing authenticated READY")
                if case == "second-connection":
                    try:
                        other = socket.create_connection(ADDRESS, timeout=3)
                    except ConnectionRefusedError:
                        pass
                    else:
                        with other:
                            closed(other)
                if case == "oversized":
                    sock.sendall((16385).to_bytes(4, "big"))
                if case == "mid-frame":
                    sock.sendall((12).to_bytes(4, "big") + b"{")
                sock.shutdown(socket.SHUT_WR)
            closed(sock)
        rc = process.wait(timeout=8)
        log.seek(0)
        diagnostics = log.read().decode("ascii", errors="replace").splitlines()
        clean_eof = case in ("second-connection", "port-in-use")
        if (rc == 0) != clean_eof or any("service_decision" in s for s in diagnostics):
            raise ValueError(f"unexpected native termination: {rc}, {diagnostics}")
        return {"case": case, "exit": rc, "native_decisions": 0, "physics_steps": 0,
                "diagnostics": diagnostics, **conflict}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    path = ap.parse_args().output
    failures = 0
    with path.open("x", encoding="utf-8") as out:
        for case in ("wrong-token", "missing-token", "second-connection", "oversized", "mid-frame", "port-in-use"):
            try:
                result = {**run_case(case), "status": "PASS"}
            except (OSError, EOFError, ValueError, subprocess.TimeoutExpired) as exc:
                result = {"case": case, "status": "FAIL", "error": str(exc)}
                failures += 1
            print(json.dumps(result), file=out, flush=True)
            print(case, result["status"], flush=True)
    raise SystemExit(bool(failures))
