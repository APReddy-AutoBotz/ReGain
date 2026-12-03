"""Independently calculate sensor-loss measurements with the Python Walker and portable guards."""
import argparse
import json
import math
from pathlib import Path
import sys
import time

import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from controller.supervision.two_portable import DIRECTIONS, PortablePair
from experiments import authority_v2
from experiments.transfer import smooth_fraction


def trajectory(direction, cycle, load_n, cut):
    walker = authority_v2.plant()
    cfg = json.loads((ROOT / "experiments/authority-v1.json").read_bytes())
    state = ROOT / "evidence/v2/20261201-stage-c/matched/states" / f"{direction}-2-1.npy"
    mujoco.mj_setState(walker.model, walker.data, np.load(state), mujoco.mjtState.mjSTATE_INTEGRATION)
    mujoco.mj_forward(walker.model, walker.data)
    session = "sensor-loss-reference"
    peer = PortablePair(session, "X2", direction, float(walker.weight_n))
    ankle = walker.data.joint("left_ankle")
    path = [float(ankle.qpos[0])]
    previous = None
    loss_load = None
    try:
        for tick in range(cycle + 50):
            if tick == cycle:
                loss_load = float(walker.ground_forces()[0]["left"][2])
            if cut and tick >= cycle:
                drive = (0., 0.)
            else:
                obs = walker.observation(session, tick+1, time.monotonic_ns())
                count = math.floor(obs["left"]["position_rad"] * 16384 / math.tau + .5)
                obs["left"]["position_rad"] = count * math.tau / 16384
                obs["left"]["velocity_rad_s"] = 0 if previous is None else (count-previous)*math.tau/16384/.01
                previous = count
                accepted = []
                peer.cycle(obs, accepted.append)
                drive, = accepted
            for step in range(tick*4+1, tick*4+5):
                walker.data.body("torso").xfrc_applied[2] = -load_n*smooth_fraction(step, 80)
                fraction = smooth_fraction(step, cfg["transfer_steps"])
                walker.transfer_step(authority_v2.movement(fraction, direction), cfg["flexion_rad"], drive)
                path.append(float(ankle.qpos[0]))
    finally:
        peer.close()
    return np.array(path), loss_load


def measure(direction, cycle, load_n):
    active, _ = trajectory(direction, cycle, load_n, False)
    cut, loss_load = trajectory(direction, cycle, load_n, True)
    start = cycle*4
    if not np.array_equal(active[:start+1], cut[:start+1]):
        raise ValueError("Trajectories differ before power is removed")
    motion = np.abs(cut[start:]-cut[start])
    return {"direction": direction, "loss_s": cycle/100, "additional_load_n": load_n,
            "left_vertical_at_loss_n": loss_load, "loss_angle_deg": math.degrees(cut[start]),
            "max_travel_deg": math.degrees(max(motion)), "peak_after_loss_ms": int(np.argmax(motion))*2.5,
            "max_difference_deg": math.degrees(max(np.abs(cut-active)))}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--direction", choices=DIRECTIONS, default="right-to-left")
    ap.add_argument("--cycle", type=int, choices=range(20, 211), metavar="20..210", default=120)
    ap.add_argument("--load", type=int, choices=(0, 25, 50), default=0)
    args = ap.parse_args()
    print(json.dumps(measure(args.direction, args.cycle, args.load), indent=2))
