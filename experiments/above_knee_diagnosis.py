"""Post-gate host diagnostics. Reuse v1.0 mechanics and keep all observations unscored."""
import argparse
import json
import math
from pathlib import Path
import subprocess

import numpy as np

from experiments import matched_host
from experiments.above_knee_feasibility import CAL, ROOT, condition, save_json, trial
from experiments.above_knee_readback import columns, measure
from sim.knee import StanceBrake


def elastic_cycle(capacity, step_s):
    # Prescribe the same 40 ms loading and 40 ms return below the slip threshold.
    n = round(0.040 / step_s)
    angles = np.r_[np.linspace(0, -0.005, n+1), np.linspace(-0.005, 0, n+1)[1:]]
    brake = StanceBrake(capacity, angles[0])
    held_work = average_work = 0.0
    for old_q, q in zip(angles, angles[1:]):
        old_torque = brake.torque
        brake.move(q)
        assert brake.slip_rad == 0
        held_work += old_torque * (q - old_q)
        average_work += 0.5 * (old_torque + brake.torque) * (q - old_q)
    assert brake.torque == 0 and abs(average_work) < 1e-12
    return dict(step_ms=step_s*1000, v1_work_on_joint_j=held_work, exact_elastic_path_work_j=average_work)


def run():
    matrix = json.loads(matched_host.MATRIX.read_bytes())
    cfg = dict(matched_host.shape_config(matrix), right_normal_capacity_fraction_weight=1.0)
    capacity = json.loads(CAL.read_bytes())["capacities_nm"][1]
    manifest = json.loads((CAL.parent/"matrix/manifest.json").read_bytes())
    result = dict(mode="host-only, post hoc, zero offset, nominal envelope, immediate brake",
                  source_head=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                  elastic_cycle=[elastic_cycle(capacity, dt) for dt in (0.0025, 0.00125, 0.000625)],
                  quarter_step=[])
    for direction, cycle in (("right-to-left", 83), ("left-to-right", 41)):
        scale = 4
        setup = condition(False, scale, direction, 0.0, cfg)
        for arm, factor in (("K1", 0), ("K2", 0), ("K3-1.0-0", 1), ("K3-1.5-0", 1.5)):
            ident = dict(session_id=f"diag-{len(result['quarter_step'])+1}", direction=direction,
                         fault_cycle=cycle, scale=scale, arm=arm, offset_m_s=0.0, profile="nominal")
            raw, session = trial(arm, scale, ident, setup, cfg, matrix, capacity, factor, 0)
            x = columns(raw)
            if arm == "K1":
                ref = x
            metrics = measure(session, x, ref, manifest)
            t = (cycle - 1) * 4 * scale
            dq = np.diff(x["knee_rad"][t:])
            motor_work = dq * x["knee_motor_nm"][t+1:]
            brake_work = dq * x["knee_brake_nm"][t+1:]
            result["quarter_step"].append(dict(**session, **{k:metrics[k] for k in
                ("additional_flexion_deg", "paired_right_peak_delta_n", "support_impulse_ns", "slip_s",
                 "peak_brake_nm", "right_ankle_saturation_s")}, knee_at_loss_deg=math.degrees(x["knee_rad"][t]),
                final_knee_deg=math.degrees(x["knee_rad"][-1]), motor_net_work_j=float(motor_work.sum()),
                motor_positive_work_j=float(motor_work.clip(min=0).sum()), brake_net_work_j=float(brake_work.sum())))
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("new_output", type=Path)
    args = ap.parse_args()
    if args.new_output.exists():
        ap.error("output already exists")
    result = run()
    args.new_output.parent.mkdir(parents=True, exist_ok=True)
    save_json(args.new_output, result)
    print(json.dumps(result, indent=2))
