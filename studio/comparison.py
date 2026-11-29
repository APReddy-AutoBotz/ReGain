"""Read the sealed G3 measurements for aligned playback and export in the workbench."""

import csv
from copy import deepcopy
from functools import cache
import gzip
import hashlib
import io
import json
from math import isfinite
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = Path("evidence/g3/20261129-native")

# The measurement manifests seal the raw matched records and six paced trial results.
# The post-run audits, timing summary and individual slot streams have independent pins.
PINS = {
    "matched/manifest.json": "281c23058cf3bf9a46b9bbd061e4411bb41210d70c55e56d731b0dc5d39dacef",
    "matched/audit.json": "e40313309437095ffead19613b28353bbcbffd5c2dba33744b856162f6ecea1b",
    "matched/physics-readback.json": "2311faec578c7774c054f06f6947f578d24678d6bfa411f753d1caf977888652",
    "paced/manifest.json": "46225d6c93342d70616c3cfaab782bd89dbf693ebb63db37606f0f23b9001c88",
    "paced/summary.json": "abf821bea61c55a1bf604a8cf5861c0323304fe902fb9d29bd489ac42bf594cc",
    "paced/audit.json": "84e46af31beeaae868306205b6efc936f02d689fcf714185cd1c9671cf033c96",
    "target.json": "4e53374f811af037620ef527b7744f30f978deb9f34d9e03b624140ee399647e",
    "paced/trial-01/slots.jsonl.gz": "2f5c95a37df2bf8c9cdb1f9390527a1c7007e8e1233e9784fc027f8b47ebe6e8",
    "paced/trial-02/slots.jsonl.gz": "0513e09b61097d70a178ba06b010dc43fa56a40936796551af824179aa350262",
    "paced/trial-03/slots.jsonl.gz": "71375335d973a2be4fe31d032c3323527c99bd0a2eb46d6c3d4c9d636e66fe7c",
    "paced/trial-04/slots.jsonl.gz": "b2e2a2165d432aa2c476bffe0e237877327d431124b89be173fb744a04370298",
    "paced/trial-05/slots.jsonl.gz": "2b72fdde93f0ee47b942c26048a05daa84d5e3f7e2167da7940bea15217cb80a",
    "paced/trial-06/slots.jsonl.gz": "602018f6299b64becf53a78996f8e0d4e820a5fd7521b51846e4d9c0550b120e",
}

METRICS = (
    "completed", "termination", "failure", "samples", "window_samples", "physics_steps",
    "approved", "attempted", "weight_n", "envelope_n", "right_peak_resultant_n",
    "right_peak_normal_n", "normal_excess_peak_n", "normal_excess_duration_s",
    "normal_excess_integral_n_s", "peak_abs_support_x_n", "rms_support_x_n",
    "peak_abs_support_z_n", "rms_support_z_n", "peak_abs_support_y_nm", "rms_support_y_nm",
    "peak_abs_pitch_rad", "peak_abs_pitch_rate_rad_s", "min_com_z_m", "peak_abs_command",
    "peak_slew_per_s", "command_total_variation", "at_study_bound_updates", "saturated_samples",
)


class EvidenceError(RuntimeError):
    """The recorded study cannot be presented with its verified provenance."""


def _check(condition, message):
    if not condition:
        raise EvidenceError(message)


def _read(path, expected):
    data = path.read_bytes()
    _check(hashlib.sha256(data).hexdigest() == expected, f"Evidence digest mismatch for {path.name}")
    return data


def _samples(physics, trials, conditioners):
    scored = {trial["session_id"]: [] for trial in trials}
    conditioning_counts = {trial["session_id"]: 0 for trial in conditioners}
    with gzip.open(io.BytesIO(physics), "rt", encoding="utf-8", newline="") as stream:
        rows = csv.reader(stream)
        header = next(rows)
        stage, session, step, t, left, right, command = map(
            header.index, ("stage", "session_id", "step", "transfer_time_s", "left_fz_n", "right_fz_n", "left_ctrl")
        )
        for row in rows:
            sid = row[session]
            if row[stage] == "conditioning" and sid in conditioning_counts:
                conditioning_counts[sid] += 1
                continue
            _check(row[stage] == "scored" and sid in scored, "Unknown physics record")
            samples = scored[sid]
            _check(int(row[step]) == len(samples), f"Missing or unordered sample for {sid}")
            samples.append((float(row[t]), float(row[left]), float(row[right]), float(row[command])))
    for trial in trials:
        _check(len(scored[trial["session_id"]]) == trial["samples"] == 1 + trial["physics_steps"],
               "Scored physics count differs from recorded outcome")
    for trial in conditioners:
        _check(conditioning_counts[trial["session_id"]] == trial["samples"], "Conditioning count differs")
    return scored


