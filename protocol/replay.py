"""G0 host replay of exactly one frozen v1 observation over a private guest stream."""

import argparse
import binascii
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time

from .qnx_ssh_session import guest_command
from .observation import body_length, encode_observation


GOLDEN = Path(__file__).with_name("fixtures") / "observation-v1.json"
MAX_REPLY = 512
PRIVATE_V4 = tuple(map(ipaddress.ip_network, ("127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))


class ReplayError(ValueError):
    pass


def frozen_request():
    sample = json.loads(GOLDEN.read_bytes())
    return sample, encode_observation(sample)


def emit_header(destination):
    sample, frame = frozen_request()
    body = frame[4:]
    rows = [", ".join(f"0x{b:02x}" for b in body[i:i+16]) for i in range(0, len(body), 16)]
    destination.write_text(
        "/* Generated from the checked-in v1 fixture by protocol.replay. */\n"
        + "static const unsigned char golden_body[] = {\n    " + ",\n    ".join(rows) + "\n};\n"
        + f'static const char fixture_session[] = "{sample["session_id"]}";\n'
        + f'static const int fixture_seq = {sample["seq"]};\n'
        + f'static const char fixture_token[] = "{sample["host_sent_monotonic_ns"]}";\n',
        encoding="ascii", newline="\n")


def ssh_command(address, port, user, pin_file, identity_file=None):
    """The operator verifies this exact target address/key against the guest console."""
    ip = ipaddress.IPv4Address(address)
    if not any(ip in net for net in PRIVATE_V4) or not 1 <= port <= 65535:
        raise ReplayError("expected a private or loopback IPv4 target and valid port")
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]{0,31}", user):
        raise ReplayError("invalid guest user")
    path = pin_file.resolve(strict=True)
    path_text = path.as_posix()
    if any(c in path_text for c in '"\r\n%$') or not path.is_file() or path.stat().st_size > 4096:
        raise ReplayError("invalid pinned known_hosts file")
    target = str(ip) if port == 22 else f"[{ip}]:{port}"
    pin = path.read_text(encoding="ascii").strip().split()
    if len(pin) != 3 or pin[:2] != [target, "ssh-ed25519"]:
        raise ReplayError("pin file requires exactly one target-specific ssh-ed25519 entry")
    try:
        key = binascii.a2b_base64(pin[2], strict_mode=True)
    except binascii.Error as error:
        raise ReplayError("invalid public host key") from error
    if len(key) != 51 or not key.startswith(b"\0\0\0\x0bssh-ed25519\0\0\0\x20"):
        raise ReplayError("invalid Ed25519 public host key")
    identity_options = []
    if identity_file is not None:
        identity = identity_file.resolve(strict=True)
        if not identity.is_file():
            raise ReplayError("expected local SSH identity file")
        identity_options = ["-o", "IdentitiesOnly=yes", "-i", str(identity)]
    return ["ssh", *identity_options, "-F", "none", "-T", "-o", "BatchMode=yes", "-o", "ClearAllForwardings=yes",
            "-o", "ForwardAgent=no", "-o", "StrictHostKeyChecking=yes", "-o", "UpdateHostKeys=no",
            "-o", "GlobalKnownHostsFile=none", "-o", "HostKeyAlgorithms=ssh-ed25519",
            "-o", f'UserKnownHostsFile="{path_text}"', "-p", str(port), "-l", user, str(ip), "./regain-replay"]


def serial_helper_command(runtime, timeout_s):
    helper = Path(__file__).resolve().parents[1] / "scripts/guest-serial-stream.py"
    if os.name == "nt":
        if len(helper.drive) != 2 or helper.drive[1] != ":":
            raise ValueError("serial helper must reside on a local drive mounted in WSL")
        linux_path = "/mnt/" + helper.drive[0].lower() + "/" + "/".join(helper.parts[1:])
        launch = ["wsl.exe", "-d", "Ubuntu", "--exec", "python3", linux_path]
    else:
        launch = [sys.executable, str(helper)]
    return [*launch, "--runtime", str(runtime), "--timeout-s", str(timeout_s)]


def verify_reply(encoded, sample, request, platform):
    size = body_length(encoded[:4])
    if size > MAX_REPLY or len(encoded) != size + 4:
        raise ReplayError("invalid replay response length")
    def unique(pairs):
        if len(dict(pairs)) != len(pairs):
            raise ReplayError("duplicate replay field")
        return dict(pairs)
    try:
        reply = json.loads(encoded[4:].decode("utf-8"), object_pairs_hook=unique)
    except (ValueError, RecursionError) as error:
        raise ReplayError("invalid replay response") from error
    expected = {"version": 1, "type": "REPLAY_RESULT", "mode": "HOST-REPLAY", "platform": platform,
                "session_id": sample["session_id"], "seq": sample["seq"],
                "host_sent_monotonic_ns": sample["host_sent_monotonic_ns"],
                "body_bytes": len(request) - 4, "crc32": f"{binascii.crc32(request[4:]):08x}"}
    if not isinstance(reply, dict) or reply.keys() != expected.keys() | {"peer_compute_ns"}:
        raise ReplayError("unexpected replay fields")
    if any(type(reply[k]) is not type(v) or reply[k] != v for k, v in expected.items()):
        raise ReplayError("replay identity, checksum or byte count mismatch")
    ns = reply["peer_compute_ns"]
    if not isinstance(ns, str) or not re.fullmatch(r"0|[1-9][0-9]{0,19}", ns) or int(ns) >= 2**64:
        raise ReplayError("invalid peer interval")
    return reply


def exchange(command, *, timeout_s, platform="QNX"):
    """Bound the whole stdio round trip including startup, EOF, and exit."""
    if not 0 < timeout_s <= 30:
        raise ReplayError("invalid replay timeout")
    sample, request = frozen_request()
    start = time.monotonic_ns()
    deadline = start + int(timeout_s * 1e9)
    proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    deadline_fired = threading.Event()

    def expire():
        deadline_fired.set()
        proc.kill()

    timer = threading.Timer(max(0.0, (deadline-time.monotonic_ns())/1e9), expire)
    timer.daemon = True
    timer.start()
    try:
        proc.stdin.write(request)
        proc.stdin.close()
        header = proc.stdout.read(4)
        length = body_length(header)
        if length > MAX_REPLY:
            raise ReplayError("oversized replay reply")
        encoded = header + proc.stdout.read(length)
        if proc.stdout.read(1):
            raise ReplayError("extra replay reply bytes")
        if proc.wait() != 0:
            raise ReplayError("replay peer exited unsuccessfully")
        reply = verify_reply(encoded, sample, request, platform)
        end = time.monotonic_ns()
        if deadline_fired.is_set() or end >= deadline:
            raise TimeoutError("replay host deadline expired")
        return {"mode": "HOST-REPLAY", "host_rtt_including_ssh_ns": end-start,
                "request_body_sha256": hashlib.sha256(request[4:]).hexdigest(), "reply": reply}
    except (OSError, ValueError) as error:
        if deadline_fired.is_set() or time.monotonic_ns() >= deadline:
            raise TimeoutError("replay host deadline expired") from error
        raise
    finally:
        timer.cancel()
        if proc.poll() is None:
            proc.kill()
        proc.wait()
        proc.stdin.close()
        proc.stdout.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="action", required=True)
    build = modes.add_parser("header", help="emit the golden fixture as an immutable C build input")
    build.add_argument("destination", type=Path)
    run = modes.add_parser("run", help="exchange the fixture with a booted QNX guest")
    run.add_argument("--address", required=True, help="operator-verified private IPv4 guest/forward")
    run.add_argument("--port", type=int, default=22)
    run.add_argument("--user", required=True)
    run.add_argument("--known-hosts", required=True, type=Path)
    run.add_argument("--identity", type=Path, help="local identity for the private guest session")
    run.add_argument("--timeout-s", type=float, default=10.0)
    serial = modes.add_parser("serial", help="exchange the fixture over the signed-in private QEMU serial console")
    serial.add_argument("--runtime", required=True, help="owner-only runtime under ~/.local/state/regain")
    serial.add_argument("--timeout-s", type=float, default=30.0)
    master = modes.add_parser("ssh-session", help="reuse the owner's temporary local SSH session")
    master.add_argument("--runtime", required=True)
    master.add_argument("--timeout-s", type=float, default=15.0)
    args = parser.parse_args()
    if args.action == "header":
        emit_header(args.destination)
    elif args.action == "ssh-session":
        result = exchange(guest_command(args.runtime, ["regain-replay"]), timeout_s=args.timeout_s)
        result["transport"] = "PRIVATE-SSH-CONTROL-SESSION"
        print(json.dumps(result, indent=2))
    elif args.action == "serial":
        command = [*serial_helper_command(args.runtime, 0.85 * args.timeout_s), "replay"]
        result = exchange(command, timeout_s=args.timeout_s)
        result["host_round_trip_including_wsl_serial_ns"] = result.pop("host_rtt_including_ssh_ns")
        result["transport"] = "PRIVATE-QEMU-SERIAL"
        print(json.dumps(result, indent=2))
    else:
        command = ssh_command(args.address, args.port, args.user, args.known_hosts, args.identity)
        print(json.dumps(exchange(command, timeout_s=args.timeout_s), indent=2))
