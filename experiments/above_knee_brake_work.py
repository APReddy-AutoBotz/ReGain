"""Host diagnostic of the work done by the existing unilateral brake in a physics step."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

import mujoco
import numpy as np

from experiments import above_knee_feasibility as runner
from experiments.above_knee_readback import columns, measure
from sim.g0_probe import integration_state
from sim.knee import KneeWalker


def mean_brake_torque(brake, start, end):
    """Average the piecewise-linear torque along the step's angular displacement."""
    def torque(q):
        return min(brake.capacity, max(0.0, (brake.anchor - q) * brake.stiffness))

    if start == end:
        return torque(start)
    cuts = [0.0, 1.0]
    for q in (brake.anchor, brake.anchor - brake.capacity / brake.stiffness):
        u = (q - start) / (end - start)
        if 0.0 < u < 1.0:
            cuts.append(u)
    cuts.sort()
    values = [torque(start + u * (end - start)) for u in cuts]
    return sum(0.5 * (values[i] + values[i+1]) * (cuts[i+1] - cuts[i]) for i in range(len(cuts)-1))


class WorkConsistentBrakeWalker(KneeWalker):
    """Solve the same brake and same plant together. Everything before engagement uses v1."""
    def __init__(self):
        super().__init__()
        self.scratch = mujoco.MjData(self.model)
        self.probe_knee = self.scratch.joint("left_knee")

    def step(self, ankle_ctrl, posture=None):
        if self.brake is None:
            return super().step(ankle_ctrl, posture)
        self.drive(ankle_ctrl, posture)
        state = integration_state(self)
        start = float(self.knee.qpos[0])

        def residual(torque):
            mujoco.mj_setState(self.model, self.scratch, state, mujoco.mjtState.mjSTATE_INTEGRATION)
            self.probe_knee.qfrc_applied[0] = self.bearing_nm + torque
            mujoco.mj_step(self.model, self.scratch)
            return torque - mean_brake_torque(self.brake, start, self.probe_knee.qpos[0])

        lo, hi = 0.0, self.brake.capacity
        torque = self.brake.torque
        for _ in range(36):
            error = residual(torque)
            if abs(error) < 1e-8:
                break
            if error > 0:
                hi = torque
            else:
                lo = torque
            torque = (lo + hi) / 2
        self.brake_nm = torque
        self.knee.qfrc_applied[0] = self.bearing_nm + torque
        mujoco.mj_step(self.model, self.data)
        mujoco.mj_forward(self.model, self.data)
        end = float(self.knee.qpos[0])
        if abs(torque - mean_brake_torque(self.brake, start, end)) > 1e-7:
            raise ArithmeticError("brake step failed its torque residual check")
        self.brake.move(end)


def run():
    matrix = json.loads(runner.matched_host.MATRIX.read_bytes())
    cfg = dict(runner.matched_host.shape_config(matrix), right_normal_capacity_fraction_weight=1.0)
    cap = json.loads(runner.CAL.read_bytes())["capacities_nm"][1]
    manifest = json.loads((runner.CAL.parent/"matrix/manifest.json").read_bytes())
    results = []
    for direction, cycle in (("right-to-left", 83), ("left-to-right", 41)):
        for scale in (1, 2):
            setup = runner.condition(False, scale, direction, 0.0, cfg)
            for arm in ("K1", "K3-1.0-0"):
                ident = dict(session_id=f"work-{len(results)+1}", scale=scale, direction=direction,
                             fault_cycle=cycle, arm=arm, offset_m_s=0.0, profile="nominal")
                # Scoped to this diagnostic process. The checked-in v1 factory stays available.
                with patch.object(runner, "KneeWalker", WorkConsistentBrakeWalker):
                    raw, session = runner.trial(arm, scale, ident, setup, cfg, matrix, cap, int(arm != "K1"), 0)
                x = columns(raw)
                if arm == "K1":
                    ref = x
                metrics = measure(session, x, ref, manifest)
                item = {k: metrics[k] for k in ("additional_flexion_deg", "support_impulse_ns",
                        "right_ankle_saturation_s", "slip_s", "peak_brake_nm")}
                if arm != "K1":
                    t = (cycle - 1) * 4 * scale
                    dq = np.diff(x["knee_rad"][t:])
                    work = np.cumsum(dq * x["knee_brake_nm"][t+1:])
                    loss = np.cumsum(cap * x["slip_rad"][t+1:])
                    # Independent reconstruction of end-of-step stored strain from the angle trace.
                    strain = 0.0
                    stored = []
                    for delta in dq:
                        strain = np.clip(strain - delta, 0.0, cap / 1500.0)
                        stored.append(0.5 * 1500.0 * strain**2)
                    item["max_abs_energy_balance_error_j"] = float(np.max(abs(work + loss + stored)))
                    assert item["max_abs_energy_balance_error_j"] < 1e-7
                results.append(dict(**session, **item))
    return dict(mode="Exploratory host-only numerical correction", runs=results)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("new_output", type=Path)
    dest = ap.parse_args().new_output
    if dest.exists():
        ap.error("output already exists")
    result = run()
    runner.save_json(dest, result)
    print(json.dumps(result, indent=2))
