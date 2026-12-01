"""Exercise only the read-only status endpoint of the local diagnostic test session."""
import argparse
import json
import os
from pathlib import Path
import re
import shlex

SESSION = "p1-diag-study"
PATH = "/dev/regain/status"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("read", "access", "loop", "terminate"))
    parser.add_argument("--pid", type=int)
    args = parser.parse_args()
    digest = json.loads(Path("experiments/p1-1-runtime-v1.json").read_bytes())["guest_elf_sha256"]["regain-diag"]
    if not re.fullmatch("[0-9a-f]{64}", digest):
        raise ValueError("invalid diagnostic pin")
    read = "cat " + PATH
    if args.action == "read":
        command = read
    elif args.action == "access":
        command = shlex.join(["/tmp/regain-20261128/regain-diag-" + digest[:16], "--test-access"])
    elif args.action == "loop":
        command = f'i=0; while [ "$i" -lt 300 ]; do {read} || exit 1; i=$((i+1)); done'
    else:
        if args.pid is None or args.pid <= 1:
            raise ValueError("expected the PID printed by the registered manager")
        # The owner-launched manager dropped to qnxuser after attachment. Its
        # executable and session argument must both match before signaling it.
        command = (f'case "$(pidin -p {args.pid} arguments)" in *"/tmp/regain-p1-diag-root/diag {SESSION}"*) '
                   f'kill -9 {args.pid};; *) echo "diagnostic identity mismatch" >&2; exit 1;; esac')
    master = Path.home() / ".local/state/regain/qsti-20261128-a/session-ssh.sock"
    os.execvp("ssh", ["ssh", "-F", "/dev/null", "-T", "-S", str(master), "-o", "BatchMode=yes",
                      "-o", "ProxyCommand=/bin/false", "-o", "ClearAllForwardings=yes",
                      "-p", "45222", "qnxuser@127.0.0.1", command])


if __name__ == "__main__":
    main()