def _load_timing(root, pins, manifest):
    prefix = root / EVIDENCE
    config_file = "experiments/paced-v1.json"
    config = json.loads(_read(root / config_file, manifest["working_sha256"][config_file]))
    summary = json.loads(_read(prefix / "paced/summary.json", pins["paced/summary.json"]))
    audit = json.loads(_read(prefix / "paced/audit.json", pins["paced/audit.json"]))
    _check(audit["status"] == "PASS" and len(manifest["trials"]) == len(config["chronological_load"]),
           "Incomplete paced evidence")
    timing = {"status": summary["all_scheduled_deadlines_met"], "period_ms": config["period_ns"] / 1e6,
              "arm": config["arm"], "envelope_fraction": config["envelope_fraction"],
              "offset_m_s": config["root_x_velocity_offset_m_s"], "host_clock": manifest["host_clock"],
              "guest_clock": manifest["guest_clock"], "trials": len(manifest["trials"])}
    for index, trial in enumerate(manifest["trials"], 1):
        folder = f"paced/trial-{index:02}"
        result_file = f"{folder}/result.json"
        pins[result_file] = trial["result_sha256"]
        result = json.loads(_read(prefix / result_file, pins[result_file]))
        rows_file = f"{folder}/slots.jsonl.gz"
        with gzip.open(io.BytesIO(_read(prefix / rows_file, pins[rows_file])), "rb") as stream:
            slots = sum(1 for _ in stream)
        _check(trial["index"] == result["trial"] == index and
               trial["load"] == result["loaded"] == config["chronological_load"][index-1] and
               slots == result["scheduled"] == config["slots_per_trial"], "Paced trial coverage differs")
    for condition, pool in summary["per_condition"].items():
        counts = audit["counts"][condition]
        for name in ("scheduled", "attempted", "physics_steps", "skipped", "soft_misses", "approval_misses"):
            _check(pool[name] == counts[name], f"Paced {condition} {name} differs from audit")
        timing[condition] = {**pool, "on_time": counts["on_time"]}
    return timing


