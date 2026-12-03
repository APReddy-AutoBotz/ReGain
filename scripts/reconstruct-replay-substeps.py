"""Export the missing fault solver rows from retained QNX decisions after exact readback."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import mujoco
import numpy as np

from experiments import authority_v2, two_matched
from experiments.transfer import smooth_fraction
from sim.g0_probe import integration_state

STAGE = ROOT / "evidence/v2/20261201-stage-d"
FIELDS = ("step", "transfer_time_s", "left_fz_n", "right_fz_n", "left_resultant_n",
          "right_resultant_n", "support_x_n")


def reconstruct(case, destination):
    session = f"two-f-{case}-1"
    metrics = json.loads((STAGE / "faults" / f"{session}.json").read_bytes())["metrics"]
    state = np.load(STAGE / "matched/states/right-to-left-2-1.npy", allow_pickle=False)
    if two_matched.digest(state) != metrics["initial_state_sha256"]:
        raise ValueError(f"{session}: initial state differs")
    plant = authority_v2.plant()
    cfg, matrix = two_matched.config()
    mujoco.mj_setState(plant.model, plant.data, state, mujoco.mjtState.mjSTATE_INTEGRATION)
    mujoco.mj_forward(plant.model, plant.data)
    rows = [authority_v2.sample(plant, 0, (0.0, 0.0))]
    commands = []
    with gzip.open(STAGE / "faults" / f"{session}.jsonl.gz", "rt") as frames:
        for seq, frame in enumerate(map(json.loads, frames), start=1):
            obs = frame["observation"]
            measured = plant.observation(session, seq, int(obs["host_sent_monotonic_ns"]))
            if measured != obs or frame["seq"] != seq or frame["first_step"] != len(rows):
                raise ValueError(f"{session}: observation mismatch at {seq}")
            joints = frame["decision"]["joints"]
            pair = tuple(joints[side]["command"] for side in ("left_ankle", "right_ankle"))
            if frame["applied"] != list(pair) or any(
                joint["status"] not in ("APPROVED", "DEGRADED_APPROVED") for joint in joints.values()
            ):
                raise ValueError(f"{session}: unapproved command at {seq}")
            commands.append(pair)
            for step in range(len(rows), frame["last_step"] + 1):
                plant.transfer_step(smooth_fraction(step, cfg["transfer_steps"]), cfg["flexion_rad"], pair)
                rows.append(authority_v2.sample(plant, step, pair))
    checked = two_matched.measure(rows, None, plant.weight_n, cfg, matrix, "right-to-left", commands)
    if (len(rows) != metrics["samples"] or two_matched.digest(integration_state(plant)) != metrics["final_state_sha256"]
            or any(value != metrics[key] for key, value in checked.items())):
        raise ValueError(f"{session}: final state or full-resolution metrics differ")
    data = io.StringIO(newline="")
    writer = csv.DictWriter(data, fieldnames=FIELDS, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    output = destination / f"{session}-substeps.csv.gz"
    with output.open("wb") as stream, gzip.GzipFile(filename="", fileobj=stream, mode="wb", mtime=0) as archive:
        archive.write(data.getvalue().encode("ascii"))
    print(f"{session}: {len(commands)} decisions, {len(rows)-1} checked substeps, {metrics['final_state_sha256']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for name in ("kill-left", "kill-right", "kill-both"):
        reconstruct(name, args.output)
