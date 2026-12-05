"""Local constitutive checks before the host feasibility matrix."""
import math
import unittest

from sim.knee import KneeWalker, StanceBrake


class KneeTest(unittest.TestCase):
    def test_holds_at_rest_yields_and_unloads(self):
        brake = StanceBrake(15.0, 0.0)
        for _ in range(20):
            brake.move(-0.005)
            self.assertEqual(brake.torque, 7.5)
            self.assertEqual(brake.slip_rad, 0)
        brake.move(-0.025)
        self.assertEqual(brake.torque, 15)
        self.assertAlmostEqual(brake.slip_rad, 0.015)
        brake.move(-0.02)
        self.assertAlmostEqual(brake.torque, 7.5)
        brake.move(0)
        self.assertEqual(brake.torque, 0)

    def test_motor_lag_and_disconnection(self):
        p = KneeWalker()
        self.assertEqual([axis[0] for axis in p._posture_axes],
                         ["right_hip", "right_knee", "right_ankle", "left_hip"])
        posture = {j: 0.0 for j in ("left_hip", "right_hip", "right_knee", "right_ankle")}
        posture["left_knee"] = -1.0
        p.drive(0, posture)
        self.assertAlmostEqual(p.motor_nm, -40 * (1 - math.exp(-0.25)))
        p.disconnect()
        p.drive(0, posture)
        self.assertEqual(p.motor_input[0], 0)
        self.assertEqual(p.knee.qfrc_applied[0], 0)


if __name__ == "__main__":
    unittest.main()
