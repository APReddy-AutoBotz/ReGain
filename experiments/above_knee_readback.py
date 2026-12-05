"""Recompute the predeclared feasibility endpoints from the retained substeps."""
import argparse
import csv
import gzip
import itertools
import json
import math
from pathlib import Path

import numpy as np

from experiments.above_knee_feasibility import DIRECTIONS, DRIVERS, FULL_ARMS, save_json

EPS = 1e-8
FIELDS = ("scale", "direction", "fault_cycle", "profile", "offset_m_s", "arm")
NOMINAL_BRAKE = "K3-1.0-0"


def key(row):
    return tuple(row[k] for k in FIELDS)


def write_csv(path, rows):
    with path.open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def columns(group):
    raw = list(group)
    return {k: np.array([float(r[k]) for r in raw]) for k in raw[0] if k not in ("session_id", "finite_state")}


def check_completion(s, x, weight):
    source, target = s["direction"].split("-to-")
    dwell = slice(-80 * s["scale"], None)
    total = (x["left_fz_n"] + x["right_fz_n"])[dwell]
    valid = all(np.all(np.isfinite(v)) for v in x.values())
    intact = (valid and not np.any(x["other_contacts"]) and not np.any(x["solver_warnings"])
              and np.min(x["com_z_m"]) >= 0.55 and np.max(abs(x["torso_pitch_rad"])) <= 0.60)
    completed = (intact and s["steps"] == 1040 * s["scale"] and x[source+"_fz_n"][0] >= 0.70 * weight
                 and np.min(x[target+"_fz_n"][dwell]) >= 0.70 * weight and np.min(total) >= 0.85 * weight
                 and np.max(abs(x["torso_pitch_rad"][dwell])) <= 0.10
                 and np.max(abs(x["torso_pitch_rate_rad_s"][dwell])) <= 0.20)
    assert bool(completed) == s["completed"], s["session_id"]


def measure(s, x, ref, manifest):
    dt = 0.0025 / s["scale"]
    onset = (s["fault_cycle"] - 1) * 4 * s["scale"]
    post = slice(onset + 1, None)
    end = len(x["step"])
    common = min(end, len(ref["step"]))
    pair = slice(onset + 1, common)
    assert np.array_equal(x["step"], np.arange(end)) and end == s["steps"] + 1
    check_completion(s, x, manifest["weight_n"])
    assert end > onset + 1 and common > onset + 1, "no measurable post-fault window"
    arm = s["arm"]
    if arm not in ("K0", "K1", "K0-G3-replay"):
        for field in ("knee_rad", "knee_motor_nm", "left_ctrl", "left_resultant_n", "right_resultant_n"):
            np.testing.assert_array_equal(x[field][:onset+1], ref[field][:onset+1])
        assert np.all(x["knee_motor_nm"][post] == 0)
    if arm.startswith("K3"):
        _, factor, delay = arm.split("-")
        start = onset + round(int(delay) * 0.001 / dt)
        assert np.max(x["knee_brake_nm"][:start + 1]) == 0
        assert x["knee_brake_nm"].max() <= float(factor) * 17.73592314979192 + EPS
    else:
        assert np.max(np.abs(x["knee_brake_nm"])) == 0
    assert np.min(x["knee_brake_nm"]) >= 0
    assert np.max(np.abs(x["left_ctrl"])) <= 0.5 and np.max(np.abs(np.diff(x["left_ctrl"]))) <= 0.02 + EPS
    q = x["knee_rad"][post]
    result = dict(completed=s["completed"], post_s=(end - onset - 1) * dt,
                  additional_flexion_deg=max(0.0, math.degrees(max(ref["knee_rad"][pair] - x["knee_rad"][pair]))),
                  peak_flexion_deg_s=math.degrees(max(0.0, -min(x["knee_rad_s"][post]))),
                  flexion_limit=bool(min(q) <= math.radians(-150) + EPS),
                  extension_limit=bool(max(q) >= -EPS),
                  peak_brake_nm=max(x["knee_brake_nm"][post]),
                  slip_s=np.count_nonzero(x["slip_rad"][post] > 1e-12) * dt)
    for side in ("right", "left"):
        force = x[side + "_resultant_n"]
        result[side + "_peak_n"] = max(force[post])
        result[side + "_peak_rate_n_s"] = max(0.0, max(np.diff(force[onset:])) / dt)
        result[side + "_impulse_ns"] = sum(force[post]) * dt
    result["paired_right_peak_delta_n"] = max(x["right_resultant_n"][pair]) - max(ref["right_resultant_n"][pair])
    support = x["support_x_n"][post]
    result.update(support_peak_n=max(abs(support)), support_rms_n=np.sqrt(np.mean(support**2)),
                  support_impulse_ns=sum(abs(support)) * dt, pitch_peak_rad=max(abs(x["torso_pitch_rad"][post])),
                  pitch_rate_peak_rad_s=max(abs(x["torso_pitch_rate_rad_s"][post])))
    for j in DRIVERS:
        torque = x[j + "_nm"][post]
        work = torque * np.diff(x[j + "_rad"][onset:])
        result[j + "_peak_nm"] = max(abs(torque))
        result[j + "_saturation_s"] = np.count_nonzero(abs(torque) >= manifest["driver_capacity_nm"][j] - EPS) * dt
        result[j + "_work_j"] = sum(work)
        result[j + "_abs_work_j"] = sum(abs(work))
    env = (1.0 if s["profile"] == "nominal" else 0.8) * manifest["weight_n"]
    excess = np.maximum(0, x["right_fz_n"][160*s["scale"]:480*s["scale"]+1] - env)
    result.update(envelope_peak_excess_n=max(excess, default=0), envelope_excess_s=np.count_nonzero(excess) * dt,
                  envelope_excess_ns=sum(excess)*dt)
    return {k: v.item() if isinstance(v, np.generic) else v for k, v in result.items()}


