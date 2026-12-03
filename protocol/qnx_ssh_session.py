"""Reuse the owner's temporary OpenSSH master for the local QNX guest probes."""

import argparse
import os
from pathlib import Path
import shlex
import stat
import sys


def guest_command(runtime, program_args):
    if os.name == "nt":
        root = Path(__file__).resolve().parents[1]
        if len(root.drive) != 2 or root.drive[1] != ":":
            raise ValueError("the checkout must be on a local drive mounted in WSL")
        linux_root = "/mnt/" + root.drive[0].lower() + "/" + "/".join(root.parts[1:])
        prefix = ["wsl.exe", "-d", "Ubuntu", "--cd", linux_root, "--exec", "python3"]
    else:
        prefix = [sys.executable]
    return [*prefix, "-m", "protocol.qnx_ssh_session", str(runtime), *program_args]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("program", choices=("regain-replay", "regain-loop", "g3-paced", "g3-matched",
                                            "p1-paced", "p1-matched", "p1-1-paced", "p1-1-matched", "v2-paced", "v2-matched"))
    parser.add_argument("arguments", nargs="*")
    args = parser.parse_args()
    candidate = args.runtime.expanduser()
    if len(candidate.parts) == 1:
        candidate = Path.home() / ".local/state/regain" / candidate
    runtime = candidate.resolve(strict=True)
    if runtime.parent != (Path.home() / ".local/state/regain").resolve():
        raise ValueError("expected a ReGain guest runtime under the local state directory")
    master = runtime / "session-ssh.sock"
    for path in (runtime, master):
        info = path.lstat()
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("the guest runtime and SSH session must be private to this account")
    if not stat.S_ISSOCK(master.lstat().st_mode):
        raise ValueError("the authenticated SSH control socket is unavailable")
    executable = args.program
    if args.program.startswith(("g3-", "p1-", "v2-")):
        from experiments.g3_transport import artifact
        executable = artifact(args.program.endswith("-paced"), p1=args.program.startswith(("p1-", "v2-")), followup=args.program.startswith("p1-1-"),
                              original_p1=args.program in ("p1-paced", "p1-matched"))
    remote = shlex.join(["/tmp/regain-20261128/" + executable, *args.arguments])
    # A missing master must not trigger a second connection or credential prompt.
    os.execvp("ssh", ["ssh", "-F", "/dev/null", "-T", "-S", str(master),
                     "-o", "ControlMaster=no", "-o", "BatchMode=yes",
                     "-o", "ProxyCommand=/bin/false", "-o", "ClearAllForwardings=yes",
                     "-p", "45222", "127.0.0.1", remote])


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        print(f"temporary QNX connection unavailable ({type(exc).__name__})", file=sys.stderr)
        sys.exit(1)
