"""Provision only the two sprint readers in the existing authenticated guest."""
import hashlib
import json
from pathlib import Path
import runpy
import shlex
import subprocess


def main():
    root = Path(__file__).resolve().parents[3]
    publish = runpy.run_path(str(root / "scripts/deploy-frozen-controllers.py"))["PUBLISH"]
    readers = json.loads(Path(__file__).with_name("readers.json").read_bytes())["readers"]
    socket = Path.home() / ".local/state/regain/qsti-20261128-a/session-ssh.sock"
    if not socket.is_socket():
        raise SystemExit("Owner guest sign-in required.")
    for program, pin in readers.items():
        payload = (root / "build/qnx/diagnostics-v2" / program).read_bytes()
        digest = hashlib.sha256(payload).hexdigest()
        if digest != pin["sha256"] or not payload.startswith(b"\x7fELF\x02\x01"):
            raise ValueError("Reader ELF digest mismatch: " + program)
        name = program + "-" + digest[:16]
        remote = "name=" + shlex.quote(name) + "\nexpected=" + digest + "\n" + publish
        subprocess.run(["ssh", "-F", "/dev/null", "-T", "-S", str(socket),
                        "-o", "ControlMaster=no", "-o", "BatchMode=yes", "-o", "ProxyCommand=/bin/false",
                        "-o", "ClearAllForwardings=yes", "-p", "45222", "qnxuser@127.0.0.1", remote],
                       input=payload, timeout=30, check=True)


if __name__ == "__main__":
    main()
