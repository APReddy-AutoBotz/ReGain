"""One bounded, printable stdio exchange with a native program on the signed-in QEMU console."""

import argparse
import base64
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import secrets
import select
import socket
import stat
import struct
import sys
import time


ROOT = Path.home() / ".local/state/regain"
GUEST_BIN = "/tmp/regain-20261128"
ARMS = ("A", "B", "C", "C-ablation", "phase", "passive")
GOLDEN_DIGEST = "749142f5a89eec81de393f597040e85c1dd083e8c5b180df7f74ae0af20f1241"
MAX_REQUEST = 16 * 1024
MAX_REPLY = 2048

# Use the same authenticated-shell handshake and paced printable writer as ELF deployment.
_spec = importlib.util.spec_from_file_location("deploy_serial", Path(__file__).with_name("deploy-qnx-serial.py"))
_deploy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_deploy)


def private_socket(runtime):
    state = runtime.expanduser()
    if not state.is_absolute() or state.parent != ROOT or state.resolve(strict=True) != state:
        raise ValueError("expected a direct, nonsymlink runtime beneath ~/.local/state/regain")
    for path, kind in ((state, stat.S_ISDIR), (state / "serial.sock", stat.S_ISSOCK)):
        info = path.lstat()
        if not kind(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("expected an owner-only runtime directory and serial socket")
    return str(state / "serial.sock")


def wait_fd(fd, deadline, writable=False):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("stdio deadline")
    ready, written, _ = select.select([] if writable else [fd], [fd] if writable else [], [], remaining)
    if not (ready or written):
        raise TimeoutError("stdio deadline")


def read_exact(fd, length, deadline):
    data = bytearray()
    while len(data) < length:
        wait_fd(fd, deadline)
        try:
            piece = os.read(fd, length - len(data))
        except BlockingIOError:
            continue
        if not piece:
            raise EOFError("incomplete local frame")
        data.extend(piece)
    return bytes(data)


def send(fd, data, deadline):
    remaining = memoryview(data)
    while remaining:
        wait_fd(fd, deadline, writable=True)
        try:
            n = os.write(fd, remaining)
        except BlockingIOError:
            continue
        if n <= 0:
            raise EOFError("local output disconnected")
        remaining = remaining[n:]


def frame(fd, maximum, deadline):
    header = read_exact(fd, 4, deadline)
    size, = struct.unpack("!I", header)
    if not 0 < size <= maximum:
        raise ValueError("frame length outside bounds")
    return header + read_exact(fd, size, deadline)


def command(args):
    if args.action == "replay":
        return f"{GUEST_BIN}/regain-replay"
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", args.session) or args.arm not in ARMS:
        raise ValueError("invalid native session or arm")
    if not 0 < args.weight < math.inf or not 0 < args.envelope <= 2:
        raise ValueError("invalid native model weight or envelope")
    return f"{GUEST_BIN}/regain-loop {args.session} {args.arm} {args.weight:.17g} {args.envelope:.17g} once"


def publish(link, directory, request):
    encoded = base64.b64encode(request).decode("ascii")
    # Short shell lines stay within the guest's canonical input limit. Publish only a
    # fully decoded, length- and SHA-verified regular file.
    lines = ["(", f"cd {directory} || exit 1", ": >obs.b64 || exit 2"]
    lines += [f"printf %s '{encoded[i:i + 96]}' >>obs.b64 || exit 3" for i in range(0, len(encoded), 96)]
    digest = hashlib.sha256(request).hexdigest()
    lines += ["openssl base64 -d -A -in obs.b64 -out in.tmp || exit 4",
              f'[ "$(wc -c <in.tmp)" -eq {len(request)} ] || exit 5',
              'hash=$(openssl dgst -sha256 <in.tmp) || exit 6',
              f'[ "${{hash##* }}" = "{digest}" ] || exit 7', "mv in.tmp in.bin", ")"]
    link.command("\n".join(lines), "atomic framed observation publish")


def snapshot(link, directory, completed, *, audit=False):
    # Both binaries write original big-endian-length-framed native bytes to out.bin.
    # A zero status file is published atomically after native exit. The READY path reads
    # the first frame while native input is still awaiting the host observation.
    target = "status" if completed else "out.bin"
    lines = ["(", f"cd {directory} || exit 1", "n=0", f'while [ ! -s {target} ] && [ "$n" -lt 8 ]; do',
             "sleep 1", "n=$((n+1))", "done", f"test -s {target} || exit 2"]
    if completed:
        lines += ['rc=$(cat status) || exit 3', "printf '\\nRC=%s\\n' \"$rc\""]
        if audit:
            lines += ['test "$(wc -c <err)" -le 4096 || exit 7',
                      "printf '\\nRGERR='", "openssl base64 -A -in err || exit 7", "printf '\\n'"]
        else:
            lines.append('if [ "$rc" != 0 ]; then exit 0; fi')
    lines += [f'[ "$(wc -c <out.bin)" -le {2 * (MAX_REPLY + 4)} ] || exit 5',
              "printf '\\nRGDATA='", "openssl base64 -A -in out.bin || exit 6", '''printf '\\n' ''', ")"]
    text = link.command("\n".join(lines), "completed native output" if completed else "native READY output",
                        wait_seconds=13)
    if completed:
        status = re.findall(r"(?m)^RC=([0-9]{1,3})\r*$", text)
        if audit:
            diag = re.findall(r"(?m)^RGERR=([A-Za-z0-9+/=]*)\r*$", text)
            if len(diag) != 1 or len(status) != 1:
                raise ValueError("incomplete native stderr or exit code")
            sys.stderr.buffer.write(base64.b64decode(diag[0], validate=True))
            print("native_exit=" + status[0], file=sys.stderr, flush=True)
        elif status != ["0"]:
            raise ValueError(f"guest process exit {status[0]}" if len(status) == 1 else "missing guest process status")
    matches = re.findall(r"(?m)^RGDATA=([A-Za-z0-9+/=]+)\r*$", text)
    if len(matches) != 1:
        raise ValueError("missing or ambiguous base64 guest output")
    raw = base64.b64decode(matches[0], validate=True)
    if completed and audit and status != ["0"]:
        # A failed process can report its STOP or rejection but cannot authorize a step.
        _, offset = take_frame(raw)
        if offset != len(raw):
            terminal, end = take_frame(raw, offset)
            if end != len(raw) or json.loads(terminal[4:]).get("status") not in ("STOP", "REJECTED"):
                raise ValueError("failed guest process offered an invalid terminal outcome")
    return raw


class IncompleteFrame(ValueError):
    pass


def take_frame(payload, offset=0):
    if len(payload) < offset + 4:
        raise IncompleteFrame("truncated native frame header")
    size, = struct.unpack_from("!I", payload, offset)
    end = offset + 4 + size
    if not 0 < size <= MAX_REPLY:
        raise ValueError("invalid native frame length")
    if end > len(payload):
        raise IncompleteFrame("truncated native frame body")
    return payload[offset:end], end


def exchange(link, action, program, input_fd, output_fd, deadline, *, audit=False):
    request = None
    if action == "replay":
        request = frame(input_fd, MAX_REQUEST, deadline)
        if len(request) != 560 or hashlib.sha256(request[4:]).hexdigest() != GOLDEN_DIGEST:
            raise ValueError("replay requires the exact frozen v1 fixture")
        wait_fd(input_fd, deadline)
        if os.read(input_fd, 1):
            raise ValueError("unexpected trailing replay input")

    link.handshake()
    directory = "/tmp/rg-frame-" + secrets.token_hex(12)
    link.command(f"(umask 077; mkdir {directory})", "private native framing directory")
    try:
        if action == "replay":
            publish(link, directory, request)
        start = ["(", f"cd {directory} || exit 1", "umask 077"]
        if action == "loop":
            # Pipe creation starts the real guest program immediately. Its own READY is
            # observable while this bounded writer waits for the actual host frame.
            start += ["(", "n=0", 'while [ ! -f in.bin ] && [ "$n" -lt 18 ]; do',
                      "sleep 1", "n=$((n+1))", "done", "test -f in.bin || exit 2", "cat in.bin",
                      f") | timeout 20 {program} >out.bin 2>err"]
        else:
            start += [f"dd bs=1 count=560 <in.bin 2>/dev/null | timeout 15 {program} >out.bin 2>err"]
        start += ["rc=$?", '''printf '%s\\n' "$rc" >status.tmp && mv status.tmp status''',
                  ") </dev/null >/dev/null 2>&1 &"]
        link.command("\n".join(start), "native program launch")
        ready = b""
        if action == "loop":
            while True:
                first = snapshot(link, directory, False)
                try:
                    ready, end = take_frame(first)
                    break
                except IncompleteFrame:
                    # The process may have written its length prefix before its body.
                    if time.monotonic() + 0.05 >= deadline:
                        raise TimeoutError("incomplete native READY")
                    time.sleep(0.05)
            if end != len(first):
                raise ValueError("extra output before host observation")
            send(output_fd, ready, deadline)
            request = frame(input_fd, MAX_REQUEST, deadline)
            publish(link, directory, request)

        final = snapshot(link, directory, True, audit=audit)
        if not final.startswith(ready):
            raise ValueError("native READY changed before completion")
        reply, end = take_frame(final, len(ready))
        if end != len(final):
            raise ValueError("extra native response frame")
    finally:
        if link.at_shell:
            clean = ["(", f"cd {directory} || exit 1", "rm -f obs.b64 in.tmp in.bin out.bin err status.tmp status",
                     "cd /", f"rmdir {directory}", ")"]
            link.command("\n".join(clean), "remove this private frame directory")
    send(output_fd, reply, deadline)
    if action == "loop":
        wait_fd(input_fd, deadline)
        if os.read(input_fd, 1):
            raise ValueError("serial adapter accepts one cycle per guest process")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", required=True, type=Path)
    parser.add_argument("--timeout-s", type=float, default=30.0)
    modes = parser.add_subparsers(dest="action", required=True)
    modes.add_parser("replay")
    loop = modes.add_parser("loop")
    loop.add_argument("session")
    loop.add_argument("arm", choices=ARMS)
    loop.add_argument("weight", type=float)
    loop.add_argument("envelope", type=float)
    args = parser.parse_args()
    if not 0 < args.timeout_s <= 120:
        parser.error("timeout must be in (0, 120] seconds")
    program = command(args)
    path = private_socket(args.runtime)
    deadline = time.monotonic() + args.timeout_s
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as guest:
        guest.settimeout(args.timeout_s)
        guest.connect(path)
        _, uid, _ = struct.unpack("3i", guest.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")))
        if uid != os.getuid():
            raise ValueError("serial peer belongs to another OS account")
        os.set_blocking(0, False)
        os.set_blocking(1, False)
        exchange(_deploy.Serial(guest, args.timeout_s), args.action, program, 0, 1, deadline)


if __name__ == "__main__":
    try:
        main()
    except (EOFError, OSError, ValueError, RuntimeError) as error:
        print(f"serial adapter stopped: {error}", file=sys.stderr)
        sys.exit(1)
