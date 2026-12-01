#!/usr/bin/env python3
"""Deploy the five ReGain simulation executables through an authenticated local QEMU serial shell.

From the checkout in WSL, after leaving the console at the guest shell prompt with Ctrl+]:
    python3 scripts/deploy-qnx-serial.py --state-dir "$REGAIN_QEMU_STATE" --build-dir build/qnx

Each new guest executable is staged privately and published after byte count and SHA-256
verification. A matching existing executable is reused. A different existing file is preserved.
Leave the socket free for the upload. Raw reads acknowledge each 512-byte block and expire
after six seconds without completion. Host writes are paced at 1.5 kB/s. The overall
default timeout is 360 seconds. Transfer uses printable base64 in raw mode to avoid UART
control characters. The guest requires dd, timeout, stty, a base64 decoder and SHA-256.
"""
import argparse
import base64
import hashlib
import os
from pathlib import Path
import re
import secrets
import select
import shlex
import socket
import stat
import sys
import time


BINARIES = ("hello", "ipc_smoke", "regain-replay", "regain-loop", "supervisor_probe")
DESTINATION = "/tmp/regain-20261128"
ANSI = re.compile(rb"\x1b\[[0-?]*[ -/]*[@-~]")
AUTH = re.compile(rb"(?:^|[\r\n])(?:[^\r\n]{0,120}\s)?(?:login|username|password)\s*:\s*(?=[\r\n]|$)", re.I)
PROMPT = re.compile(rb"(?:^|[\r\n])[^\r\n]{0,100}[#$][ \t]*$")
BLOCK_SIZE = 512
GUEST_TIMEOUT = 6
ABC_SHA = hashlib.sha256(b"abc").hexdigest()


class Serial:
    def __init__(self, sock, timeout, rate=1500):
        self.sock = sock
        self.deadline = time.monotonic() + timeout
        self.rate = rate
        self.buffer = b""
        self.at_shell = False

    def remaining(self, deadline):
        left = min(deadline, self.deadline) - time.monotonic()
        if left <= 0:
            raise TimeoutError("Timed out waiting for the guest serial shell.")
        return left

    def receive(self, wait):
        if not select.select([self.sock], [], [], wait)[0]:
            return False
        block = self.sock.recv(8192)
        if not block:
            self.at_shell = False
            raise ConnectionError("Guest serial console closed.")
        self.buffer += block
        if len(self.buffer) > 65536:
            self.at_shell = False
            raise ValueError("Guest output exceeded the per-command limit.")
        if AUTH.search(ANSI.sub(b"", self.buffer)):
            self.at_shell = False
            raise PermissionError("Guest requested authentication. Return to the operator console.")
        return True

    def handshake(self):
        if self.receive(min(0.25, self.remaining(self.deadline))):
            if PROMPT.search(ANSI.sub(b"", self.buffer)):
                self.at_shell = True
                return
        self.sock.sendall(b"\r")
        deadline = time.monotonic() + 6
        while not PROMPT.search(ANSI.sub(b"", self.buffer)):
            self.receive(self.remaining(deadline))
        self.at_shell = True

    def paced_send(self, wire, deadline, premature_end=None):
        for i in range(0, len(wire), 8):
            while self.receive(0):
                self.remaining(deadline)
            if premature_end is not None and premature_end.search(self.buffer):
                raise RuntimeError("Raw guest receiver stopped before completing the block.")
            self.sock.settimeout(self.remaining(deadline))
            chunk = wire[i:i + 8]
            self.sock.sendall(chunk)
            time.sleep(len(chunk) / self.rate)

    def command(self, command, label, *, wait_seconds=12):
        if not self.at_shell:
            raise RuntimeError("A confirmed shell prompt is required.")
        self.at_shell = False
        self.buffer = b""
        marker = secrets.token_hex(16)
        end = re.compile(rb"(?:^|[\r\n])RG" + marker.encode() + rb":([0-9]{1,3})\r*\n")
        # Split the nonce across shell words so serial echo cannot acknowledge an operation.
        trailer = f"printf '\\nRG%s%s:%s\\n' '{marker[:16]}' '{marker[16:]}' \"$?\""
        wire = (command + "\n" + trailer + "\n").replace("\n", "\r").encode("ascii")
        deadline = time.monotonic() + max(wait_seconds, 8 + 2 * len(wire) / self.rate)
        self.paced_send(wire, deadline)
        while True:
            match = end.search(self.buffer)
            if match:
                self.at_shell = True
                if int(match.group(1)):
                    raise RuntimeError(f"Guest rejected {label} (status {int(match.group(1))}).")
                return ANSI.sub(b"", self.buffer[:match.start()]).decode("ascii", errors="replace")
            try:
                self.receive(self.remaining(deadline))
            except TimeoutError as exc:
                raise TimeoutError(f"Timed out waiting for {label}.") from exc


    def upload(self, path, data, label, original_tty):
        if not self.at_shell:
            raise RuntimeError("A confirmed shell prompt is required.")
        self.at_shell = False
        self.buffer = b""
        tag = secrets.token_hex(12)
        # The end marker comes after exit and terminal restoration. Each ready marker
        # acknowledges the previous dd and declares the exact count of its successor.
        prefix = rb"(?:^|[\r\n])RG" + tag.encode()
        ready = re.compile(prefix + rb" R ([0-9]+) ([0-9]+)\r*\n")
        finished = re.compile(prefix + rb" X ([0-9]+)\r*\n")
        line = (
            f"rg_upload {path} {len(data)} {tag[:12]} {tag[12:]}; rg_status=$?; "
            f"if [ \"$rg_status\" != 0 ]; then (set -f; stty ${original_tty}) || stty echo; fi; "
            f"printf '\\nRG%s%s X %d\\n' '{tag[:12]}' '{tag[12:]}' \"$rg_status\"\r"
        )
        self.paced_send(line.encode("ascii"), time.monotonic() + 8)
        offset = 0
        while True:
            deadline = time.monotonic() + GUEST_TIMEOUT + 5
            while True:
                match = finished.search(self.buffer)
                if match:
                    self.at_shell = True
                    if int(match.group(1)) or offset != len(data):
                        raise RuntimeError(f"Guest raw transfer stopped for {label} at byte {offset} (status {int(match.group(1))}).")
                    return
                match = ready.search(self.buffer)
                if match:
                    break
                try:
                    self.receive(self.remaining(deadline))
                except TimeoutError as exc:
                    raise TimeoutError(f"Missing raw acknowledgement for {label} at byte {offset}.") from exc
            count = min(BLOCK_SIZE, len(data) - offset)
            if count <= 0 or (int(match.group(1)), int(match.group(2))) != (offset, count):
                raise ValueError(f"Unexpected raw acknowledgement for {label} at byte {offset}.")
            self.buffer = self.buffer[match.end():]
            # Never continue a delayed transmission near the guest's read timeout.
            self.paced_send(data[offset:offset + count], time.monotonic() + GUEST_TIMEOUT / 2, finished)
            offset += count


