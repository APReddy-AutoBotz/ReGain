"""HOST-ONLY parity tests for the C++ reader used by native ingress.

On Linux with an installed host compiler, run from the repository root:
    c++ -std=c++17 -O2 -fPIC -shared controller/qnx/observation_reader.cpp \
        controller/tests/observation_reader_probe.cpp -o build/observation_reader_test.so
    python3 -m controller.tests.check_observation_reader build/observation_reader_test.so -v

On the verification host the existing Android NDK Clang targeted x86_64-linux-gnu
with -ffreestanding -fno-exceptions -fno-rtti -nostdlib -fuse-ld=lld. The test
loaded the resulting Linux shared object from Python 3 in Ubuntu WSL2. The QNX
build of observation_reader.cpp is a separate object, linked by the ingress.
"""

import ctypes as c
import json
from pathlib import Path
import sys
import unittest

from controller.core.policy import _Sensors
from protocol.observation import encode_observation


class Record(c.Structure):
    _fields_ = [
        ("sensors", _Sensors), ("seq", c.c_uint32), ("sim_time_s", c.c_double), ("com_z_m", c.c_double),
        ("host_token", c.c_char * 21), ("session", c.c_char * 65),
        ("right_resultant_available", c.c_bool), ("left_resultant_available", c.c_bool),
        ("left_resultant_n", c.c_double), ("left_vector_available", c.c_bool), ("right_vector_available", c.c_bool),
        ("left_force_xyz_n", c.c_double * 3), ("right_force_xyz_n", c.c_double * 3),
        ("com_x_m", c.c_double), ("com_vz_m_s", c.c_double),
    ]


ROOT = Path(__file__).resolve().parents[2]
GOLD = json.loads((ROOT / "protocol/fixtures/observation-v1.json").read_bytes())
GOLD_BODY = encode_observation(GOLD)[4:]


