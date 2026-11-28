"""Host-only PTY tests for the QEMU serial deployment protocol. Run with WSL python3."""
import contextlib
import fcntl
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import pty
import select
import shutil
import socket
import subprocess
import tempfile
import termios
import threading
import unittest
from unittest import mock


spec = importlib.util.spec_from_file_location("deploy_serial", Path(__file__).with_name("deploy-qnx-serial.py"))
deployer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(deployer)


@contextlib.contextmanager
def shell_link(path=None):
    master, slave = pty.openpty()
    env = dict(os.environ, ENV="/dev/null", PS1="# ", PS2="> ", TERM="dumb")
    if path is not None:
        env["PATH"] = path

    def acquire_terminal():
        os.setsid()
        fcntl.ioctl(0, termios.TIOCSCTTY, 0)

    shell = subprocess.Popen(["/bin/sh", "-i"], stdin=slave, stdout=slave, stderr=slave,
                             preexec_fn=acquire_terminal, env=env)
    os.close(slave)
    client, bridge = socket.socketpair()
    stopping = threading.Event()

    def relay():
        try:
            while not stopping.is_set():
                ready, _, _ = select.select([master, bridge], [], [], 0.1)
                if master in ready:
                    bridge.sendall(os.read(master, 8192))
                if bridge in ready:
                    block = bridge.recv(8192)
                    if not block:
                        break
                    os.write(master, block)
        except OSError:
            pass

    thread = threading.Thread(target=relay, daemon=True)
    thread.start()
    try:
        yield deployer.Serial(client, 40, rate=50000)
    finally:
        stopping.set()
        client.close()
        thread.join(1)
        bridge.close()
        shell.terminate()
        try:
            shell.wait(1)
        except subprocess.TimeoutExpired:
            shell.kill()
            shell.wait()
        os.close(master)


class SerialDeployTests(unittest.TestCase):
    def test_transfer_repeat_and_preserve_unrelated(self):
        payloads = {name: bytes(range(256)) * (12 + i) for i, name in enumerate(deployer.BINARIES)}
        with tempfile.TemporaryDirectory() as work:
            root = Path(work) / "target"
            for status in ("verified published", "verified existing"):
                log = io.StringIO()
                with shell_link() as link, contextlib.redirect_stdout(log):
                    deployer.deploy(link, payloads, str(root))
                for name, data in payloads.items():
                    self.assertEqual((root / name).read_bytes(), data)
                    self.assertIn(f"{name} {len(data)} {hashlib.sha256(data).hexdigest()} {status}", log.getvalue())
                self.assertEqual(sorted(p.name for p in root.iterdir()), sorted(payloads))
            (root / "hello").write_bytes(b"unrelated")
            with shell_link() as link, self.assertRaisesRegex(RuntimeError, "preflight"):
                deployer.deploy(link, payloads, str(root))
            self.assertEqual((root / "hello").read_bytes(), b"unrelated")

    def test_raw_openssl_checksum_fallback(self):
        with tempfile.TemporaryDirectory() as work:
            directory = Path(work)
            commands = directory / "commands"
            commands.mkdir()
            for executable in ("openssl", "stty", "mkdir", "ls", "id", "dd", "timeout", "wc", "chmod", "mv", "rm", "rmdir"):
                target = shutil.which(executable)
                self.assertIsNotNone(target, executable)
                (commands / executable).symlink_to(target)
            payloads = {"hello": bytes(range(256)) * 32}
            with shell_link(str(commands)) as link, contextlib.redirect_stdout(io.StringIO()):
                deployer.deploy(link, payloads, str(directory / "apps"))
            self.assertEqual((directory / "apps" / "hello").read_bytes(), payloads["hello"])

    def test_partial_or_corrupted_block_preserves_terminal_and_destination(self):
        for fault, error in (("truncate", "raw transfer stopped"), ("corrupt", "publish")):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as work, shell_link() as link:
                directory = Path(work) / "apps"
                link.handshake()
                link.command("rg_test_expected=$(stty -g)", "test terminal capture")
                normal_send = link.paced_send

                def altered_send(wire, deadline, premature_end=None):
                    if premature_end is not None:
                        if fault == "truncate":
                            wire = wire[:-13]
                        else:
                            wire = wire[:-1] + bytes([wire[-1] ^ 1])
                    normal_send(wire, deadline, premature_end)

                with mock.patch.object(link, "paced_send", side_effect=altered_send), \
                        mock.patch.object(deployer, "GUEST_TIMEOUT", 2):
                    with self.assertRaisesRegex(RuntimeError, error):
                        deployer.deploy(link, {"hello": bytes(range(256))}, str(directory))
                self.assertEqual(list(directory.iterdir()), [])
                link.command('[ "$(stty -g)" = "$rg_test_expected" ]', "test terminal restoration")

    def test_authentication_prompts_send_no_commands(self):
        for notice in (b"qnx login: ", b"\x1b[?2004l\r\nPassword: "):
            with contextlib.ExitStack() as stack:
                client, server = socket.socketpair()
                stack.enter_context(client)
                stack.enter_context(server)
                server.sendall(notice)
                with self.assertRaises(PermissionError):
                    deployer.Serial(client, 3).handshake()
                self.assertFalse(select.select([server], [], [], 0)[0])

    def test_private_socket_rejects_symlink_and_shared_parent(self):
        with tempfile.TemporaryDirectory() as work, socket.socket(socket.AF_UNIX) as endpoint:
            path = Path(work)
            endpoint.bind(str(path / "serial.sock"))
            self.assertEqual(deployer.private_socket(path), path / "serial.sock")
            os.chmod(path, 0o755)
            with self.assertRaises(ValueError):
                deployer.private_socket(path)
            os.chmod(path, 0o700)
            (path / "serial.sock").rename(path / "actual.sock")
            (path / "serial.sock").symlink_to(path / "actual.sock")
            with self.assertRaises(ValueError):
                deployer.private_socket(path)


if __name__ == "__main__":
    unittest.main()