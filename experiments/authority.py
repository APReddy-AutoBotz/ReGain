"""Run predeclared T15 open-loop mechanical interventions on the host Walker."""

import argparse
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import platform
import subprocess

import mujoco
import numpy as np

from sim.g0_probe import integration_state
from sim.walker import MODEL_XML
from .transfer import TransferWalker, command_pulse, smooth_fraction


CONFIG = Path(__file__).with_name("authority-v1.json")
FREE_PITCH_CONFIG = CONFIG.with_name("free-pitch-v1.json")
SUPPORT_METRICS = (
    "peak_abs_support_x_n", "rms_support_x_n", "peak_abs_support_y_nm", "rms_support_y_nm",
    "peak_abs_support_z_n",
)


def measure_step(plant, index, command):
    forces, contacts, other = plant.ground_forces()
    torso = plant.data.joint("rooty")
    com = plant.data.body("torso").subtree_com
    row = {
        "step": index, "transfer_time_s": index * plant.model.opt.timestep,
        "left_ctrl": command, "torso_pitch_rad": torso.qpos[0],
        "torso_pitch_rate_rad_s": torso.qvel[0], "com_x_m": com[0], "com_z_m": com[2],
        "support_x_n": plant.data.joint("rootx").qfrc_applied[0],
        "support_z_n": plant.data.joint("rootz").qfrc_applied[0],
        "support_y_nm": torso.qfrc_applied[0], "other_contacts": other,
        "solver_warnings": int(sum(plant.data.warning.number)),
        "finite_state": bool(np.isfinite(plant.data.qpos).all() and np.isfinite(plant.data.qvel).all()),
    }
    for side, force in forces.items():
        row.update({f"{side}_f{axis}_n": value for axis, value in zip("xyz", force)})
        row[f"{side}_resultant_n"] = np.linalg.norm(force)
        row[f"{side}_contacts"] = contacts[side]
    return row


def condition(config, offset):
    plant = TransferWalker(free_pitch=config.get("free_pitch", False))
    setup_steps = config["setup_ramp_steps"] + config["setup_hold_steps"]
    for step in range(1, setup_steps + 1):
        fraction = smooth_fraction(step, config["setup_ramp_steps"])
        plant.transfer_step(0, config["flexion_rad"] * fraction, 0)
        if config.get("free_pitch"):
            setup_row = measure_step(plant, step - setup_steps, 0.0)
            failure = abort_reason(setup_row, config)
            if failure:
                return integration_state(plant), (setup_row, f"setup step {step}: {failure}")
    plant.data.joint("rootx").qvel[0] += offset
    mujoco.mj_forward(plant.model, plant.data)
    return integration_state(plant), None


def abort_reason(row, config):
    if not row["finite_state"] or not all(np.isfinite(value) for value in row.values()) or row["solver_warnings"]:
        return "invalid solver state"
    if row["other_contacts"]:
        return "nonfoot floor contact"
    if row["com_z_m"] < config["min_com_z_m"] or abs(row["torso_pitch_rad"]) > config["max_abs_pitch_rad"]:
        return "body limit"
    return None


def replay(config, state, amplitude, setup_failure=None):
    plant = TransferWalker(free_pitch=config.get("free_pitch", False))
    mujoco.mj_setState(plant.model, plant.data, state, mujoco.mjtState.mjSTATE_INTEGRATION)
    mujoco.mj_forward(plant.model, plant.data)
    state_id = hashlib.sha256(integration_state(plant).astype("<f8").tobytes()).hexdigest()
    if setup_failure:
        row, reason = setup_failure
        return [row], reason, state_id, plant.weight_n
    rows = [measure_step(plant, 0, 0.0)]
    reason = abort_reason(rows[-1], config)
    if rows[0]["right_fz_n"] < config["min_initial_right_and_terminal_left_normal_fraction_weight"] * plant.weight_n:
        reason = reason or "missing initial right stance"
    for step in range(1, config["transfer_steps"] + config["end_hold_steps"] + 1):
        if reason:
            break
        phase = smooth_fraction(step, config["transfer_steps"])
        ctrl = command_pulse(step, config["transfer_steps"], amplitude)
        plant.transfer_step(phase, config["flexion_rad"], ctrl)
        rows.append(measure_step(plant, step, ctrl))
        reason = abort_reason(rows[-1], config)
    return rows, reason, state_id, plant.weight_n


