"""Check the existing private QNX target, or authenticate once in the owner's console."""
import argparse
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

RUNTIME = "qsti-20261128-a"
ROOT = Path(__file__).resolve().parents[1]


def wsl(action):
    from protocol.qnx_ssh_session import guest_command
    return guest_command(RUNTIME, [])[:-3] + ["-m", "studio.guest", action]


def run(action):
    state = Path.home() / ".local/state/regain" / RUNTIME
    pin = state / "session-host-key.known_hosts"
    for path, kind in ((state, stat.S_ISDIR), (pin, stat.S_ISREG)):
        info = path.lstat()
        if not kind(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise RuntimeError("Local QNX session or host-key pin has incorrect ownership or permissions.")
    sock = state / "session-ssh.sock"
    if sock.exists():
        info = sock.lstat()
        if not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise RuntimeError("The QNX session socket is not private to this account.")
    common = ["ssh", "-F", "/dev/null", "-T", "-S", str(sock),
              "-o", "StrictHostKeyChecking=yes", "-o", f"UserKnownHostsFile={pin}",
              "-o", "GlobalKnownHostsFile=/dev/null", "-o", "ForwardAgent=no",
              "-o", "ClearAllForwardings=yes", "-o", "ConnectTimeout=5", "-p", "45222"]
    target = "qnxuser@127.0.0.1"
    if action == "login":
        if subprocess.run([*common, "-O", "check", target], capture_output=True).returncode == 0:
            return 0
        print("ReGain local QNX guest sign-in. Use the qnxuser password for the virtual machine.", flush=True)
        return subprocess.call([*common, "-M", "-o", "ControlPersist=60m",
                                "-o", "IdentityFile=none", "-o", "NumberOfPasswordPrompts=2",
                                "-o", "PreferredAuthentications=keyboard-interactive,password", target, "true"])
    from experiments.g3_transport import artifact
    program = artifact(False, p1=True)
    result = subprocess.run([*common, "-o", "BatchMode=yes", "-o", "ProxyCommand=/bin/false",
                             target, "uname -s && uname -r && openssl dgst -sha256 /tmp/regain-20261128/" + program],
                            capture_output=True, text=True, timeout=8)
    if result.returncode:
        raise RuntimeError("QNX session unavailable. Open guest sign-in and check that the local VM is running.")
    lines = result.stdout.strip().splitlines()
    expected = json.loads((ROOT / "experiments/p1-1-runtime-v1.json").read_bytes())["guest_elf_sha256"]["regain-loop"]
    if len(lines) != 3 or lines[0] != "QNX" or not lines[1].startswith("8.") or lines[2].split()[-1:] != [expected]:
        raise RuntimeError("Guest identity or production controller digest did not match the P1 freeze.")
    print(json.dumps({"online": True, "os": lines[0], "version": lines[1], "digest": expected}))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=["check", "login"])
    action = ap.parse_args().action
    try:
        if os.name == "nt":
            sys.exit(subprocess.call(wsl(action)))
        sys.exit(run(action))
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
