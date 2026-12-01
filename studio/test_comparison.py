"""Verify the studio export against the sealed matched and paced native evidence."""

import json
from pathlib import Path
import unittest
from unittest.mock import patch

from studio.comparison import comparison, EvidenceError, _read


class RecordedComparisonTest(unittest.TestCase):
    def test_all_selectors_export_the_scored_grid(self):
        default = comparison()
        self.assertEqual((default["profile"], default["offset"], default["repeat"]), ("restricted", 0, 0))
        sessions = set()
        samples = 0
        all_rules = 0
        for profile in default["profiles"]:
            for offset in default["offsets"]:
                for repeat in default["repeats"]:
                    with self.subTest(profile=profile, offset=offset, repeat=repeat):
                        view = comparison(profile, offset, repeat)
                        self.assertEqual([a["arm"] for a in view["arms"]],
                                         ["A", "B", "C", "C-ablation", "phase", "passive"])
                        self.assertEqual(len({a["initial_state_sha256"] for a in view["arms"]}), 1)
                        self.assertEqual(view["summary"]["recorded_repeat"], repeat + 1)
                        pairs = view["summary"]["selected_comparisons"]
                        self.assertEqual([p["baseline"] for p in pairs], ["A", "B", "C-ablation", "phase"])
                        all_rules += sum(p["across_metric_improvement"] for p in pairs)
                        window_start, window_end = view["summary"]["window_s"]
                        common_times = [p["t"] for p in view["arms"][0]["samples"]]
                        for arm in view["arms"]:
                            series, metrics = arm["samples"], arm["metrics"]
                            self.assertNotIn(arm["session_id"], sessions)
                            sessions.add(arm["session_id"])
                            self.assertEqual([p["t"] for p in series], common_times)
                            self.assertEqual((common_times[0], common_times[-1]), (0, 2.6))
                            window = [p["right"] for p in series if window_start <= p["t"] <= window_end]
                            self.assertEqual(len(window), metrics["window_samples"])
                            self.assertEqual(max(window), metrics["right_peak_normal_n"])
                            self.assertEqual(max(abs(p["command"]) for p in series), metrics["peak_abs_command"])
                            self.assertEqual(metrics["physics_steps"], 4 * metrics["approved"])
                            self.assertEqual(len(series), metrics["physics_steps"] + 1)
                            samples += len(series)
        self.assertEqual((len(sessions), samples, all_rules), (120, 124920, 40))
        self.assertEqual(default["summary"]["scored_steps"], samples - len(sessions))

    def test_frozen_scientific_outcomes_and_timing_denominators(self):
        view = comparison()
        json.dumps(view, allow_nan=False)
        self.assertEqual(view["summary"]["total_comparisons"], 80)
        for pair in view["summary"]["selected_comparisons"]:
            if pair["baseline"] in ("A", "C-ablation"):
                self.assertFalse(pair["rules"]["support"])
                self.assertLess(pair["c_minus_baseline"]["right_peak_resultant_n"], 0)
                self.assertGreater(pair["c_minus_baseline"]["peak_abs_support_x_n"], 0)
        timing = view["timing"]
        self.assertEqual((timing["status"], timing["period_ms"]), ("FAIL", 10))
        for group, count in (("idle", 724), ("loaded", 525)):
            pool = timing[group]
            self.assertEqual(pool["scheduled"], 780)
            self.assertEqual(pool["on_time"], count)
            self.assertEqual(pool["scheduled"] - count, pool["slots_without_on_time_completion"])
            self.assertEqual(pool["attempted"] + pool["skipped"], pool["scheduled"])
        self.assertIn(view["provenance"]["sources"]["physics"], view["provenance"]["source_sha256"])

    def test_schema_rejects_outside_grid_and_detects_integrity_failure(self):
        for selectors in (("other", 0, 0), ("restricted", .0251, 0), ("restricted", float("nan"), 0),
                          ("restricted", 0, 2), ("restricted", 0, False)):
            with self.subTest(selectors=selectors), self.assertRaises(ValueError):
                comparison(*selectors)
        with patch.object(Path, "read_bytes", return_value=b"changed"):
            with self.assertRaisesRegex(EvidenceError, "digest mismatch"):
                _read(Path("manifest.json"), "0" * 64)


if __name__ == "__main__":
    unittest.main()
