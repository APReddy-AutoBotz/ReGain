"""WSL stdio adapter for one verified framed exchange on the signed-in QEMU console."""

import argparse
import hashlib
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
        raise TimeoutError("serial transport deadline")
    readers, writers, _ = select.select([] if writable else [fd], [fd] if writable else [], [], remaining)
    if not (readers or writers):
        raise TimeoutError("serial transport deadline")


def read_exact(fd, length, deadline):
    buf = bytearray()
    while len(buf) < length:
        wait_fd(fd, deadline)
        try:
            block = os.read(fd, length - len(buf))
        except BlockingIOError:
            continue
        if not block:
            raise EOFError("unexpected end of stream")
        buf.extend(block)
    return bytes(buf)


def send(fd, data, deadline):
    remaining = memoryview(data)
    while remaining:
        wait_fd(fd, deadline, writable=True)
        try:
            n = os.write(fd, remaining[:4096])
        except BlockingIOError:
            continue
        if n <= 0:
            raise EOFError("serial write failed")
        remaining = remaining[n:]


def serial_write(fd, payload, deadline):
    # The QEMU UART received the verified deployment at this paced burst size.
    for start in range(0, len(payload), 8):
        part = payload[start:start + 8]
        send(fd, part, deadline)
        time.sleep(len(part) / 1500.0)


def shell_prompt(fd, deadline):
    # The owner explicitly leaves the already authenticated console at a shell prompt.
    # Probe using only a carriage return; never answer a login or password prompt.
    send(fd, b"\r", deadline)
    transcript = bytearray()
    while len(transcript) < 8192:
        wait_fd(fd, deadline)
        try:
            chunk = os.read(fd, 512)
        except BlockingIOError:
            continue
        if not chunk:
            raise EOFError("guest serial console disconnected")
        transcript.extend(chunk)
        plain = re.sub(rb"\x1b\[[0-?]*[ -/]*[@-~]", b"", bytes(transcript))
        if re.search(rb"(?:^|[\r\n])[^\r\n]{0,100}(?:login|username|password)\s*:\s*\Z", plain, re.I):
            raise ValueError("guest console requires personal authentication")
        if re.search(rb"(?:^|[\r\n])[^\r\n]{0,100}[#$][ \t]*\Z", plain):
            return
    raise ValueError("confirmed guest shell prompt unavailable")


def frame(fd, maximum, deadline):
    header = read_exact(fd, 4, deadline)
    size, = struct.unpack("!I", header)
    if not 0 < size <= maximum:
        raise ValueError("serial frame length outside bounds")
    return header + read_exact(fd, size, deadline)


def through(fd, marker, deadline):
    # Read exactly through the marker, retaining any immediately adjacent frame in the kernel.
    tail = bytearray()
    for _ in range(8192):
        tail.extend(read_exact(fd, 1, deadline))
        if tail.endswith(marker):
            return
        if len(tail) > len(marker):
            del tail[0]
    raise ValueError("serial synchronization marker absent")


def command(args):
    if args.action == "replay":
        # A bounded read provides the EOF required by the native golden replay. The local
        # request is already available and verified before this pipeline is launched.
        return f"timeout 15 dd bs=1 count=560 2>/dev/null | {GUEST_BIN}/regain-replay"
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", args.session) or args.arm not in ARMS:
        raise ValueError("invalid native session or arm")
    if not 0 < args.weight < math.inf or not 0 < args.envelope <= 2:
        raise ValueError("invalid native model weight or envelope")
    return (f"timeout 15 {GUEST_BIN}/regain-loop {args.session} {args.arm} "
            f"{args.weight:.17g} {args.envelope:.17g} once")


def exchange(sock, action, program, input_fd, output_fd, deadline):
    fd = sock.fileno()
    request = None
    if action == "replay":
        request = frame(input_fd, MAX_REQUEST, deadline)
        if len(request) != 560 or hashlib.sha256(request[4:]).hexdigest() != GOLDEN_DIGEST:
            raise ValueError("replay requires the exact frozen v1 fixture")
        wait_fd(input_fd, deadline)
        if os.read(input_fd, 1):
            raise ValueError("unexpected trailing replay input")

    tag = secrets.token_hex(10)
    start = ("RG_BEGIN_" + tag + "|").encode()
    end = ("RG_END_" + tag + "=").encode()
    # Split marker strings so the shell's echoed command cannot satisfy the marker wait.
    # stty -g is a space-separated list of settings on QNX. Expand those words without globbing.
    line = (
        "(set -f; rg_saved=$(stty -g) || exit 81; "
        "stty raw -echo || { stty $rg_saved; exit 82; }; "
        f"printf '%s%s|' RG_BEGIN_ {tag}; "
        f"{program}; rg_rc=$?; "
        "stty $rg_saved || { stty sane; rg_rc=83; }; "
        f"printf '\\n%s%s=%d\\n' RG_END_ {tag} \"$rg_rc\")\r"
    )
    shell_prompt(fd, min(deadline, time.monotonic() + 6))
    serial_write(fd, line.encode("ascii"), deadline)
    through(fd, start, deadline)
    if action == "loop":
        send(output_fd, frame(fd, MAX_REPLY, deadline), deadline)  # READY
        request = frame(input_fd, MAX_REQUEST, deadline)
    serial_write(fd, request, deadline)
    reply = frame(fd, MAX_REPLY, deadline)
    through(fd, end, deadline)
    rc = bytearray()
    while len(rc) < 5:
        char = read_exact(fd, 1, deadline)
        if char == b"\n":
            break
        rc.extend(char)
    if rc.rstrip(b"\r") != b"0":
        raise ValueError("guest process or terminal restoration failed")
    send(output_fd, reply, deadline)
    if action == "loop":
        # NativeSession checks that its adapter remains live until the approved cycle is consumed.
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
        guest.setblocking(False)
        os.set_blocking(0, False)
        os.set_blocking(1, False)
        exchange(guest, args.action, program, 0, 1, deadline)


if __name__ == "__main__":
    try:
        main()
    except (EOFError, OSError, ValueError) as error:
        print(f"serial adapter stopped: {error}", file=sys.stderr)
        sys.exit(1)
