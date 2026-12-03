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


def trajectory(direction, cycle, load_n, cut, brake_nm=0, delay_ms=0):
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
            if cut and tick == cycle + delay_ms//10:
                walker.model.dof_frictionloss[walker.model.joint("left_ankle").dofadr[0]] += brake_nm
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


def measure(direction, cycle, load_n, brake_nm=None, delay_ms=None):
    if delay_ms is not None and (brake_nm is None or delay_ms not in range(0, 501, 10)):
        raise ValueError("A brake delay needs a brake capacity and a delay of 0..500 ms in 10 ms steps")
    reference_brake = brake_nm if delay_ms is not None else 0
    reference, reference_load = trajectory(direction, cycle, load_n, brake_nm is not None, reference_brake)
    cut, loss_load = trajectory(direction, cycle, load_n, True, brake_nm or 0, delay_ms or 0)
    start = cycle*4
    if reference_load != loss_load or not np.array_equal(reference[:start+1], cut[:start+1]):
        raise ValueError("Unmatched load or trajectory at signal loss")
    motion = np.abs(cut[start:]-cut[start])
    result = {"direction": direction, "loss_s": cycle/100, "additional_load_n": load_n,
            "left_vertical_at_loss_n": loss_load, "loss_angle_deg": math.degrees(cut[start]),
            "max_travel_deg": math.degrees(max(motion)), "peak_after_loss_ms": int(np.argmax(motion))*2.5,
            "max_difference_deg": math.degrees(max(np.abs(cut-reference)))}
    if brake_nm is not None:
        result["brake_capacity_nm"] = brake_nm
        reference_peak = math.degrees(max(np.abs(reference[start:]-reference[start])))
        if delay_ms is None:
            result["unbraked_max_travel_deg"] = reference_peak
        else:
            result.update(delay_ms=delay_ms, immediate_max_travel_deg=reference_peak,
                          change_in_peak_deg=result["max_travel_deg"]-reference_peak,
                          angle_change_at_delay_deg=math.degrees(cut[start+delay_ms//10*4]-cut[start]))
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--direction", choices=DIRECTIONS, default="right-to-left")
    ap.add_argument("--cycle", type=int, choices=range(20, 211), metavar="20..210", default=120)
    ap.add_argument("--load", type=int, choices=(0, 25, 50), default=0)
    ap.add_argument("--brake-nm", type=int, choices=(0, 2, 4, 8),
                    help="Compare two sensor failures, with this passive brake torque limit and without a brake")
    ap.add_argument("--delay-ms", type=int, choices=range(0, 501, 10), metavar="0..500",
                    help="Compare the selected engagement delay with the same brake applied immediately")
    args = ap.parse_args()
    if args.delay_ms is not None and args.brake_nm is None:
        ap.error("--delay-ms requires --brake-nm")
    print(json.dumps(measure(args.direction, args.cycle, args.load, args.brake_nm, args.delay_ms), indent=2))
