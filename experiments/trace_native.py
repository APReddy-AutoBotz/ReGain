"""Coordinate one owner-armed QNX kernel capture with T18 fault case (a)."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time

from protocol.qnx_ssh_session import guest_command


def guest_action(action, label):
    directory = "/tmp/regain-t14-" + label
    signal = "/tmp/regain-20261128/t14-start-" + label
    master = Path.home() / ".local/state/regain/qsti-20261128-a/session-ssh.sock"
    commands = {
        "armed": f"test -f {directory}/armed && test ! -e {signal}",
        "start": (f"set -Ce; umask 077; : > {signal}; i=0; "
                  f"while [ ! -f {directory}/running ]; do i=$((i+1)); "
                  'test "$i" -lt 250 || exit 1; sleep 0.02; done'),
        "status": f"cat {directory}/exit",
        "fetch": f"cat {directory}/capture.kev",
    }
    os.execvp("ssh", ["ssh", "-F", "/dev/null", "-T", "-S", str(master), "-o", "BatchMode=yes",
                      "-o", "ProxyCommand=/bin/false", "-o", "ClearAllForwardings=yes",
                      "-p", "45222", "qnxuser@127.0.0.1", commands[action]])


def record(destination, label):
    from experiments.degraded_native import trial
    from experiments.matched_native import dump

    prefix = guest_command("qsti-20261128-a", [])[:-3]

    def guest(action, **kwargs):
        return subprocess.run([*prefix, "-m", "experiments.trace_native", label, "--guest", action],
                              timeout=15, check=True, **kwargs)

    guest("armed")
    destination.mkdir(parents=True, exist_ok=False)
    result = trial("kill-1", start_trace=lambda: guest("start"))
    dump(destination / "trial.json", result)
    for _ in range(12):
        try:
            status = guest("status", capture_output=True).stdout.strip()
            break
        except subprocess.CalledProcessError:
            time.sleep(0.5)
    else:
        raise RuntimeError("The guest logger did not publish its exit status")
    if status != b"0":
        raise RuntimeError("tracelogger exited " + repr(status))
    path = destination / "capture.kev"
    with path.open("xb") as out:
        guest("fetch", stdout=out)
    data = path.read_bytes()
    receipt = {"trial_status": result["status"], "session": result["session"], "tracelogger_exit": 0,
               "path": path.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
               "requested_seconds": 4, "size_limit": "12M", "excluded_from_paced_statistics": True}
    dump(destination / "capture.json", receipt)
    print(json.dumps(receipt))
    return 0 if data and result["status"] == "PASS" else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("label", help="Unique suffix used by the owner when arming the capture")
    ap.add_argument("destination", nargs="?", type=Path)
    ap.add_argument("--guest", choices=("armed", "start", "status", "fetch"))
    args = ap.parse_args()
    if not re.fullmatch(r"[a-z0-9]{1,16}", args.label):
        ap.error("label must contain 1 to 16 lowercase letters or digits")
    if args.guest:
        guest_action(args.guest, args.label)
    if args.destination is None:
        ap.error("destination is required")
    raise SystemExit(record(args.destination, args.label))
