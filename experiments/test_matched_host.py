import copy
import io
import json
import unittest

import numpy as np

from experiments import authority
from experiments.matched_host import DELTAS, MATRIX, paired_results, prepare, shape_config, trial


class MatchedStudyTests(unittest.TestCase):
    def setUp(self):
        self.matrix = {
            "right_normal_envelope_fraction": {"nominal": 1.0},
            "root_x_velocity_offsets_m_s": [0.0], "repeats": 2,
            "arms": ["A", "C"], "comparison_baselines": ["A"],
            "peak_effect_fraction_weight": 0.02, "max_abs_command": 0.5,
            "slew_limit_per_s": 2.0, "repeat_tolerance_si": 1e-8,
        }
        self.trials = []
        for repeat in (1, 2):
            for arm in self.matrix["arms"]:
                trial = {key: 0.0 for key in DELTAS}
                trial.update(profile="nominal", offset_m_s=0.0, repeat=repeat, arm=arm, completed=True,
                             termination="completed", initial_state_sha256="same", weight_n=280.0,
                             samples=1041, attempted=260, approved=260, peak_abs_command=0.2,
                             right_peak_resultant_n=200.0 if arm == "C" else 210.0)
                self.trials.append(trial)

    def test_peak_relief_cannot_override_longer_exposure_or_higher_support(self):
        self.assertTrue(paired_results(self.trials, self.matrix, 0.0025)["paired_comparisons"][0]["across_metric_improvement"])
        for key, change in (("normal_excess_duration_s", 0.01), ("normal_excess_integral_n_s", 0.4),
                            ("peak_abs_support_x_n", 0.1), ("min_com_z_m", -0.04), ("peak_slew_per_s", 3.0)):
            with self.subTest(key=key):
                trials = copy.deepcopy(self.trials)
                trials[1][key] += change
                result = paired_results(trials, self.matrix, 0.0025)
                self.assertFalse(result["paired_comparisons"][0]["across_metric_improvement"])
                self.assertFalse(result["repeatable_metrics"])

    def test_abort_or_unmatched_state_cannot_score_a_benefit(self):
        for field, value in (("completed", False), ("initial_state_sha256", "different")):
            with self.subTest(field=field):
                trials = copy.deepcopy(self.trials)
                trials[1][field] = value
                result = paired_results(trials, self.matrix, 0.0025)
                self.assertFalse(result["paired_comparisons"][0]["eligible"])
                if field == "initial_state_sha256":
                    self.assertFalse(result["matched_initial_states"])

    def test_missing_or_duplicate_trial_is_detected(self):
        for incomplete in (self.trials[:-1], self.trials + self.trials[:1]):
            with self.assertRaises(ValueError):
                paired_results(incomplete, self.matrix, 0.0025)

    def test_gated_conditioning_and_single_development_passive(self):
        matrix = json.loads(MATRIX.read_bytes())
        config = shape_config(matrix)
        offset = 0.007  # Held out from the frozen matrix. Wiring check only.
        log = io.StringIO()
        state, failed = prepare(config, matrix, offset, "development-setup", log)
        reference, ref_failed = authority.condition(config, offset)
        self.assertIsNone(failed)
        self.assertIsNone(ref_failed)
        np.testing.assert_array_equal(state, reference)
        self.assertEqual(len(log.getvalue().splitlines()), 400)
        identity = dict(offset_m_s=offset, repeat=1, profile="restricted", arm="passive",
                        session_id="development-passive")
        log = io.StringIO()
        rows, summary = trial(state, None, config, matrix, identity, log)
        self.assertTrue(summary["completed"], summary["termination"])
        self.assertEqual(len(rows), 1041)
        self.assertEqual(summary["approved"], 260)
        for line in log.getvalue().splitlines():
            decision = json.loads(line)
            self.assertEqual(decision["status"], "APPROVED")
            self.assertEqual(decision["approved_command"], 0.0)
            self.assertEqual(decision["last_step"] - decision["first_step"] + 1, 4)