def pct_change(a, b):
    if abs(a) <= EPS:
        return 0.0 if abs(b) <= EPS else None
    return 100 * abs(b - a) / abs(a)


def score(rows, weight, loaded):
    b = {key(r): r for r in rows}
    cells = []
    for r in rows:
        if r["arm"] != "K1":
            continue
        k = key(r)[:-1]
        k2 = b[*k, "K2"]
        k3 = b[*k, NOMINAL_BRAKE]
        row = {f: r[f] for f in FIELDS[:-1]}
        row.update(active_complete=r["completed"], k2_add_deg=k2["additional_flexion_deg"],
                   k2_delta_n=k2["paired_right_peak_delta_n"], brake_complete=k3["completed"],
                   brake_add_deg=k3["additional_flexion_deg"],
                   half_flexion=k3["additional_flexion_deg"] <= 0.5*k2["additional_flexion_deg"] + EPS)
        for ms in ((0, 50) if r["scale"] == 1 else (0,)):
            brake = b[*k, f"K3-1.0-{ms}"]
            delta = pct_change(r["support_impulse_ns"], brake["support_impulse_ns"])
            row[f"support_change_pct_{ms}"] = delta
            row[f"support_ok_{ms}"] = delta is not None and delta <= 25 + EPS
            row[f"saturation_ok_{ms}"] = all(brake[j+"_saturation_s"] <= r[j+"_saturation_s"] + EPS for j in DRIVERS)
        cells.append(row)
    primary = [c for c in cells if c["scale"] == 1]
    findings = []
    for d in DIRECTIONS:
        for profile in ("nominal", "restricted"):
            g = [c for c in primary if c["direction"] == d and c["profile"] == profile and c["fault_cycle"] == loaded]
            assert len(g) == 5
            findings.append(dict(direction=d, profile=profile, flexion=all(c["k2_add_deg"] >= 15 for c in g),
                                 increased=all(c["k2_delta_n"] >= .05*weight for c in g),
                                 decreased=all(c["k2_delta_n"] <= -.05*weight for c in g)))
    outcome = any(any(all(f[p] for f in findings if f["direction"] == d) for p in ("flexion", "increased", "decreased"))
                  for d in DIRECTIONS)
    metric_names = list(rows[0])[list(rows[0]).index("completed"):]
    changes = []
    for fine in (r for r in rows if r["scale"] == 2):
        coarse = b[1, *key(fine)[1:]]
        relevant = {"K1": {"completed", "support_impulse_ns"}, "K2": {"additional_flexion_deg", "paired_right_peak_delta_n"},
                    NOMINAL_BRAKE: {"completed", "additional_flexion_deg", "support_impulse_ns"}}[fine["arm"]].copy()
        if fine["arm"] != "K2":
            relevant.update(j + "_saturation_s" for j in DRIVERS)
        for name in metric_names:
            a, z = coarse[name], fine[name]
            pct = pct_change(float(a), float(z))
            changes.append(dict(**{f: fine[f] for f in FIELDS[1:]}, metric=name, coarse=a, fine=z,
                                fine_minus_coarse=float(z)-float(a), absolute_change=abs(float(z)-float(a)),
                                change_pct="unbounded" if pct is None else pct, go_relevant=name in relevant,
                                within_10_pct=pct is not None and pct <= 10 + EPS))
    flips = []
    for c in (c for c in cells if c["scale"] == 2):
        coarse = next(r for r in primary if all(r[k] == c[k] for k in FIELDS[1:-1]))
        predicates = lambda r: (r["k2_add_deg"] >= 15, r["k2_delta_n"] >= 0.05*weight,
                                r["k2_delta_n"] <= -0.05*weight, r["half_flexion"], r["support_ok_0"], r["saturation_ok_0"])
        for name, a, z in zip(("K2 flexion", "K2 right peak increase", "K2 right peak decrease", "half flexion",
                                "support", "saturation"), predicates(coarse), predicates(c)):
            if a != z:
                flips.append(dict(direction=c["direction"], profile=c["profile"], fault_cycle=c["fault_cycle"],
                                  predicate=name, coarse=bool(a), fine=bool(z)))
    checks = [all(c["active_complete"] for c in primary), outcome,
              all(c["brake_complete"] and c["half_flexion"] for c in primary),
              all(c[f"support_ok_{ms}"] and c[f"saturation_ok_{ms}"] for c in primary for ms in (0, 50)),
              all(c["within_10_pct"] for c in changes if c["go_relevant"]) and not flips]
    return dict(decision="GO" if all(checks) else "NO-GO", checks=list(map(bool, checks)), loaded_fault=findings,
                threshold_flips=flips, cells=cells), changes


