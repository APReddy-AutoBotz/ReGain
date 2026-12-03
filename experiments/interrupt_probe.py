"""Measure the preregistered hip/knee reference hold on the host Walker."""

import argparse
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
import platform
import subprocess
import time

import mujoco
import numpy as np

from controller.core.build_policy import library_path
from controller.core.policy import Policy
from experiments import authority, matched_host
from experiments.transfer import TransferWalker, smooth_fraction
from protocol.host_gate import GateStopped, HostOnlyLoop
from sim.g0_probe import integration_state


PROTOCOL = Path(__file__).with_name("interrupt-probe-protocol.md")
ARMS = ("A", "C", "passive")
HELD_JOINTS = ("left_hip", "left_knee", "right_hip", "right_knee")
CUES = (200, 400)
POST_STEPS = 400


class CuedTransfer(TransferWalker):
    """Capture only the requested four references from the original G3 driver."""

    def __init__(self, cue):
        super().__init__(free_pitch=True)
        self.cue = cue
        self.index = 0
        self.held = {}
        self.references = {}

    def step(self, ankle_ctrl, posture):
        self.index += 1
        if self.index == self.cue:
            self.held = {name: posture[name] for name in HELD_JOINTS}
        self.references = {**posture, **self.held}
        super().step(ankle_ctrl, self.references)


def measure_window(rows, cue, dt, failure):
    post = [row for row in rows if row["step"] > cue]
    result = {"observed_post_steps": len(post), "first_settled_end_step": None,
              "termination": failure or "completed"}
    dwell = 0
    for row in post:
        within = abs(row["torso_pitch_rate_rad_s"]) <= 0.20 and abs(row["root_x_velocity_m_s"]) <= 0.02
        dwell = dwell + 1 if within else 0
        if dwell == 80:
            result["first_settled_end_step"] = row["step"]
            break
    result["settled"] = not failure and len(post) == POST_STEPS and result["first_settled_end_step"] is not None
    for side in ("left", "right"):
        for label, field in (("normal", "fz"), ("resultant", "resultant")):
            result[f"{side}_peak_{label}_n"] = max((r[f"{side}_{field}_n"] for r in post), default=None)
    support = [r["support_x_n"] for r in post]
    result["peak_abs_support_x_n"] = max(map(abs, support), default=None)
    result["rms_support_x_n"] = math.sqrt(math.fsum(x * x for x in support) / len(support)) if support else None
    result["signed_support_impulse_x_n_s"] = math.fsum(support) * dt if support else None
    for field in ("torso_pitch_rad", "torso_pitch_rate_rad_s"):
        result[f"peak_abs_{field}"] = max((abs(r[field]) for r in post), default=None)
    return result


def trial(state, setup_failure, config, matrix, arm, cue, session):
    plant = CuedTransfer(cue)
    mujoco.mj_setState(plant.model, plant.data, state, mujoco.mjtState.mjSTATE_INTEGRATION)
    mujoco.mj_forward(plant.model, plant.data)
    digest = hashlib.sha256(integration_state(plant).astype("<f8").tobytes()).hexdigest()
    group = matrix["physics_steps_per_control"]
    dt = float(plant.model.opt.timestep)
    period = dt * group
    weight = float(plant.weight_n)
    policy = Policy(arm, weight_n=weight, envelope_fraction=matrix["right_normal_envelope_fraction"]["restricted"],
                    period_s=period)
    first = authority.measure_step(plant, 0, 0.0)
    failure = setup_failure[1] if setup_failure else authority.abort_reason(first, config)
    if first["right_fz_n"] < weight * config["min_initial_right_and_terminal_left_normal_fraction_weight"]:
        failure = failure or "missing initial right stance"
    rows = []
    seq = 0
    with HostOnlyLoop(session, control_period_s=period, timeout_ns=matrix["host_watchdog_ns"]) as loop:
        while not failure and plant.index < cue + POST_STEPS:
            seq += 1
            observation = plant.observation(session, seq, time.monotonic_ns())

            def advance(command):
                nonlocal failure
                for _ in range(group):
                    step = plant.index + 1
                    plant.transfer_step(smooth_fraction(step, config["transfer_steps"]), config["flexion_rad"], command)
                    row = authority.measure_step(plant, step, command)
                    failure = authority.abort_reason(row, config)
                    row["root_x_velocity_m_s"] = float(plant.data.joint("rootx").qvel[0])
                    row.update({name + "_ref_rad": value for name, value in plant.references.items()})
                    rows.append(row)
                    if failure:
                        break

            try:
                loop.cycle(observation, policy.propose, advance)
            except GateStopped as error:
                failure = str(error)

    return rows, {"initial_state_sha256": digest, "weight_n": weight, **measure_window(rows, cue, dt, failure)}


