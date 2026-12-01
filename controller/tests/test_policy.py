"""Portable T04/T05 policy checks using the same C++ library as the host runner."""

from copy import deepcopy
import json
from pathlib import Path
import unittest

from controller.core.policy import ARMS, PROFILES, PhaseEstimator, Policy


FIXTURE = json.loads((Path(__file__).resolve().parents[2] /
                      "protocol/fixtures/observation-v1.json").read_bytes())


def observation(left_n=25.0, right_n=85.0):
    sample = deepcopy(FIXTURE)
    for side, normal in (("left", left_n), ("right", right_n)):
        sample[side].update(normal_force_n=normal, resultant_force_n=normal,
                            ground_force_vector_n=[0.0, 0.0, normal], contact=normal > 0,
                            position_rad=0.0, velocity_rad_s=0.0)
    sample.update(torso_pitch_rad=0.0, pitch_rate_rad_s=0.0, com_velocity_xz_m_s=[0.0, 0.0])
    return sample


def worker(arm="C", profile="restricted"):
    return Policy(arm, weight_n=100.0, envelope_fraction=PROFILES[profile], period_s=0.01)


def commands(policy, sample, count=36):
    return [policy.propose(sample).command for _ in range(count)]


class PolicyChecks(unittest.TestCase):
    def test_phase_from_both_initial_stances_and_double_support(self):
        for side, sample in (("right-support", observation(0, 80)), ("left-support", observation(80, 0))):
            with self.subTest(side=side):
                phase = PhaseEstimator(100)
                self.assertEqual(phase.update(sample), "unknown")
                self.assertEqual(phase.update(sample), side)
                self.assertEqual(phase.update(observation()), side)
                self.assertEqual(phase.update(observation()), "double-support")
                self.assertEqual(phase.update(observation(0, 0)), "double-support")
                self.assertEqual(phase.update(observation(0, 0)), "unknown")

    def test_contact_hysteresis_debounce_and_invalid_reset(self):
        phase = PhaseEstimator(100)
        for _ in range(2):
            self.assertEqual(phase.update(observation(4.9, 0)), "unknown")
        self.assertEqual(phase.update(observation(5.0, 0)), "unknown")
        self.assertEqual(phase.update(observation(3.0, 0)), "left-support")
        self.assertEqual(phase.update(observation(2.4, 0)), "left-support")
        self.assertEqual(phase.update(observation(6.0, 0)), "left-support")
        missing = observation()
        missing["valid"] = False
        self.assertEqual(phase.update(missing), "unknown")
        self.assertEqual(phase.update(observation(50, 0)), "unknown")
        self.assertEqual(phase.update(observation(50, 0)), "left-support")

    def test_profiles_right_measurement_and_exposure_history_change_candidate(self):
        sample = observation()
        restricted = commands(worker(), sample)
        nominal = commands(worker(profile="nominal"), sample)
        self.assertLess(restricted[-1], nominal[-1])
        within_cap = commands(worker(), observation(right_n=75))
        self.assertEqual(within_cap[-1], 0)
        # The same instantaneous force can have different accumulated histories.
        brief, prolonged = worker(), worker()
        commands(brief, observation(right_n=79))
        commands(prolonged, observation(right_n=85))
        self.assertLess(prolonged.propose(sample).command, brief.propose(sample).command)
        # Above the envelope, constant excess yields a larger adjustment as dwell grows.
        self.assertLess(restricted[-1], restricted[15])

    def test_right_resultant_and_body_motion_are_observed(self):
        sample = observation(right_n=79)
        shear = deepcopy(sample)
        shear["right"]["ground_force_vector_n"][0] = 60.0
        shear["right"]["resultant_force_n"] = (79.0**2 + 60.0**2)**0.5
        self.assertLess(commands(worker(), shear)[-1], commands(worker(), sample)[-1])
        uncertain = observation()
        uncertain["pitch_rate_rad_s"] = 1.0
        uncertain["com_velocity_xz_m_s"] = [0.5, 0.0]
        self.assertLess(abs(commands(worker(), uncertain)[-1]), abs(commands(worker(), observation())[-1]))
        unavailable = observation(right_n=79)
        unavailable["right"].update(resultant_force_n=None, ground_force_vector_n=None)
        self.assertEqual(commands(worker(), unavailable), commands(worker(), sample))

    def test_input_availability_and_ablation(self):
        lo, hi = observation(right_n=60), observation(right_n=92)
        hi["right"]["position_rad"] = 0.10
        for arm in ("A", "C-ablation", "phase", "passive"):
            with self.subTest(arm=arm):
                self.assertEqual(commands(worker(arm), lo), commands(worker(arm), hi))
        self.assertGreater(commands(worker("B"), hi)[-1], commands(worker("B"), lo)[-1])
        self.assertLess(commands(worker("C"), hi)[-1], commands(worker("C"), lo)[-1])
        self.assertEqual(commands(worker("C-ablation"), lo), commands(worker("C"), lo))
        self.assertEqual(commands(worker("phase"), lo)[-1], -0.18)
        self.assertEqual(commands(worker("passive"), hi)[-1], 0.0)
        # A uses only the virtual left ankle motion for its candidate.
        local = observation()
        local["left"]["position_rad"] = 0.10
        self.assertAlmostEqual(commands(worker("A"), local)[-1], -0.11)

    def test_bounds_rate_rejection_and_reset_reproduce(self):
        for arm in ARMS:
            a, b = worker(arm), worker(arm)
            sample = observation()
            sample["left"]["velocity_rad_s"] = 10.0
            first = commands(a, sample, 40)
            self.assertEqual(first, commands(b, sample, 40))
            invalid = deepcopy(sample)
            invalid["left"]["velocity_rad_s"] = float("nan")
            with self.assertRaises(ValueError):
                a.propose(invalid)
            sample["left"]["velocity_rad_s"] = -10.0
            second = commands(a, sample, 60)
            self.assertEqual(second, commands(b, sample, 60))
            series = [0.0, *first, *second]
            self.assertTrue(all(abs(c) <= 0.5 for c in series))
            self.assertTrue(all(abs(y - x) <= 0.02000000001 for x, y in zip(series, series[1:])))
        with self.assertRaises(ValueError):
            Policy("C", weight_n=100, envelope_fraction=0, period_s=0.01)
        with self.assertRaises(ValueError):
            Policy("bad", weight_n=100, envelope_fraction=0.8)
