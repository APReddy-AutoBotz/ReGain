"""HOST-ONLY checks for the one-fixture SSH replay protocol."""

import base64
import binascii
import json
from pathlib import Path
import sys
import tempfile
import unittest

from protocol.replay import ReplayError, emit_header, exchange, frozen_request, ssh_command, verify_reply


def frame(body):
    return len(body).to_bytes(4, "big") + body


def reply_for(sample, request):
    return {"version": 1, "type": "REPLAY_RESULT", "mode": "HOST-REPLAY", "platform": "HOST-ONLY",
            "session_id": sample["session_id"], "seq": sample["seq"],
            "host_sent_monotonic_ns": sample["host_sent_monotonic_ns"],
            "body_bytes": len(request)-4, "crc32": f"{binascii.crc32(request[4:]):08x}",
            "peer_compute_ns": "12"}


class ReplayChecks(unittest.TestCase):
    def test_frozen_header_exactly_matches_encoded_observation(self):
        sample, request = frozen_request()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "replay_fixture.h"
            emit_header(path)
            text = path.read_text()
        values = text.split("golden_body[] = {")[1].split("};")[0]
        self.assertEqual(bytes(int(b.strip(), 16) for b in values.split(",")), request[4:])
        self.assertIn(sample["session_id"], text)
        self.assertIn(sample["host_sent_monotonic_ns"], text)

    def test_only_closed_replay_shape_is_accepted(self):
        sample, request = frozen_request()
        reply = reply_for(sample, request)
        def check(data):
            return verify_reply(frame(json.dumps(data).encode()), sample, request, "HOST-ONLY")
        self.assertEqual(check(reply), reply)
        for fields in ({"seq": True}, {"crc32": "deadbeef"}, {"session_id": "other"},
                       {"type": "APPROVED"}, {"command": 0}, {"body_bytes": 0}, {"platform": "QNX"},
                       {"host_sent_monotonic_ns": 0}, {"peer_compute_ns": str(2**64)}):
            with self.subTest(fields=fields), self.assertRaises(ReplayError):
                check({**reply, **fields})
        body = json.dumps(reply).encode().replace(b'"seq": 1', b'"seq": 2, "seq": 1')
        with self.assertRaises(ReplayError):
            verify_reply(frame(body), sample, request, "HOST-ONLY")

    def test_no_public_target_shell_options_or_wildcard_host_key(self):
        key = base64.b64encode(b"\0\0\0\x0bssh-ed25519\0\0\0\x20" + bytes(32)).decode()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "pinned host"
            path.write_text(f"[127.0.0.1]:2222 ssh-ed25519 {key}\n")
            args = ssh_command("127.0.0.1", 2222, "guest", path)
            self.assertEqual(args[-2:], ["127.0.0.1", "./regain-replay"])
            self.assertIn("StrictHostKeyChecking=yes", args)
            self.assertIn("GlobalKnownHostsFile=none", args)
            for address, port, user in (("8.8.8.8", 2222, "guest"), ("127.0.0.1", 22, "guest"),
                                        ("127.0.0.1", 2222, "-oProxyCommand=bad"),
                                        ("example.com", 2222, "guest")):
                with self.subTest(address=address, user=user), self.assertRaises(ValueError):
                    ssh_command(address, port, user, path)
            path.write_text(f"* ssh-ed25519 {key}\n")
            with self.assertRaises(ReplayError):
                ssh_command("127.0.0.1", 2222, "guest", path)

    def test_one_framed_exchange_with_an_explicit_host_test_peer(self):
        sample, request = frozen_request()
        encoded = frame(json.dumps(reply_for(sample, request)).encode())
        script = (f"import sys; actual=sys.stdin.buffer.read(); assert actual==bytes.fromhex('{request.hex()}'); "
                  f"sys.stdout.buffer.write(bytes.fromhex('{encoded.hex()}'))")
        result = exchange([sys.executable, "-c", script], timeout_s=4.0, platform="HOST-ONLY")
        self.assertEqual(result["reply"]["platform"], "HOST-ONLY")
        self.assertGreater(result["host_rtt_including_ssh_ns"], 0)

    def test_deadline_and_oversized_or_truncated_peer_output(self):
        with self.assertRaises(TimeoutError):
            exchange([sys.executable, "-c", "import time; time.sleep(4)"], timeout_s=0.1)
        for raw in (bytes.fromhex("00010000"), bytes.fromhex("0000000a7b"), b""):
            code = f"import sys; sys.stdin.buffer.read(); sys.stdout.buffer.write({raw!r})"
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                exchange([sys.executable, "-c", code], timeout_s=4.0)