@cache
def _load(root):
    directory = root / EVIDENCE
    pins = dict(PINS)
    def document(name):
        return json.loads(_read(directory / name, pins[name]))

    manifest = document("matched/manifest.json")
    paced = document("paced/manifest.json")
    audit = document("matched/audit.json")
    readback = document("matched/physics-readback.json")
    target = document("target.json")
    _check(audit["audit"] == readback["status"] == "PASS" and manifest["ended_utc"] and
           manifest["git_sha"] == paced["git_head"] and
           manifest["native_elf_sha256"] == target["qnx_dgst_sha256"], "G3 provenance differs")
    pins.update({f"matched/{name}": value for name, value in manifest["artifact_sha256"].items()})
    results = document("matched/results.json")
    for raw in ("matched/states.jsonl.gz", "matched/requests.jsonl.gz"):
        _read(directory / raw, pins[raw])
    trials = results["trials"]
    setup = results["conditioning"]
    physics = "matched/physics.csv.gz"
    samples = _samples(_read(directory / physics, pins[physics]), trials, setup)
    matrix = manifest["matrix"]
    arms = matrix["arms"]
    profiles = list(matrix["right_normal_envelope_fraction"])
    offsets = matrix["root_x_velocity_offsets_m_s"]
    repeats = list(range(matrix["repeats"]))
    index = {(r["profile"], r["offset_m_s"], r["repeat"] - 1, r["arm"]): r for r in trials}
    expected = {(p, x, i, a) for p in profiles for x in offsets for i in repeats for a in arms}
    _check(set(index) == expected and len(index) == len(trials), "Missing or duplicate matched trajectory")
    checked = audit["reconciled"]
    for rows, label in ((trials, "scored"), (setup, "conditioning")):
        totals = checked[label]
        _check(len(rows) == totals["sessions"] and all(sum(r[k] for r in rows) == totals[k]
               for k in ("attempted", "approved", "physics_steps")), f"{label} totals differ from audit")
    _check(sum(r["physics_steps"] for r in trials+setup) == readback["checked"]["substeps"] and
           sum(r["approved"] for r in trials+setup) == readback["checked"]["native_approvals"],
           "Full physics readback differs")
    comparisons = results["paired_comparisons"]
    total = len(comparisons)
    met = sum(pair["across_metric_improvement"] for pair in comparisons)
    _check(sum(group["all_rules"] for group in audit["comparison_summary"].values()) == met and
           total == len(profiles) * len(offsets) * len(repeats) * len(matrix["comparison_baselines"]),
           "Incomplete baseline comparisons")
    protocol_name = "experiments/authority-v1.json"
    protocol = json.loads(_read(root / protocol_name, manifest["input_sha256"][protocol_name]))
    timing = _load_timing(root, pins, paced)
    summary = {
        "all_rules_met": met, "total_comparisons": total, "completed_scored": audit["completed_scored"],
        "scored_approvals": checked["scored"]["approved"], "scored_steps": checked["scored"]["physics_steps"],
        "weight_n": manifest["model_weight_n"],
        "window_s": [i * manifest["physics_step_s"] for i in protocol["window_steps_inclusive"]],
        "conclusion": (f"C met every criterion in {met} of {total} matched comparisons. It passed against "
                       "B and phase in both profiles. Peak horizontal support increased against A and "
                       "C-ablation, and nominal peak force reductions also fell below the frozen threshold."),
        "by_baseline": audit["comparison_summary"], "passive_reference": audit["passive_reference"],
    }
    sources = {k: (EVIDENCE / v).as_posix() for k, v in {
        "matched_manifest": "matched/manifest.json", "physics": physics, "requests": "matched/requests.jsonl.gz",
        "results": "matched/results.json", "matched_audit": "matched/audit.json",
        "readback": "matched/physics-readback.json", "paced_manifest": "paced/manifest.json",
        "paced_summary": "paced/summary.json", "paced_audit": "paced/audit.json", "target": "target.json",
    }.items()}
    digests = {(EVIDENCE / k).as_posix(): v for k, v in pins.items()}
    digests[protocol_name] = manifest["input_sha256"][protocol_name]
    digests["experiments/paced-v1.json"] = paced["working_sha256"]["experiments/paced-v1.json"]
    provenance = {"mode": "Recorded native QNX lockstep", "git_sha": manifest["git_sha"],
                  "native_elf_sha256": manifest["native_elf_sha256"],
                  "paced_elf_sha256": paced["working_sha256"]["build/qnx/regain-loop-paced"],
                  "test_ids": manifest["test_ids"] + ["T09"], "sources": sources, "source_sha256": digests,
                  "sample_fields": {"t": "Transfer time (s)", "left": "Left ground normal force (N)",
                                    "right": "Right ground normal force (N)", "command": "Applied left control (1)"},
                  "environment": manifest["environment"], "guest": target["guest"],
                  "physics_step_s": manifest["physics_step_s"], "control_period_s": manifest["control_period_s"]}
    return (profiles, offsets, repeats, arms, index, samples, comparisons, summary, timing, provenance)


def comparison(profile="restricted", offset=0, repeat=0):
    """Return all six arms at a velocity offset (m/s) and zero-based repeat selector."""
    if not isinstance(profile, str) or type(offset) not in (int, float) or not isfinite(offset) or type(repeat) is not int:
        raise ValueError("Expected a profile, a finite velocity offset and an integer repeat index")
    profiles, offsets, repeats, names, index, samples, pairs, summary, timing, provenance = _load(ROOT)
    if profile not in profiles or offset not in offsets or repeat not in repeats:
        raise ValueError("Unknown profile, velocity offset or repeat index")
    selected = []
    for name in names:
        trial = index[profile, offset, repeat, name]
        selected.append({
            "arm": name, "session_id": trial["session_id"], "conditioning_id": trial["conditioning_id"],
            "initial_state_sha256": trial["initial_state_sha256"],
            "samples": [{"t": t, "left": left, "right": right, "command": u}
                        for t, left, right, u in samples[trial["session_id"]]],
            "metrics": {key: trial[key] for key in METRICS},
        })
    selected_pairs = [p for p in pairs if (p["profile"], p["offset_m_s"], p["repeat"]) == (profile, offset, repeat+1)]
    return {"profile": profile, "offset": float(offset), "repeat": repeat, "profiles": list(profiles),
            "offsets": list(offsets), "repeats": list(repeats), "arms": selected,
            "summary": {**deepcopy(summary), "selected_comparisons": deepcopy(selected_pairs),
                        "envelope_n": selected[0]["metrics"]["envelope_n"], "recorded_repeat": repeat+1},
            "timing": deepcopy(timing), "provenance": deepcopy(provenance)}