def private_socket(state):
    directory = state.lstat()
    if not stat.S_ISDIR(directory.st_mode) or directory.st_uid != os.geteuid() or directory.st_mode & 0o077:
        raise ValueError("Expected an owner-only QEMU state directory owned by this WSL account.")
    path = state / "serial.sock"
    endpoint = path.lstat()
    if not stat.S_ISSOCK(endpoint.st_mode) or endpoint.st_uid != os.geteuid():
        raise ValueError("Expected an owned local serial.sock Unix socket.")
    return path


def inputs(directory):
    payloads = {}
    for name in BINARIES:
        path = directory / name
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= 8 * 1024 * 1024:
            raise ValueError(f"Expected a regular build artifact of 1 byte to 8 MiB for {name}.")
        payloads[name] = path.read_bytes()
        if not payloads[name].startswith(b"\x7fELF\x02\x01") or len(payloads[name]) != info.st_size:
            raise ValueError(f"Expected a complete little-endian ELF64 executable for {name}.")
    return payloads


def stamp(data):
    return len(data), hashlib.sha256(data).hexdigest()


def report_line(output, expected):
    return expected in (line.strip() for line in output.splitlines())


def deploy(port, payloads, destination=DESTINATION):
    port.handshake()
    name = "rg_tty_" + secrets.token_hex(6)
    quoted_dir = shlex.quote(destination)
    stage_name = ".transfer-" + secrets.token_hex(12)
    stage = shlex.quote(destination + "/" + stage_name)
    staged = False
    try:
        port.command(f"{name}=$(stty -g) && stty -echo", "terminal setup")
        # The shell function reads stdin and prints only the digest. Probe the result on known bytes.
        for hash_cmd in (
            "rg_sum=$(sha256sum) && printf '%s\\n' \"${rg_sum%% *}\"",
            "rg_sum=$(openssl dgst -sha256) && printf '%s\\n' \"${rg_sum##* }\"",
        ):
            probe = "rg_hash() { " + hash_cmd + "; }; rg_test=$(printf abc | rg_hash 2>/dev/null); printf '\\nHASH=%s\\n' \"$rg_test\""
            if report_line(port.command(probe, "SHA-256 probe"), "HASH=" + ABC_SHA):
                break
        else:
            raise RuntimeError("Guest requires sha256sum or openssl dgst -sha256.")
        for decoder in ("base64 -d", "openssl base64 -d -A"):
            probe = f"rg_decode() {{ {decoder}; }}; rg_test=$(printf YWJj | rg_decode 2>/dev/null); printf '\\nDECODE=%s\\n' \"$rg_test\""
            if report_line(port.command(probe, "printable raw transfer decoder probe"), "DECODE=abc"):
                break
        else:
            raise RuntimeError("Guest requires base64 -d or openssl base64 -d -A.")
        receiver = [
            "if timeout --foreground 2 dd bs=1 count=0 </dev/null >/dev/null 2>&1; then",
            "rg_timeout_fg=--foreground", "else", "rg_timeout_fg=''", "fi",
            "rg_upload() (", "set -f", "umask 077", 'rg_size=$2',
            'rg_tag="$3$4"', "rg_offset=0", 'rg_terminal=$(stty -g) || exit 20',
            'exec 3>"$1" || exit 21', "trap 'stty $rg_terminal || stty +edit || stty sane' 0",
            "stty raw -echo || exit 22",
            'while [ "$rg_offset" -lt "$rg_size" ]; do',
            'rg_count=$((rg_size-rg_offset))',
            f'[ "$rg_count" -le {BLOCK_SIZE} ] || rg_count={BLOCK_SIZE}',
            'printf \'\\nRG%s R %d %d\\n\' "$rg_tag" "$rg_offset" "$rg_count" || exit 23',
            f'timeout $rg_timeout_fg {GUEST_TIMEOUT} dd bs=1 count="$rg_count" >&3 2>/dev/null || exit 24',
            'rg_offset=$((rg_offset+rg_count))',
            "done", ")", "command -v dd >/dev/null && timeout $rg_timeout_fg 2 dd bs=1 count=0 </dev/null 2>/dev/null",
        ]
        port.command("\n".join(receiver), "bounded raw receiver setup")
        setup = [
            "(", "umask 077", f"rg_dir={quoted_dir}", '[ ! -L "$rg_dir" ] || exit 1',
            '[ -d "$rg_dir" ] || mkdir "$rg_dir" || exit 2',
            'set -- $(LC_ALL=C ls -ldn "$rg_dir")',
            '[ "$3" = "$(id -u)" ] || exit 3',
            'case "$1" in ?????w*|????????w*) exit 4;; esac',
            f"mkdir {stage}", ")",
        ]
        port.command("\n".join(setup), "private guest staging directory")
        staged = True
        # Fail before publishing anything if an unrelated destination already exists.
        pending = []
        for binary, data in payloads.items():
            length, digest = stamp(data)
            path = shlex.quote(destination + "/" + binary)
            check = (f"(\n[ ! -L {path} ] || exit 5\nif [ -e {path} ]; then\n"
                     f"[ -f {path} ] && [ -x {path} ] && [ \"$(wc -c < {path})\" -eq {length} ] || exit 6\n"
                     f"[ \"$(rg_hash < {path})\" = {digest} ] || exit 7\nprintf '\\nEXISTS\\n'\nfi\n)")
            if report_line(port.command(check, binary + " destination preflight"), "EXISTS"):
                print(f"{binary} {length} {digest} verified existing", flush=True)
            else:
                pending.append(binary)
        for binary in pending:
            data = payloads[binary]
            length, digest = stamp(data)
            tmp = f"{stage}/{binary}"
            path = shlex.quote(destination + "/" + binary)
            encoded = f"{stage}/encoded"
            port.upload(encoded, base64.b64encode(data), binary, name)
            finalize = [
                "(", "umask 077", f"rg_decode < {encoded} > {tmp} || exit 8",
                f"rg_count=$(wc -c < {tmp}) && rg_digest=$(rg_hash < {tmp}) || exit 9",
                f'[ "$rg_count" -eq {length} ] && [ "$rg_digest" = {digest} ] || exit 10',
                f"[ ! -e {path} ] && [ ! -L {path} ] || exit 11",
                f"chmod 700 {tmp} && mv {tmp} {path} || exit 12",
                'printf \'\\nVERIFIED %d %s\\n\' "$rg_count" "$rg_digest"', ")",
            ]
            verified = f"VERIFIED {length} {digest}"
            if not report_line(port.command("\n".join(finalize), binary + " publish"), verified):
                raise RuntimeError(f"Missing verification receipt for {binary}.")
            print(f"{binary} {length} {digest} verified published", flush=True)
    finally:
        if port.at_shell:
            try:
                if staged:
                    files = " ".join(f"{stage}/{n}" for n in (*payloads, "encoded"))
                    port.command(f"rm -f {files}\nrmdir {stage}", "private staging cleanup")
            finally:
                if port.at_shell:
                    port.command(f"(set -f; stty ${name}) || stty echo\nunset {name} rg_test", "terminal restore")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--state-dir", required=True, type=Path)
    parser.add_argument("--build-dir", required=True, type=Path)
    parser.add_argument("--timeout", type=int, default=360)
    args = parser.parse_args()
    if not 15 <= args.timeout <= 1800:
        parser.error("--timeout must be between 15 and 1800 seconds")
    payloads = inputs(args.build_dir)
    endpoint = private_socket(args.state_dir.expanduser())
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(5)
        sock.connect(os.fspath(endpoint))
        deploy(Serial(sock, args.timeout), payloads)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as exc:
        sys.exit(str(exc))