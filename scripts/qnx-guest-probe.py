"""Deploy or run a hash-identified ReGain test binary on the authenticated QNX serial console."""

import argparse
import base64
import fcntl
import hashlib
import importlib.util
import os
from pathlib import Path
import re
import secrets
import shlex
import socket
import stat
import sys
import time

spec = importlib.util.spec_from_file_location("regain_upload", Path(__file__).with_name("deploy-qnx-serial.py"))
upload = importlib.util.module_from_spec(spec)
spec.loader.exec_module(upload)


def field(output, key, pattern):
    values = re.findall(r"(?m)^" + key + "=(" + pattern + r")\r*$", output)
    if len(values) != 1:
        raise ValueError("missing or ambiguous guest result " + key)
    return values[0]


def execute(link, executable, arguments, seconds):
    link.handshake()
    private = "/tmp/regain-probe-" + secrets.token_hex(12)
    link.command("(umask 077; mkdir " + private + ")", "exclusive guest capture")
    out = private + "/stdout"
    try:
        cmd = shlex.join([executable, *arguments])
        result = link.command(
            f"(umask 077; timeout {seconds} {cmd} </dev/null >{out} 2>&1; rc=$?; "
            f"printf '\\nCODE=%d\\n' \"$rc\"; printf 'BYTES=%d\\n' \"$(wc -c < {out})\"; "
            f"sum=$(openssl dgst -sha256 {out}) && printf 'SHA=%s\\n' \"${{sum##* }}\")",
            "bounded native probe", wait_seconds=seconds + 15)
        code = int(field(result, "CODE", r"[0-9]{1,3}"))
        length = int(field(result, "BYTES", r"[0-9]+"))
        expected = field(result, "SHA", r"[0-9a-f]{64}")
        if length > 2 * 1024 * 1024:
            raise ValueError("guest transcript exceeds 2 MiB")
        data = bytearray()
        for i in range(0, length, 6144):
            chunk = link.command(
                f"(printf '\\nDATA='; dd if={out} bs=6144 skip={i // 6144} count=1 2>/dev/null | "
                "openssl base64 -A; printf '\\n')", "read guest output", wait_seconds=30)
            data.extend(base64.b64decode(field(chunk, "DATA", r"[A-Za-z0-9+/=]*"), validate=True))
        if len(data) != length or hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("guest output length or SHA-256 mismatch")
        sys.stdout.buffer.write(data)
        sys.stdout.buffer.flush()
        print(f"guest_exit={code} stdout_bytes={length} stdout_sha256={expected}", file=sys.stderr)
        return code
    finally:
        if link.at_shell:
            link.command(f"rm -f {out} && rmdir {private}", "remove this test capture")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", required=True, help="private runtime name under ~/.local/state/regain")
    parser.add_argument("--seconds", type=int, default=45, choices=range(1, 301), metavar="1..300")
    parser.add_argument("action", choices=("upload", "run", "stdio"))
    parser.add_argument("elf", type=Path, help="local QNX ELF; its digest identifies the guest copy")
    parser.add_argument("arguments", nargs="*")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", args.runtime):
        parser.error("invalid runtime name")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", args.elf.name):
        parser.error("invalid ELF basename")
    if any(len(v) > 192 or not re.fullmatch(r"[a-zA-Z0-9_./=:+-]+", v) for v in args.arguments):
        parser.error("invalid test argument")
    if args.action == "upload" and args.arguments:
        parser.error("upload takes no test arguments")
    if not stat.S_ISREG(args.elf.lstat().st_mode) or not 0 < args.elf.stat().st_size <= 8 * 1024 * 1024:
        parser.error("expected a regular QNX executable up to 8 MiB")
    data = args.elf.read_bytes()
    if not data.startswith(b"\x7fELF\x02\x01"):
        parser.error("expected a little endian ELF64 binary")
    name = args.elf.name + "-" + hashlib.sha256(data).hexdigest()[:16]
    state = Path.home() / ".local/state/regain" / args.runtime
    endpoint = upload.private_socket(state)
    with (state / "regain-test-console.lock").open("a", encoding="ascii") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with socket.socket(socket.AF_UNIX) as sock:
            sock.settimeout(5)
            sock.connect(os.fspath(endpoint))
            link = upload.Serial(sock, 360 if args.action == "upload" else args.seconds + 180)
            if args.action == "upload":
                upload.deploy(link, {name: data})
                return 0
            executable = upload.DESTINATION + "/" + name
            if args.action == "stdio":
                if len(args.arguments) != 4:
                    parser.error("stdio requires SESSION ARM WEIGHT ENVELOPE for one native interval")
                stream_spec = importlib.util.spec_from_file_location(
                    "guest_stream", Path(__file__).with_name("guest-serial-stream.py"))
                stream = importlib.util.module_from_spec(stream_spec)
                stream_spec.loader.exec_module(stream)
                program = shlex.join([executable, *args.arguments, "once"])
                stream.exchange(link, "loop", program, 0, 1, time.monotonic() + args.seconds, audit=True)
                return 0
            return execute(link, executable, args.arguments, args.seconds)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
