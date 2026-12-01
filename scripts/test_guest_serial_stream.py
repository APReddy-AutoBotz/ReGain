"""HOST-ONLY interactive Linux PTY and socket tests. No QEMU endpoint is opened."""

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


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(filename))
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


adapter = module("serial_stream", "guest-serial-stream.py")
fixture = module("shell_fixture", "test_deploy_qnx_serial.py")


def framed(body):
    return struct.pack("!I", len(body)) + body


class SerialStreamTests(unittest.TestCase):
    def run_pair(self, mode, request, expected_exit=0):
        with tempfile.TemporaryDirectory() as work, fixture.shell_link() as link:
            script = Path(work) / "host_only_peer.py"
            script.write_text(
                "import struct,sys,pathlib\n"
                "def frame(b): return struct.pack('!I',len(b))+b\n"
                "if sys.argv[1]=='loop':\n"
                " sys.stdout.buffer.write(frame(b'READY')); sys.stdout.buffer.flush()\n"
                "data=sys.stdin.buffer.read()\n"
                "pathlib.Path(sys.argv[2]).write_bytes(data)\n"
                "sys.stdout.buffer.write(frame(bytes(range(256)))); sys.stdout.buffer.flush()\n"
                "sys.exit(int(sys.argv[3]))\n", encoding="ascii")
            saved = Path(work) / "received"
            program = f"python3 {script} {mode} {saved} {expected_exit}"
            host_in, caller = socket.socketpair()
            host_out, observer = socket.socketpair()
            output, errors = [], []
            deadline = time.monotonic() + 12

            def client():
                try:
                    if mode == "loop":
                        output.append(adapter.frame(observer.fileno(), 2048, deadline))
                    caller.sendall(request)
                    if mode == "replay":
                        caller.shutdown(socket.SHUT_WR)
                    if not expected_exit:
                        output.append(adapter.frame(observer.fileno(), 2048, deadline))
                except Exception as error:
                    errors.append(error)
                finally:
                    caller.close()
                    observer.close()

            thread = threading.Thread(target=client)
            thread.start()
            with host_in, host_out:
                if expected_exit:
                    with self.assertRaisesRegex(ValueError, f"guest process exit {expected_exit}"):
                        adapter.exchange(link, mode, program, host_in.fileno(), host_out.fileno(), deadline)
                else:
                    adapter.exchange(link, mode, program, host_in.fileno(), host_out.fileno(), deadline)
            thread.join(3)
            self.assertFalse(thread.is_alive())
            self.assertEqual(errors, [])
            self.assertEqual(saved.read_bytes(), request)
            return output

    def test_loop_exposes_process_ready_and_verifies_final_status(self):
        request = framed(bytes(reversed(range(256))) * 3)
        self.assertEqual(self.run_pair("loop", request), [framed(b"READY"), framed(bytes(range(256)))])
        self.assertEqual(self.run_pair("loop", request, 1), [framed(b"READY")])

    def test_frozen_replay(self):
        root = Path(__file__).resolve().parents[1]
        tree = json.loads((root / "protocol/fixtures/observation-v1.json").read_bytes())
        payload = json.dumps(tree, separators=(",", ":")).encode()
        self.assertEqual(hashlib.sha256(payload).hexdigest(), adapter.GOLDEN_DIGEST)
        self.assertEqual(self.run_pair("replay", framed(payload)), [framed(bytes(range(256)))])

    def test_incomplete_and_unbounded_output_is_refused(self):
        for payload in (b"", b"\x00\x00", framed(b""), framed(b"abc")[:-1], framed(b"x" * 2049)):
            with self.subTest(payload=payload[:5]), self.assertRaises(ValueError):
                adapter.take_frame(payload)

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