class ReaderTests(unittest.TestCase):
    def decode(self, body, session=GOLD["session_id"], sequence=GOLD["seq"]):
        out = Record()
        out.sim_time_s = -15.0
        before = bytes(out)
        ok = self.lib.test_read_body(body, len(body), session.encode(), sequence, c.byref(out))
        if not ok:
            self.assertEqual(bytes(out), before, "a rejected observation changed the output record")
        return out if ok else None

    def test_golden_and_measured_fields_match_original_observations(self):
        runs = ROOT / "evidence/g0-b/20261128-stand-02/command-pair.json"
        samples = [GOLD] + [arm[field] for arm in json.loads(runs.read_bytes()) for field in ("before", "after")]
        for sample in samples:
            record = self.decode(encode_observation(sample)[4:], sample["session_id"], sample["seq"])
            self.assertIsNotNone(record)
            self.assertEqual(record.session.decode(), sample["session_id"])
            self.assertEqual(record.host_token.decode(), sample["host_sent_monotonic_ns"])
            self.assertEqual(record.seq, sample["seq"])
            self.assertEqual(record.sim_time_s, sample["sim_time_s"])
            self.assertEqual([record.com_x_m, record.com_z_m], sample["com_xz_m"])
            self.assertEqual([record.sensors.com_vx_m_s, record.com_vz_m_s], sample["com_velocity_xz_m_s"])
            self.assertEqual(record.sensors.pitch_rad, sample["torso_pitch_rad"])
            self.assertEqual(record.sensors.pitch_rate_rad_s, sample["pitch_rate_rad_s"])
            for side in ("left", "right"):
                limb = sample[side]
                self.assertEqual(getattr(record.sensors, side+"_normal_n"), limb["normal_force_n"])
                self.assertEqual(getattr(record.sensors, side+"_angle_rad"), limb["position_rad"])
                self.assertEqual(getattr(record.sensors, side+"_velocity_rad_s"), limb["velocity_rad_s"])
                self.assertEqual(bool(getattr(record.sensors, side+"_contact")), limb["contact"])
                self.assertTrue(getattr(record, side+"_resultant_available"))
                self.assertTrue(getattr(record, side+"_vector_available"))
                self.assertEqual(list(getattr(record, side+"_force_xyz_n")), limb["ground_force_vector_n"])
            self.assertEqual(record.sensors.right_resultant_n, sample["right"]["resultant_force_n"])
            self.assertEqual(record.left_resultant_n, sample["left"]["resultant_force_n"])

    def test_nonfinite_malformed_and_invalid_utf8(self):
        invalid = [GOLD_BODY[:-1], GOLD_BODY + b"0", b"\xef\xbb\xbf" + GOLD_BODY,
                   GOLD_BODY.replace(b"right", b"r\xffght"), b"/* bad */" + GOLD_BODY,
                   GOLD_BODY + b"\x00", GOLD_BODY.replace(b'"session_id"', br'"session\u0000id"'),
                   GOLD_BODY.replace(b'"seq"', br'"s\udc80q"'), GOLD_BODY[:-1]+b",}"]
        for literal in (b"NaN", b"1e9999", b"-Infinity", b".5", b"1.", b"01", b"1e+", b"0x10", b"true"):
            invalid.append(GOLD_BODY.replace(b'"sim_time_s":0.0', b'"sim_time_s":'+literal))
        for body in invalid:
            with self.subTest(end=body[-32:]):
                self.assertIsNone(self.decode(body))

    def test_duplicate_missing_unknown_fields_and_vectors(self):
        for old, new in (
            (b'"seq":1', br'"s\u0065q":1,"seq":1'), (b'"left":', b'"spare":'),
            (b'"contact":true', b'"contact":true,"contact":false'),
            (b'"valid":true,', b""), (b'"valid":true', b'"valid":false'),
            (b'"normal_force_n":20.0', b'"normal_force_n":-0.1'),
            (b'"com_xz_m":[0.01,1.0]', b'"com_xz_m":[0.01,1.0,2]'),
        ):
            self.assertIn(old, GOLD_BODY)
            with self.subTest(new=new):
                self.assertIsNone(self.decode(GOLD_BODY.replace(old, new)))

    def test_identity_and_integer_lexemes(self):
        for value in ("01", "1.0", "1e0", "true", "0", "2147483648", "-1"):
            self.assertIsNone(self.decode(GOLD_BODY.replace(b'"seq":1', b'"seq":'+value.encode())))
        self.assertIsNone(self.decode(GOLD_BODY.replace(b'"version":1', b'"version":1.0')))
        self.assertIsNone(self.decode(GOLD_BODY, sequence=2))
        self.assertIsNone(self.decode(GOLD_BODY, session="other-run"))
        for token in ("", "00", "-1", "18446744073709551616", "184467440737095516150"):
            self.assertIsNone(self.decode(GOLD_BODY.replace(b"9007199254740993", token.encode())))
        maximum = self.decode(GOLD_BODY.replace(b"9007199254740993", b"18446744073709551615"))
        self.assertEqual(maximum.host_token, b"18446744073709551615")
        self.assertEqual(self.decode(GOLD_BODY.replace(b'"seq"', br'"s\u0065q"')).seq, 1)

    def test_body_bound_nullable_forces_and_order(self):
        for size in (0, 1, 16385):
            self.assertIsNone(self.decode(b" " * size))
        self.assertIsNotNone(self.decode(GOLD_BODY.ljust(16384)))
        different = dict(reversed(list(GOLD.items())))
        for side in ("left", "right"):
            different[side] = dict(reversed(list(different[side].items())))
            different[side].update(resultant_force_n=None, ground_force_vector_n=None)
        record = self.decode(encode_observation(different)[4:])
        self.assertFalse(record.left_resultant_available or record.right_resultant_available)
        self.assertFalse(record.left_vector_available or record.right_vector_available)
        self.assertEqual(record.sensors.right_resultant_n, GOLD["right"]["normal_force_n"])


if __name__ == "__main__":
    lib = c.CDLL(str(Path(sys.argv.pop(1)).resolve()))
    lib.test_read_body.argtypes = [c.c_char_p, c.c_size_t, c.c_char_p, c.c_uint32, c.POINTER(Record)]
    lib.test_read_body.restype = c.c_int
    lib.test_guest_record_size.restype = c.c_size_t
    if c.sizeof(Record) != lib.test_guest_record_size():
        raise RuntimeError("test ABI layout mismatch")
    ReaderTests.lib = lib
    unittest.main()
