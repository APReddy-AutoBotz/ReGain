import json
import unittest

from .authority import CONFIG, score
from .transfer import TransferWalker, command_pulse, smooth_fraction


class TestAuthority(unittest.TestCase):
    def test_free_pitch_changes_only_external_pitch_moment(self):
        fixed, free = TransferWalker(), TransferWalker(free_pitch=True)
        for plant in (fixed, free):
            plant.data.joint("rootx").qpos[0] = 0.02
            plant.data.joint("rooty").qpos[0] = 0.02
            plant.drive(0.2)
        self.assertNotEqual(fixed.data.joint("rooty").qfrc_applied[0], 0.0)
        self.assertEqual(free.data.joint("rooty").qfrc_applied[0], 0.0)
        self.assertEqual(fixed.data.ctrl.tolist(), free.data.ctrl.tolist())
        self.assertEqual(fixed.data.joint("rootx").qfrc_applied[0], free.data.joint("rootx").qfrc_applied[0])
        self.assertEqual(free.data.joint("rootz").qfrc_applied[0], 0.0)

    def test_command_window_and_reference_endpoints(self):
        self.assertEqual(command_pulse(0, 640, 0.5), 0)
        self.assertEqual(command_pulse(640, 640, 0.5), 0)
        self.assertAlmostEqual(command_pulse(320, 640, 0.5), 0.5)
        self.assertEqual(smooth_fraction(641, 640), 1)
        self.assertEqual(smooth_fraction(0, 640), 0)

    def test_scorer_rejects_relief_from_higher_support_or_aborts(self):
        c = json.loads(CONFIG.read_text())
        c["initial_root_x_velocity_offsets_m_s"] = [0]
        trials = []
        for rep in (1, 2):
            for arm in c["amplitudes"]:
                trials.append(dict(offset_m_s=0, repeat=rep, arm=arm, completed=True, initial_state_sha256="same",
                                   right_peak_resultant_n=92.0 if arm == "high" else 100.0,
                                   weight_n=280.0, peak_abs_support_x_n=2.0, rms_support_x_n=1.0,
                                   peak_abs_support_y_nm=2.0, rms_support_y_nm=1.0, peak_abs_support_z_n=0.0,
                                   peak_abs_pitch_rad=0.02, min_com_z_m=0.75))
        self.assertEqual(score(trials, c)["status"], "PASS")
        self.assertEqual(score(trials[:-1], c)["status"], "FAIL")
        self.assertEqual(score(trials + trials[:1], c)["status"], "FAIL")
        for t in trials:
            if t["arm"] == "high":
                t["rms_support_x_n"] = 3.0
        self.assertEqual(score(trials, c)["status"], "FAIL")
        for t in trials:
            t["rms_support_x_n"] = 1.0
            t["completed"] = t["arm"] != "passive"
        self.assertEqual(score(trials, c)["status"], "FAIL")