def contrasts(trials):
    records = {(row["cue"], row["offset_m_s"], row["repeat"], row["arm"]): row for row in trials}
    pairs = []
    for row in trials:
        if row["arm"] != "A":
            continue
        block = (row["cue"], row["offset_m_s"], row["repeat"])
        others = [records[(*block, arm)] for arm in ("C", "passive")]
        matched = all(other["initial_state_sha256"] == row["initial_state_sha256"] for other in others)
        complete = all(item["termination"] == "completed" and item["observed_post_steps"] == POST_STEPS
                       for item in (row, *others))
        pair = {"cue": row["cue"], "offset_m_s": row["offset_m_s"], "repeat": row["repeat"],
                "matched": matched, "complete": complete, "threshold_n": 0.02 * row["weight_n"]}
        for other in others:
            pair[other["arm"] + "_minus_A_n"] = (
                other["right_peak_resultant_n"] - row["right_peak_resultant_n"] if matched and complete else None
            )
        pairs.append(pair)
    qualified = [pair for pair in pairs if pair["matched"] and pair["complete"]]
    rules = {
        "complete_matched_matrix": len(trials) == len(records) == 60 and len(qualified) == len(pairs) == 20,
        "all_settled": all(row["settled"] for row in trials),
        "C_minus_A_one_sign": len({int(np.sign(pair["C_minus_A_n"])) for pair in qualified}) == 1
                              and all(pair["C_minus_A_n"] != 0 for pair in qualified),
        "C_minus_A_magnitude": all(abs(pair["C_minus_A_n"]) >= pair["threshold_n"] for pair in qualified),
        "passive_minus_A_magnitude": all(abs(pair["passive_minus_A_n"]) >= pair["threshold_n"] for pair in qualified),
    }
    return pairs, rules


def run(destination):
    destination.mkdir(parents=True, exist_ok=False)
    matrix = json.loads(matched_host.MATRIX.read_bytes())
    config = matched_host.shape_config(matrix)
    trials = []
    with (gzip.open(destination / "physics.csv.gz", "wt", encoding="utf-8", newline="") as physics,
          gzip.open(destination / "conditioning.jsonl.gz", "wt", encoding="utf-8") as conditioning):
        writer = None
        for idx, offset in enumerate(matrix["root_x_velocity_offsets_m_s"]):
            for rep in range(1, matrix["repeats"] + 1):
                state, failure = matched_host.prepare(config, matrix, offset, f"int-setup-{idx}-{rep}", conditioning)
                for cue in CUES:
                    for arm in ARMS:
                        session = f"int-{idx}-{rep}-{cue}-{arm}"
                        identity = {"session": session, "cue": cue, "offset_m_s": offset, "repeat": rep, "arm": arm}
                        rows, metrics = trial(state, failure, config, matrix, arm, cue, session)
                        if rows:
                            if writer is None:
                                writer = csv.DictWriter(physics, fieldnames=[*identity, *rows[0]])
                                writer.writeheader()
                            writer.writerows({**identity, **row} for row in rows)
                        trials.append({**identity, **metrics})
    pairs, rules = contrasts(trials)
    for name, records in (("trials.csv", trials), ("contrasts.csv", pairs)):
        with (destination / name).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=records[0].keys())
            writer.writeheader()
            writer.writerows(records)
    verdict = "GO" if all(rules.values()) else "NO-GO"
    result = {"mode": "HOST-ONLY", "verdict": verdict, "rules": rules,
              "settled_runs": sum(row["settled"] for row in trials), "planned_runs": len(trials),
              "recorded_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=PROTOCOL.parent,
                                                           text=True).strip(),
              "protocol_sha256": matched_host.sha256(PROTOCOL), "runner_sha256": matched_host.sha256(Path(__file__)),
              "host_library_sha256": {name: matched_host.sha256(library_path(name)) for name in ("policy", "guard")},
              "platform": platform.platform(), "python": platform.python_version(),
              "mujoco": mujoco.__version__, "numpy": np.__version__}
    (destination / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"{verdict}. {result['settled_runs']} of {len(trials)} runs settled.")
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("new_output_directory", type=Path)
    run(ap.parse_args().new_output_directory)