def metrics(rows, reason, weight, config):
    window_start, window_end = config["window_steps_inclusive"]
    window = [row for row in rows if window_start <= row["step"] <= window_end]
    terminal = rows[-config["terminal_dwell_steps"]:]
    horizon_samples = config["transfer_steps"] + config["end_hold_steps"] + 1
    completed = reason is None and len(rows) == horizon_samples and all(
        r["left_fz_n"] >= weight * config["min_initial_right_and_terminal_left_normal_fraction_weight"]
        and r["left_fz_n"] + r["right_fz_n"] >= weight * config["min_terminal_total_normal_fraction_weight"]
        and abs(r["torso_pitch_rad"]) <= config["max_terminal_abs_pitch_rad"]
        and abs(r["torso_pitch_rate_rad_s"]) <= config["max_terminal_abs_pitch_rate_rad_s"]
        for r in terminal
    )
    valid_rows = [r for r in rows if all(np.isfinite(v) for v in r.values())]
    good_window = [r for r in window if all(np.isfinite(v) for v in r.values())]
    metric = {
        "completed": completed, "termination": reason or ("completed" if completed else "terminal dwell failed"),
        "samples": len(rows), "window_samples": len(good_window), "weight_n": weight,
        "right_peak_resultant_n": max((r["right_resultant_n"] for r in good_window), default=None),
        "right_peak_normal_n": max((r["right_fz_n"] for r in good_window), default=None),
        "peak_abs_pitch_rad": max((abs(r["torso_pitch_rad"]) for r in valid_rows), default=None),
        "min_com_z_m": min((r["com_z_m"] for r in valid_rows), default=None),
        "saturated_samples": sum(abs(r["left_ctrl"]) >= 1 for r in rows),
    }
    cap = config["right_normal_capacity_fraction_weight"] * weight
    dt = rows[1]["transfer_time_s"] if len(rows) > 1 else 0
    excess = [max(0.0, row["right_fz_n"] - cap) for row in good_window]
    metric.update(
        normal_excess_peak_n=max(excess, default=None),
        normal_excess_duration_s=sum(x > 0 for x in excess) * dt,
        normal_excess_integral_n_s=sum(excess) * dt,
    )
    for name in ("support_x_n", "support_y_nm", "support_z_n"):
        values = [r[name] for r in valid_rows]
        metric["peak_abs_" + name] = max(map(abs, values), default=None)
        metric["rms_" + name] = np.sqrt(np.mean(np.square(values))) if values else None
    return metric


def score(trials, config):
    expected = {(offset, rep, arm) for offset in config["initial_root_x_velocity_offsets_m_s"]
                for rep in range(1, config["repeats"] + 1) for arm in config["amplitudes"]}
    actual = {(t["offset_m_s"], t["repeat"], t["arm"]) for t in trials}
    if actual != expected or len(trials) != len(expected):
        return {"status": "FAIL", "matched_and_repeatable": False, "pairs": [], "reason": "incomplete or duplicate trial matrix"}
    tol = config["numerical_tolerance_si"]
    pairs = []
    repeat_ok = True
    for offset in config["initial_root_x_velocity_offsets_m_s"]:
        group = [t for t in trials if t["offset_m_s"] == offset]
        repeat_ok &= len({t["initial_state_sha256"] for t in group}) == 1
        for arm in config["amplitudes"]:
            records = [t for t in group if t["arm"] == arm]
            for trial in records[1:]:
                for key, value in records[0].items():
                    if key == "repeat":
                        continue
                    actual = trial[key]
                    if isinstance(value, (float, np.floating)) and isinstance(actual, (float, np.floating)):
                        repeat_ok &= abs(value - actual) <= tol
                    else:
                        repeat_ok &= actual == value
        for rep in range(1, config["repeats"] + 1):
            arms = {t["arm"]: t for t in group if t["repeat"] == rep}
            low, high = arms["low"], arms["high"]
            pair = {"offset_m_s": offset, "repeat": rep, "valid": False, "signed_delta_n": None}
            if all(t["completed"] for t in arms.values()):
                delta = high["right_peak_resultant_n"] - low["right_peak_resultant_n"]
                relieved, loaded = (high, low) if delta < 0 else (low, high)
                support_ok = all(relieved[k] <= loaded[k] + tol for k in SUPPORT_METRICS)
                body_ok = (relieved["peak_abs_pitch_rad"] <= loaded["peak_abs_pitch_rad"] + config["max_peak_pitch_degradation_rad"]
                           and relieved["min_com_z_m"] >= loaded["min_com_z_m"] - config["max_com_z_drop_degradation_m"])
                effect_ok = abs(delta) >= low["weight_n"] * config["min_effect_fraction_weight"] + tol
                pair.update(signed_delta_n=delta, support_ok=bool(support_ok), body_ok=bool(body_ok),
                            effect_ok=bool(effect_ok), valid=bool(support_ok and body_ok and effect_ok))
            pairs.append(pair)
    directions = {np.sign(p["signed_delta_n"]) for p in pairs if p["signed_delta_n"] is not None}
    passed = bool(repeat_ok and all(p["valid"] for p in pairs) and len(directions) == 1)
    return {"status": "PASS" if passed else "FAIL", "matched_and_repeatable": bool(repeat_ok), "pairs": pairs}


