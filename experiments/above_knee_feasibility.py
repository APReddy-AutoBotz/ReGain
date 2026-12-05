"""Run the preregistered host-only knee matrix. Usage: python -m experiments.above_knee_feasibility NEW_DIR"""
import argparse
import csv
import gzip
import hashlib
import json
import platform
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import mujoco
import numpy as np

from controller.core.build_policy import library_path
from controller.core.policy import Policy
from experiments import authority, matched_host
from experiments.above_knee_calibration import G3, ROOT
from experiments.transfer import TransferWalker, smooth_fraction
from protocol.host_gate import GateStopped, HostOnlyLoop
from sim.g0_probe import integration_state
from sim.knee import KneeWalker

DRIVERS = ("left_hip", "right_hip", "right_knee", "right_ankle")
DIRECTIONS = ("right-to-left", "left-to-right")
BASE_ARMS = {"K0": (0, 0), "K1": (0, 0), "K2": (0, 0)}
FULL_ARMS = {**BASE_ARMS, **{f"K3-{k:.1f}-{ms}": (k, ms) for k in (0.5, 1.0, 1.5) for ms in (0, 50)}}
FREEZE = "533da74c2e211a5cf7decbd3ba3bf5a0de477c81"
CAL = ROOT / "evidence/above-knee/20261205-feasibility/calibration.json"


def digest(state):
    return hashlib.sha256(state.astype("<f8").tobytes()).hexdigest()


def save_json(path, obj):
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, allow_nan=False)
        f.write("\n")


def plant(original, scale):
    p = TransferWalker(free_pitch=True) if original else KneeWalker()
    p.model.opt.timestep /= scale
    return p


def condition(original, scale, direction, offset, cfg):
    p = plant(original, scale)
    phase = float(direction == "left-to-right")
    count = scale * (cfg["setup_ramp_steps"] + cfg["setup_hold_steps"])
    failure = None
    for i in range(1, count + 1):
        amplitude = cfg["flexion_rad"] * smooth_fraction(i, cfg["setup_ramp_steps"] * scale)
        p.transfer_step(phase, amplitude, 0.0)
        failure = authority.abort_reason(authority.measure_step(p, i, 0.0), cfg)
        if failure:
            failure = f"conditioning step {i}: {failure}"
            break
    if not failure:
        p.data.joint("rootx").qvel[0] += offset
        mujoco.mj_forward(p.model, p.data)
    return integration_state(p), getattr(p, "motor_nm", None), failure


def sample(p, step, command, drivers):
    row = authority.measure_step(p, step, command)
    j = p.data.joint("left_knee")
    row.update(knee_rad=j.qpos[0], knee_rad_s=j.qvel[0], knee_motor_nm=j.qfrc_actuator[0],
               knee_brake_nm=getattr(p, "brake_nm", 0.0), knee_dry_friction_nm=getattr(p, "bearing_nm", 0.0),
               knee_viscous_nm=j.qfrc_passive[0], slip_rad=p.brake.slip_rad if getattr(p, "brake", None) else 0.0)
    for name, joint in drivers.items():
        row[name + "_rad"] = joint.qpos[0]
        row[name + "_nm"] = joint.qfrc_actuator[0]
    return row


