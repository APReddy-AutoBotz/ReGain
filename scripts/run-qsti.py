"""Run an installed x86_64 QNX QSTI disk privately under Ubuntu QEMU."""
import argparse
import os
from pathlib import Path
import stat
import subprocess


def run(disk, state, port, accelerator, *, p1_tcp=False):
    disk = disk.resolve(strict=True)
    state = state.resolve()
    if not disk.is_file() or not 1024 <= port <= 65535:
        raise ValueError("Expected a QSTI disk file and an unprivileged loopback port.")
    if p1_tcp and port == 45223:
        raise ValueError("Choose distinct SSH and P1 TCP ports")
    # Each launch gets a fresh disposable overlay and owner-only console sockets.
    os.umask(0o077)
    state.mkdir(mode=0o700, parents=True, exist_ok=False)
    if stat.S_IMODE(state.stat().st_mode) & 0o077:
        raise ValueError("The runtime socket directory must be private to the Ubuntu account.")
    overlay = state / "guest.qcow2"
    subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", "-F", "raw",
                    "-b", str(disk), str(overlay)], check=True)
    command = [
        "qemu-system-x86_64", "-name", "ReGain-QNX8", "-machine", "pc", "-accel", accelerator,
        "-cpu", "host" if accelerator == "kvm" else "max", "-smp", "4", "-m", "4096",
        "-display", "none", "-vga", "virtio", "-monitor", "none",
        "-qmp", "unix:qmp.sock,server=on,wait=off", "-serial", "unix:serial.sock,server=on,wait=off",
        "-drive", "file=guest.qcow2,format=qcow2,if=ide",
        "-netdev", f"user,id=lan,restrict=on,ipv6=off,hostfwd=tcp:127.0.0.1:{port}-:22" +
                   (",hostfwd=tcp:127.0.0.1:45223-:45223" if p1_tcp else ""),
        "-device", "virtio-net-pci,netdev=lan",
        "-object", "rng-random,filename=/dev/urandom,id=rng0", "-device", "virtio-rng-pci,rng=rng0",
    ]
    print(f"Starting QNX QSTI, {accelerator}, private serial/QMP, SSH at 127.0.0.1:{port}", flush=True)
    return subprocess.run(command, cwd=state).returncode


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw_disk", type=Path)
    parser.add_argument("fresh_private_state_directory", type=Path)
    parser.add_argument("--ssh-port", type=int, default=45222)
    parser.add_argument("--p1-tcp", action="store_true", help="Forward host loopback port 45223 to P1 ingress")
    parser.add_argument("--accel", choices=("kvm", "tcg"), default="kvm")
    args = parser.parse_args()
    raise SystemExit(run(args.raw_disk, args.fresh_private_state_directory, args.ssh_port, args.accel, p1_tcp=args.p1_tcp))
