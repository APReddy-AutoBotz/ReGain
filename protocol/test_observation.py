import copy
import json
from pathlib import Path
import struct
import unittest

from protocol.observation import (
    MAX_BODY_BYTES, ObservationError, body_length, decode_observation, encode_observation,
)


GOLDEN = json.loads((Path(__file__).parent / "fixtures/observation-v1.json").read_bytes())


def framed(body):
    return struct.pack("!I", len(body)) + body


def decode(frame):
    return decode_observation(frame, session_id=GOLDEN["session_id"], expected_seq=1)


class ObservationTests(unittest.TestCase):
    def test_golden_roundtrip(self):
        frame = encode_observation(GOLDEN)
        self.assertEqual(frame, framed(frame[4:]))
        self.assertEqual(decode(frame), GOLDEN)
        self.assertEqual(decode(frame)["host_sent_monotonic_ns"], str(2**53 + 1))

    def test_unavailable_force_is_preserved(self):
        sample = copy.deepcopy(GOLDEN)
        sample["left"].update(resultant_force_n=None, ground_force_vector_n=None)
        self.assertIsNone(decode(encode_observation(sample))["left"]["resultant_force_n"])

    def test_length_prefix_before_body(self):
        for header in (b"", bytes(3), bytes(4), struct.pack("!I", MAX_BODY_BYTES + 1)):
            with self.subTest(header=header), self.assertRaises(ObservationError):
                body_length(header)
        self.assertEqual(body_length(struct.pack("!I", MAX_BODY_BYTES)), MAX_BODY_BYTES)

    def test_incomplete_extra_malformed_or_ambiguous_body(self):
        frame = encode_observation(GOLDEN)
        for bad in (frame[:-1], frame + b" ", framed(b"{"), framed(bytes([255])),
                    framed(frame[4:].replace(b'"version":1', b'"version":2,"version":1')),
                    framed(b"[" * 2000 + b"]" * 2000)):
            with self.subTest(length=len(bad)), self.assertRaises(ObservationError):
                decode(bad)

    def test_nonfinite_rejected_on_wire(self):
        for literal in (b"NaN", b"Infinity", b"-Infinity", b"1e999"):
            body = encode_observation(GOLDEN)[4:].replace(b'"sim_time_s":0.0', b'"sim_time_s":' + literal)
            with self.subTest(literal=literal), self.assertRaises(ObservationError):
                decode(framed(body))

    def test_invalid_fields_types_units_and_bounds(self):
        for key, value in (
            ("type", "PROPOSAL"), ("version", 2), ("version", True), ("valid", False),
            ("seq", True), ("seq", 0), ("seq", 2**31), ("session_id", ""),
            ("session_id", "a" * 65), ("host_sent_monotonic_ns", "00"),
            ("host_sent_monotonic_ns", str(2**64)), ("host_sent_monotonic_ns", 1),
            ("sim_time_s", -0.1), ("sim_time_s", 10**400), ("com_xz_m", [1]),
            ("pitch_rate_rad_s", True), ("extra", 1),
        ):
            with self.subTest(key=key, value=value), self.assertRaises(ObservationError):
                encode_observation({**GOLDEN, key: value})
        for key, value in (("position_rad", None), ("normal_force_n", -1),
                           ("ground_force_vector_n", [1, None, 3]), ("contact", 1)):
            sample = copy.deepcopy(GOLDEN)
            sample["left"][key] = value
            with self.subTest(key=key), self.assertRaises(ObservationError):
                encode_observation(sample)
        incomplete = GOLDEN.copy()
        del incomplete["right"]
        with self.assertRaises(ObservationError):
            encode_observation(incomplete)

    def test_stale_skipped_and_cross_session_rejected(self):
        for session, seq, pending in (("other", 1, 1), (GOLDEN["session_id"], 1, 2),
                                      (GOLDEN["session_id"], 3, 2)):
            frame = encode_observation({**GOLDEN, "session_id": session, "seq": seq})
            with self.subTest(session=session, seq=seq), self.assertRaises(ObservationError):
                decode_observation(frame, session_id=GOLDEN["session_id"], expected_seq=pending)


if __name__ == "__main__":
    unittest.main()