def read(matrix, out):
    manifest = json.loads((matrix / "manifest.json").read_bytes())
    sessions = {s["session_id"]: s for s in map(json.loads, (matrix / "sessions.jsonl").read_text().splitlines())}
    rows = []
    for path in sorted(matrix.glob("steps-*.csv.gz")):
        with gzip.open(path, "rt", newline="") as f:
            grouped = itertools.groupby(csv.DictReader(f), key=lambda r: r["session_id"])
            cell = {}
            for sid, group in grouped:
                s = sessions[sid]
                assert s["trace"] == path.name
                cell[s["arm"]] = (s, columns(group))
                if len(cell) < (9 if s["scale"] == 1 else 3):
                    continue
                ref = cell["K1"][1]
                for ident, x in cell.values():
                    assert key(ident)[:-1] == key(s)[:-1]
                    if ident["arm"] != "K0":
                        assert ident["initial_state"] == cell["K1"][0]["initial_state"]
                        assert ident["initial_motor_nm"] == cell["K1"][0]["initial_motor_nm"]
                    rates = measure(ident, x, ref, manifest)
                    rows.append(dict(**{k: ident[k] for k in FIELDS}, session_id=ident["session_id"],
                                     termination=ident["termination"], **rates))
                cell = {}
            assert not cell
    assert len({key(r) for r in rows}) == len(sessions) == len(rows) == 384
    assert {r["arm"] for r in rows} == set(FULL_ARMS)
    result, changes = score(rows, manifest["weight_n"], 83)
    out.mkdir(parents=True, exist_ok=False)
    write_csv(out / "per-run.csv", rows)
    write_csv(out / "half-step.csv", changes)
    save_json(out / "decision.json", result)
    print(result["decision"], result["checks"], len(rows), "runs", len(changes), "half-step endpoints")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("matrix", type=Path)
    ap.add_argument("new_output", type=Path)
    args = ap.parse_args()
    read(args.matrix, args.new_output)
