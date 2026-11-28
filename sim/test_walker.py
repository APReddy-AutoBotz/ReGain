import hashlib
import re
import unittest

import mujoco
import numpy as np

from .walker import MODEL_XML, DRIVEN_JOINTS, Walker


class WalkerChecks(unittest.TestCase):
    def test_vendored_files_match_upstream_hashes(self):
        source = MODEL_XML.parent
        rows = re.findall(
            r"^\| (LICENSE|dm_control/[^ ]+) \| ([0-9a-f]{64}) \|",
            (source / "SOURCE.md").read_text(), re.MULTILINE,
        )
        self.assertEqual(len(rows), 5)
        for upstream, digest in rows:
            with self.subTest(path=upstream):
                blob = (source / upstream.removeprefix("dm_control/suite/")).read_bytes()
                self.assertEqual(hashlib.sha256(blob).hexdigest(), digest)

    def test_separate_control_ownership_and_atomic_range_rejection(self):
        plant = Walker()
        plant.drive(0)
        fixed = [plant.data.actuator(name).ctrl[0] for name in DRIVEN_JOINTS]
        plant.drive(0.25)
        self.assertEqual(fixed, [plant.data.actuator(name).ctrl[0] for name in DRIVEN_JOINTS])
        self.assertEqual(plant.data.actuator("left_ankle").ctrl[0], 0.25)
        for invalid in (float("nan"), float("inf"), -1.01, 1.01):
            with self.assertRaises(ValueError):
                plant.step(invalid)
            self.assertEqual(plant.data.time, 0)
            self.assertEqual(plant.data.actuator("left_ankle").ctrl[0], 0.25)

    def test_world_force_matches_independent_body_force_with_shear(self):
        plant = Walker()
        for _ in range(40):
            plant.step(0.1)
        forces, counts, other = plant.ground_forces()
        self.assertEqual(other, 0)
        self.assertGreater(max(abs(f[0]) for f in forces.values()), 1e-4)
        mujoco.mj_rnePostConstraint(plant.model, plant.data)
        for side, force in forces.items():
            self.assertGreater(counts[side], 0)
            self.assertGreater(force[2], 0)
            # Each terminal foot body has no directly applied external wrench.
            # cfrc_ext stores the net external wrench in world-aligned axes.
            body_force = plant.data.body(side + "_foot").cfrc_ext[3:]
            np.testing.assert_allclose(force, body_force, atol=1e-9, rtol=1e-10)

    def test_solver_observation_passes_host_codec(self):
        from protocol.observation import encode_observation

        plant = Walker()
        plant.step(0)
        sample = plant.observation("synthetic-g0-test", 1, 9007199254740993)
        frame = encode_observation(sample)
        self.assertEqual(len(frame) - 4, int.from_bytes(frame[:4], "big"))
        self.assertEqual(sample["host_sent_monotonic_ns"], "9007199254740993")


if __name__ == "__main__":
    unittest.main()
