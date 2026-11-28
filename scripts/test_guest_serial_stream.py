"""Linux socketpair fixtures for the serial adapter. No QEMU console is opened."""

import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import struct
import tempfile
import threading
import time
import unittest
from unittest import mock


def load_adapter():
    path = Path(__file__).with_name("guest-serial-stream.py")
    spec = importlib.util.spec_from_file_location("regain_serial_stream", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


adapter = load_adapter()


def framed(payload):
    return struct.pack("!I", len(payload)) + payload


class SerialStreamTests(unittest.TestCase):
    def run_pair(self, action, status, request):
        line_seen = []
        output = []
        guest_errors = []
        host, guest = socket.socketpair()
        caller, terminal_in = socket.socketpair()
        terminal_out, observer = socket.socketpair()
        deadline = time.monotonic() + 3

        def remote():
            try:
                self.assertEqual(adapter.read_exact(guest.fileno(), 1, deadline), b"\r")
                guest.sendall(b"\r\n\x1b[?2004h$ ")
                line = bytearray()
                while not line.endswith(b"\r"):
                    line.extend(adapter.read_exact(guest.fileno(), 1, deadline))
                line_seen.append(bytes(line))
                tag = adapter.re.search(rb"RG_BEGIN_ ([a-f0-9]{20});", line).group(1)
                guest.sendall(bytes(line) + b"\x1b[?2004lRG_BEGIN_" + tag + b"|")
                if action == "loop":
                    guest.sendall(framed(b"READY"))
                self.assertEqual(adapter.frame(guest.fileno(), 16384, deadline), request)
                guest.sendall(framed(b"DECISION") + b"\r\nRG_END_" + tag + b"=" + status + b"\r\n")
            except BaseException as exc:
                guest_errors.append(exc)
            finally:
                guest.close()

        def client():
            try:
                if action == "loop":
                    output.append(adapter.frame(observer.fileno(), 2048, deadline))
                caller.sendall(request)
                if action == "replay":
                    caller.shutdown(socket.SHUT_WR)
                if status == b"0":
                    output.append(adapter.frame(observer.fileno(), 2048, deadline))
            finally:
                caller.close()
                observer.close()

        sender = threading.Thread(target=remote)
        driver = threading.Thread(target=client)
        sender.start()
        driver.start()
        try:
            if status == b"0":
                adapter.exchange(host, action, "fixed-test-program", terminal_in.fileno(), terminal_out.fileno(), deadline)
            else:
                with self.assertRaisesRegex(ValueError, "restoration failed"):
                    adapter.exchange(host, action, "fixed-test-program", terminal_in.fileno(), terminal_out.fileno(), deadline)
        finally:
            host.close()
            terminal_out.close()
            terminal_in.close()
            sender.join(3)
            driver.join(3)
        self.assertFalse(sender.is_alive() or driver.is_alive())
        self.assertFalse(guest_errors, guest_errors)
        self.assertIn(b"stty $rg_saved", line_seen[0])
        return output

    def test_loop_marker_fragment_and_verified_exit(self):
        self.assertEqual(self.run_pair("loop", b"0", framed(b"observation")), [framed(b"READY"), framed(b"DECISION")])
        self.assertEqual(self.run_pair("loop", b"1", framed(b"observation")), [framed(b"READY")])

    def test_frozen_replay(self):
        root = Path(__file__).resolve().parents[1]
        tree = json.loads((root / "protocol/fixtures/observation-v1.json").read_bytes())
        payload = json.dumps(tree, separators=(",", ":")).encode()
        self.assertEqual(hashlib.sha256(payload).hexdigest(), adapter.GOLDEN_DIGEST)
        self.assertEqual(self.run_pair("replay", b"0", framed(payload)), [framed(b"DECISION")])

    def test_login_prompt_is_refused_without_input(self):
        host, peer = socket.socketpair()
        with host, peer:
            peer.sendall(b"\r\nQNX login: ")
            with self.assertRaisesRegex(ValueError, "personal authentication"):
                adapter.shell_prompt(host.fileno(), time.monotonic() + 1)
            self.assertEqual(peer.recv(512), b"\r")

    def test_private_runtime(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            state = root / "private"
            state.mkdir(mode=0o700)
            with mock.patch.object(adapter, "ROOT", root), socket.socket(socket.AF_UNIX) as sock:
                path = state / "serial.sock"
                sock.bind(str(path))
                path.chmod(0o700)
                self.assertEqual(adapter.private_socket(state), str(path))
                state.chmod(0o755)
                with self.assertRaises(ValueError):
                    adapter.private_socket(state)
                state.chmod(0o700)
                (root / "link").symlink_to(state)
                with self.assertRaises(ValueError):
                    adapter.private_socket(root / "link")


if __name__ == "__main__":
    unittest.main()