def write_manifest(destination, config, result):
    repo = CONFIG.resolve().parents[1]
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    inputs = [CONFIG, CONFIG.with_name("authority.py"), CONFIG.with_name("transfer.py"),
              CONFIG.with_name("authority-protocol.md"), repo / "sim/walker.py", MODEL_XML]
    protocol_file = CONFIG.with_name("authority-protocol.md")
    support = "Planar root with horizontal and pitch spring-dampers"
    if config.get("free_pitch"):
        protocol_file = CONFIG.with_name("free-pitch-protocol.md")
        inputs.extend([FREE_PITCH_CONFIG, protocol_file])
        support = "Planar root with horizontal spring-damper, free pitch, zero vertical support"
    manifest = json.loads((repo / "evidence/run-manifest.template.json").read_text())
    manifest.update(template_only=False, run_id=destination.name,
                    git_sha=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip(),
                    recorded_at_utc=datetime.now(timezone.utc).isoformat(), test_ids=["T15"],
                    controller="open-loop left ankle pulses", scenario_id=config["scenario"])
    manifest["input_sha256"] = {p.relative_to(repo).as_posix(): digest(p) for p in inputs}
    manifest["profile"].update(id=config["scenario"], sha256=digest(CONFIG))
    manifest["model"].update(id="dm_control-walker-1.0.34", sha256=digest(MODEL_XML), license="Apache-2.0",
                             support_constraints=support,
                             physics_step_s=0.0025)
    manifest["environment"].update(host_os=platform.platform(), python=platform.python_version(),
                                   numpy=np.__version__, mujoco=mujoco.mj_versionString())
    manifest["execution"].update(mode="LOCKSTEP", source_mode="HOST-ONLY", target_native=False,
                                 supervisor_mode="isolated plant experiment", terminal_outcome=result["status"])
    manifest["experiment"].update(stage="G1/T15", protocol_sha256=digest(protocol_file),
                                  biological_driver_sha256=digest(CONFIG.with_name("transfer.py")),
                                  force_definition="Norm of summed world ground-on-right-foot force in N",
                                  transition_window=config["window_steps_inclusive"],
                                  authority_threshold=config["min_effect_fraction_weight"],
                                  external_support_description=manifest["model"]["support_constraints"])
    manifest["outcome"] = {"status": result["status"], "reason": "See all paired checks in results.json"}
    manifest["artifacts"] = ["raw.csv.gz", "results.json"]
    manifest["limitations"] = ["Five initial velocity variations, each repeated deterministically.",
                               "Planar sagittal model with a fixed virtual posture driver and external support."]
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def run(destination, config):
    destination.mkdir(parents=True, exist_ok=False)
    trials = []
    with gzip.open(destination / "raw.csv.gz", "wt", newline="", encoding="utf-8") as f:
        writer = None
        for variation, offset in enumerate(config["initial_root_x_velocity_offsets_m_s"]):
            for rep in range(1, config["repeats"] + 1):
                initial, setup_failure = condition(config, offset)
                for arm, amplitude in config["amplitudes"].items():
                    rows, reason, state_id, weight = replay(config, initial, amplitude, setup_failure)
                    identity = {"variation": variation, "offset_m_s": offset, "repeat": rep, "arm": arm}
                    if writer is None:
                        writer = csv.DictWriter(f, fieldnames=[*identity, *rows[0]])
                        writer.writeheader()
                    writer.writerows({**identity, **r} for r in rows)
                    trials.append({**identity, "initial_state_sha256": state_id, **metrics(rows, reason, weight, config)})
    result = {"protocol": config["id"], "mode": "HOST-ONLY", "trials": trials, **score(trials, config)}
    (destination / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    write_manifest(destination, config, result)
    print(f"{result['status']} ({len(trials)} trials; {sum(t['completed'] for t in trials)} completed)")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_output_directory", type=Path)
    parser.add_argument("--free-pitch", action="store_true", help="Use the preregistered free-pitch alternate.")
    args = parser.parse_args()
    config = json.loads(CONFIG.read_text())
    if args.free_pitch:
        config.update(json.loads(FREE_PITCH_CONFIG.read_text()))
    result = run(args.new_output_directory, config)
    raise SystemExit(0 if result["status"] == "PASS" else 1)