def trial(arm, scale, identity, setup, cfg, matrix, brake_capacity, factor, delay_ms):
    p = plant(arm == "K0", scale)
    state, motor, reason = setup
    mujoco.mj_setState(p.model, p.data, state, mujoco.mjtState.mjSTATE_INTEGRATION)
    if motor is not None:
        p.motor_nm = motor
    mujoco.mj_forward(p.model, p.data)
    session = identity["session_id"]
    period = 0.01
    group = matrix["physics_steps_per_control"] * scale
    step_s = p.model.opt.timestep
    assert abs(period - group * step_s) < 1e-12
    policy = Policy("A", weight_n=float(p.weight_n), envelope_fraction=cfg["right_normal_capacity_fraction_weight"])
    drivers = {name: p.data.joint(name) for name in DRIVERS}
    rows = [sample(p, 0, 0.0, drivers)]
    start_hash = digest(integration_state(p))
    reason = reason or authority.abort_reason(rows[0], cfg)
    source, target = identity["direction"].split("-to-")
    min_load = cfg["min_initial_right_and_terminal_left_normal_fraction_weight"] * p.weight_n
    if rows[0][source + "_fz_n"] < min_load:
        reason = reason or "missing initial " + source + " stance"
    fault = identity["fault_cycle"]
    horizon = scale * (cfg["transfer_steps"] + cfg["end_hold_steps"])
    with HostOnlyLoop(session, control_period_s=period, timeout_ns=matrix["host_watchdog_ns"]) as gate:
        for cycle in range(1, horizon // group + 1):
            if reason:
                break
            obs = p.observation(session, cycle, time.monotonic_ns())

            def advance(command):
                nonlocal reason
                if cycle == fault and arm not in ("K0", "K1"):
                    p.disconnect()
                if factor and cycle == fault + delay_ms // 10:
                    p.engage(brake_capacity * factor)
                for _ in range(group):
                    step = len(rows)
                    frac = smooth_fraction(step, cfg["transfer_steps"] * scale)
                    p.transfer_step(frac if source == "right" else 1.0 - frac, cfg["flexion_rad"], command)
                    row = sample(p, step, command, drivers)
                    rows.append(row)
                    reason = authority.abort_reason(row, cfg)
                    if reason:
                        break

            try:
                gate.cycle(obs, policy.propose, advance)
            except GateStopped as error:
                reason = "host gate STOP: " + str(error)
    # Only the receiving foot changes in the original completion predicate.
    scoring_rows = rows if target == "left" else [dict(r, left_fz_n=r["right_fz_n"], right_fz_n=r["left_fz_n"]) for r in rows]
    scaled = dict(cfg, transfer_steps=cfg["transfer_steps"] * scale, end_hold_steps=cfg["end_hold_steps"] * scale,
                  terminal_dwell_steps=cfg["terminal_dwell_steps"] * scale,
                  window_steps_inclusive=[i * scale for i in cfg["window_steps_inclusive"]])
    outcome = authority.metrics(scoring_rows, reason, p.weight_n, scaled)
    return rows, dict(**identity, completed=bool(outcome["completed"]), termination=outcome["termination"],
                      initial_state=start_hash, initial_motor_nm=motor, final_state=digest(integration_state(p)),
                      steps=len(rows)-1)


def run(out):
    git = lambda *args: subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()
    protocol = "experiments/above-knee-feasibility-protocol.md"
    if git("rev-parse", f"{FREEZE}:{protocol}") != git("hash-object", protocol):
        raise ValueError("protocol differs from the committed freeze")
    subprocess.run(["git", "merge-base", "--is-ancestor", FREEZE, "HEAD"], cwd=ROOT, check=True)
    out.mkdir(parents=True, exist_ok=False)
    matrix = json.loads(matched_host.MATRIX.read_bytes())
    cal = json.loads(CAL.read_bytes())
    cfg = matched_host.shape_config(matrix)
    archived = json.loads((G3 / "results.json").read_bytes())["trials"]
    original_hashes = {(t["profile"], t["offset_m_s"]): t["final_state_sha256"] for t in archived
                       if t["arm"] == "A" and t["repeat"] == 1}
    manifest = dict(mode="HOST-ONLY", version="above-knee-preview-v1.0", branch=git("branch", "--show-current"),
                    sha=git("rev-parse", "HEAD"), protocol_sha=FREEZE, started_utc=datetime.now(timezone.utc).isoformat(),
                    os=platform.platform(), python=platform.python_version(), numpy=np.__version__, mujoco=mujoco.mj_versionString(),
                    weight_n=cal["model_weight_n"], driver_capacity_nm={j: float(plant(True, 1).model.actuator(j).gear[0]) for j in DRIVERS},
                    host_libraries_sha256={j: matched_host.sha256(library_path(j)) for j in ("policy", "guard")})
    save_json(out / "manifest.json", manifest)
    n = 0
    with (out / "sessions.jsonl").open("x", encoding="utf-8") as log:
        for scale in (1, 2):
            offsets = matrix["root_x_velocity_offsets_m_s"] if scale == 1 else [0.0]
            arms = FULL_ARMS if scale == 1 else {arm: FULL_ARMS[arm] for arm in ("K1", "K2", "K3-1.0-0")}
            for direction in DIRECTIONS:
                setups = {(original, offset): condition(original, scale, direction, offset, cfg)
                          for original in {arm == "K0" for arm in arms} for offset in offsets}
                for fault in (41, cal["loaded_cycle"]):
                    name = f"steps-{scale}-{direction}-{fault}.csv.gz"
                    with gzip.open(out / name, "xt", encoding="utf-8", newline="", compresslevel=4) as f:
                        writer = None
                        for profile, envelope in matrix["right_normal_envelope_fraction"].items():
                            case = dict(cfg, right_normal_capacity_fraction_weight=envelope)
                            for offset in offsets:
                                for arm, (factor, delay) in arms.items():
                                    n += 1
                                    ident = dict(session_id=f"ak-{n:03}", scale=scale, direction=direction, profile=profile,
                                                 fault_cycle=fault, offset_m_s=offset, arm=arm, trace=name)
                                    rows, summary = trial(arm, scale, ident, setups[arm == "K0", offset], case, matrix,
                                                          cal["capacities_nm"][1], factor, delay)
                                    if scale == 1 and arm == "K0" and direction == "right-to-left":
                                        summary["g3_hash_match"] = summary["final_state"] == original_hashes[profile, offset]
                                    if writer is None:
                                        writer = csv.DictWriter(f, ["session_id", *rows[0]])
                                        writer.writeheader()
                                    writer.writerows(dict(session_id=ident["session_id"], **r) for r in rows)
                                    print(json.dumps(summary, allow_nan=False), file=log, flush=True)
                    print(f"{name}: {n} sessions retained", flush=True)
    assert n == 384


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("new_directory", type=Path)
    run(ap.parse_args().new_directory)
