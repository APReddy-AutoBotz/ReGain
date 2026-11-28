"""Run frozen HOST-ONLY checks for stance, solver forces and one physics step."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import time

import mujoco
import numpy as np

from .walker import MODEL_XML, Walker


CRITERIA = Path(__file__).with_name("g0-criteria.json")


def stand(plant, criteria, repeat):
    samples = []
    for index in range(criteria["steps"]):
        plant.step(0.0)
        if index < criteria["steps"] - criteria["last_steps"]:
            continue
        forces, counts, other = plant.ground_forces()
        row = {
            "repeat": repeat,
            "time_s": plant.data.time,
            "max_abs_generalized_speed": float(np.abs(plant.data.qvel).max()),
            "torso_pitch_rad": plant.data.joint("rooty").qpos[0],
            "support_x_n": plant.data.joint("rootx").qfrc_applied[0],
            "support_z_n": plant.data.joint("rootz").qfrc_applied[0],
            "support_y_nm": plant.data.joint("rooty").qfrc_applied[0],
            "other_ground_contacts": other,
        }
        for side, vector in forces.items():
            for axis, value in zip("xyz", vector):
                row[f"{side}_f{axis}_n"] = value
            row[f"{side}_resultant_n"] = float(np.linalg.norm(vector))
            row[f"{side}_contacts"] = counts[side]
        samples.append(row)
    return samples


def integration_state(plant):
    spec = mujoco.mjtState.mjSTATE_INTEGRATION
    state = np.empty(mujoco.mj_stateSize(plant.model, spec))
    mujoco.mj_getState(plant.model, plant.data, state, spec)
    return state


def run(output):
    criteria = json.loads(CRITERIA.read_text())
    output.mkdir(parents=True, exist_ok=False)
    plants = [Walker() for _ in range(criteria["repeat_count"])]
    trials = [stand(plant, criteria, i + 1) for i, plant in enumerate(plants)]
    rows = trials[0] + trials[1]
    with (output / "stance.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    ref = plants[0]
    weight = ref.weight_n
    metrics = {
        "weight_n": weight,
        "n_samples_final_window_per_repeat": len(trials[0]),
        "min_each_normal_n": min(min(row["left_fz_n"], row["right_fz_n"]) for row in rows),
        "max_vertical_force_error_fraction_weight": max(
            abs(row["left_fz_n"] + row["right_fz_n"] + row["support_z_n"] - weight) / weight
            for row in rows
        ),
        "max_abs_joint_or_root_speed": max(row["max_abs_generalized_speed"] for row in rows),
        "max_abs_torso_pitch_rad": max(abs(row["torso_pitch_rad"]) for row in rows),
        "max_abs_repeat_difference_si": max(
            abs(a[k] - b[k]) for a, b in zip(*trials) for k in a if k != "repeat"
        ),
        "max_abs_support_x_n": max(abs(row["support_x_n"]) for row in rows),
        "max_abs_support_z_n": max(abs(row["support_z_n"]) for row in rows),
        "max_abs_support_y_nm": max(abs(row["support_y_nm"]) for row in rows),
        "max_other_ground_contacts": max(row["other_ground_contacts"] for row in rows),
    }
    states = [integration_state(plant) for plant in plants]
    matched = np.array_equal(*states)
    observations = []
    for plant, ctrl in zip(plants, criteria["ankle_ctrl_pair"]):
        before = plant.observation("synthetic-g0-stand", 1, time.monotonic_ns())
        plant.step(ctrl)
        after = plant.observation("synthetic-g0-stand", 2, time.monotonic_ns())
        observations.append({"ctrl": ctrl, "before": before, "after": after})
    (output / "command-pair.json").write_text(json.dumps(observations, indent=2) + "\n")
    left_a, left_b = (pair["after"]["left"] for pair in observations)
    metrics["abs_next_ankle_velocity_difference_rad_s"] = abs(left_a["velocity_rad_s"] - left_b["velocity_rad_s"])
    metrics["abs_next_ankle_angle_difference_rad"] = abs(left_a["position_rad"] - left_b["position_rad"])

    ref.data.joint("rootz").qpos[0] += criteria["lift_root_z_m"]
    mujoco.mj_forward(ref.model, ref.data)
    airborne, _, _ = ref.ground_forces()
    metrics["max_airborne_ground_force_n"] = max(float(np.linalg.norm(v)) for v in airborne.values())
    checks = {
        key: bool(metrics[key] <= criteria[key]) for key in (
            "max_abs_torso_pitch_rad", "max_vertical_force_error_fraction_weight",
            "max_abs_joint_or_root_speed", "max_abs_repeat_difference_si", "max_airborne_ground_force_n",
        )
    }
    checks.update({
        "bilateral_load": bool(metrics["min_each_normal_n"] >= criteria["min_each_normal_n"]),
        "only_feet_touch_floor": metrics["max_other_ground_contacts"] == 0,
        "matched_initial_integration_state": bool(matched),
        "independent_ankle_velocity_response": bool(metrics["abs_next_ankle_velocity_difference_rad_s"] >
                                                   criteria["min_abs_next_ankle_velocity_difference_rad_s"]),
        "independent_ankle_position_response": bool(metrics["abs_next_ankle_angle_difference_rad"] >
                                                   criteria["min_abs_next_ankle_angle_difference_rad"]),
        "no_solver_warnings": all(not plant.data.warning.number.any() for plant in plants),
        "all_samples_finite": all(np.isfinite(list(row.values())).all() for row in rows),
    })
    result = {
        "mode": "HOST-ONLY", "status": "PASS" if all(checks.values()) else "FAIL",
        "criteria_sha256": hashlib.sha256(CRITERIA.read_bytes()).hexdigest(),
        "walker_xml_sha256": hashlib.sha256(MODEL_XML.read_bytes()).hexdigest(),
        "mujoco": mujoco.mj_versionString(), "numpy": np.__version__,
        "physics_step_s": ref.model.opt.timestep, "checks": checks, "metrics": metrics,
    }
    report = json.dumps(result, indent=2, allow_nan=False)
    (output / "result.json").write_text(report + "\n")
    print(report)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_output_directory", type=Path)
    args = parser.parse_args()
    raise SystemExit(0 if run(args.new_output_directory)["status"] == "PASS" else 1)
