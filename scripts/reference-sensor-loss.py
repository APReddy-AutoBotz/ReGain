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


PRESET_MIDPOINTS = {"linear": 50, "early": 75, "late": 25}


def midpoint_percent(profile):
    if profile in PRESET_MIDPOINTS:
        return PRESET_MIDPOINTS[profile]
    if str(profile).isascii() and str(profile).isdigit() and 1 <= int(profile) <= 99:
        return int(profile)
    raise ValueError("Expected early, linear, late or a midpoint percentage from 1 to 99")


def mean_rise_fraction(a, b, percent):
    """Analytic mean over one physics step, normalized to the full rise."""
    p = percent / 100
    if percent == 50:
        return (a+b)/2
    tangent = min(.25, p, 1-p)
    if b <= .5:
        start, control, end = 0., p-tangent, p
        a, b = 2*a, 2*b
    else:
        start, control, end = p, p+tangent, 1.
        a, b = 2*a-1, 2*b-1
    return start + (control-start)*(a+b) + (start-2*control+end)*(a*a+a*b+b*b)/3


def smooth_quarter_integrals(levels):
    """Antiderivatives in local quarter time for an endpoint-clamped Hermite rise."""
    increments = np.diff(levels)
    slopes = np.zeros(5)
    for i in range(1, 4):
        previous, following = increments[i-1:i+1]
        if previous > 0 and following > 0:
            slopes[i] = 2 / (1/previous + 1/following)
    integrals = []
    for i, change in enumerate(increments):
        left, right = slopes[i:i+2]
        cubic = np.polynomial.Polynomial([levels[i], left, 3*change-2*left-right, left+right-2*change])
        integrals.append(cubic.integ())
    return integrals


def trajectory(direction, cycle, load_n, cut, brake_nm=0, delay_ms=0, rise_ms=0, profile="linear", quarters=None, smooth_rise=False):
    walker = authority_v2.plant()
    cfg = json.loads((ROOT / "experiments/authority-v1.json").read_bytes())
    state = ROOT / "evidence/v2/20261201-stage-c/matched/states" / f"{direction}-2-1.npy"
    mujoco.mj_setState(walker.model, walker.data, np.load(state), mujoco.mjtState.mjSTATE_INTEGRATION)
    mujoco.mj_forward(walker.model, walker.data)
    session = "sensor-loss-reference"
    peer = PortablePair(session, "X2", direction, float(walker.weight_n))
    ankle = walker.data.joint("left_ankle")
    ankle_dof = walker.model.joint("left_ankle").dofadr[0]
    passive_friction = walker.model.dof_frictionloss[ankle_dof]
    start_ms = cycle*10+delay_ms
    percent = midpoint_percent(profile)
    if quarters is not None:
        levels = np.array([0, quarters[0], percent, quarters[1], 100]) / 100
        integrals = smooth_quarter_integrals(levels) if smooth_rise else None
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
                midpoint_ms = (step-0.5)*2.5
                if cut and brake_nm and midpoint_ms >= start_ms:
                    fraction = 1.
                    if rise_ms and midpoint_ms < start_ms+rise_ms:
                        a = ((step-1)*2.5-start_ms)/rise_ms
                        b = (step*2.5-start_ms)/rise_ms
                        if quarters is None:
                            fraction = mean_rise_fraction(a, b, percent)
                        elif smooth_rise:
                            quarter = int(2*(a+b))
                            lo, hi = 4*a-quarter, 4*b-quarter
                            integral = integrals[quarter]
                            fraction = (integral(hi)-integral(lo))/(hi-lo)
                        else:
                            # All quarter knots lie on step edges, so the endpoint average is exact.
                            fraction = np.interp([a, b], [0, .25, .5, .75, 1], levels).mean()
                    walker.model.dof_frictionloss[ankle_dof] = passive_friction + brake_nm*fraction
                walker.data.body("torso").xfrc_applied[2] = -load_n*smooth_fraction(step, 80)
                fraction = smooth_fraction(step, cfg["transfer_steps"])
                walker.transfer_step(authority_v2.movement(fraction, direction), cfg["flexion_rad"], drive)
                path.append(float(ankle.qpos[0]))
    finally:
        peer.close()
    return np.array(path), loss_load


def measure(direction, cycle, load_n, brake_nm=None, delay_ms=None, rise_ms=None, profile="linear", against=None,
            quarters=None, reference_quarters=None, smooth_rise=False):
    if smooth_rise:
        if quarters is None or (reference_quarters is not None and quarters!=reference_quarters):
            raise ValueError("Smooth rise requires matching quarter strengths")
        reference_quarters = quarters
    if quarters is not None or reference_quarters is not None:
        mid = midpoint_percent(profile)
        if against is not None and midpoint_percent(against) != mid:
            raise ValueError("Quarter profiles require the same halfway strength")
        for pair in (quarters, reference_quarters):
            if pair is None or len(pair)!=2 or not all(isinstance(p, int) for p in pair) or not 1 <= pair[0] <= mid <= pair[1] <= 99:
                raise ValueError("Both quarter pairs must satisfy 1 <= first <= halfway <= third <= 99")
        against = profile
    if (against is not None or profile!="linear") and rise_ms is None:
        raise ValueError("A brake profile needs a rise time")
    if rise_ms is not None and delay_ms is None:
        delay_ms = 0
    for ms in (delay_ms, rise_ms):
        if ms is not None and (brake_nm is None or ms not in range(0, 501, 10)):
            raise ValueError("Brake timing needs a capacity and times of 0..500 ms in 10 ms steps")
    reference_brake = brake_nm if delay_ms is not None else 0
    base_delay = delay_ms if rise_ms is not None else 0
    reference, reference_load = trajectory(direction, cycle, load_n, brake_nm is not None, reference_brake, base_delay,
                                           rise_ms if against else 0, against or "linear", reference_quarters)
    cut, loss_load = trajectory(direction, cycle, load_n, True, brake_nm or 0, delay_ms or 0, rise_ms or 0, profile, quarters, smooth_rise)
    start = cycle*4
    matched_end = start + base_delay//10*4 + 1
    if reference_load != loss_load or not np.array_equal(reference[:matched_end], cut[:matched_end]):
        raise ValueError("Unmatched load or trajectory before the two brake profiles differ")
    motion = np.abs(cut[start:]-cut[start])
    result = {"direction": direction, "loss_s": cycle/100, "additional_load_n": load_n,
            "left_vertical_at_loss_n": loss_load, "loss_angle_deg": math.degrees(cut[start]),
            "max_travel_deg": math.degrees(max(motion)), "peak_after_loss_ms": int(np.argmax(motion))*2.5,
            "max_difference_deg": math.degrees(max(np.abs(cut-reference)))}
    if brake_nm is not None:
        if quarters is not None:
            result.update(quarter_strengths_percent=quarters, reference_quarter_strengths_percent=reference_quarters)
        if smooth_rise:
            result.update(selected_interpolation="monotone cubic Hermite", reference_interpolation="piecewise linear")
        result["brake_capacity_nm"] = brake_nm
        reference_peak = math.degrees(max(np.abs(reference[start:]-reference[start])))
        if delay_ms is None:
            result["unbraked_max_travel_deg"] = reference_peak
        else:
            if rise_ms is None:
                result["immediate_max_travel_deg"] = reference_peak
            elif against is not None:
                result.update(rise_ms=rise_ms, profile=profile, reference_profile=against,
                              midpoint_percent=midpoint_percent(profile), reference_midpoint_percent=midpoint_percent(against),
                              reference_max_travel_deg=reference_peak)
            else:
                result.update(rise_ms=rise_ms, same_delay_step_max_travel_deg=reference_peak)
            result.update(delay_ms=delay_ms,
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
    ap.add_argument("--rise-ms", type=int, choices=range(0, 501, 10), metavar="0..500",
                    help="Compare a linear rise in brake capacity with full strength after the same delay")
    ap.add_argument("--profile", default="linear", help="Selected midpoint (1..99 percent) or early, linear, late")
    ap.add_argument("--against", help="Reference midpoint or preset using the same delay and rise time")
    ap.add_argument("--quarters", nargs=2, type=int, metavar=("FIRST", "THIRD"), help="Selected strength at 25%% and 75%% of the rise")
    ap.add_argument("--reference-quarters", nargs=2, type=int, metavar=("FIRST", "THIRD"), help="Reference strengths using the same midpoint")
    ap.add_argument("--smooth-rise", action="store_true", help="Use the selected quarter strengths for both a smooth trial and a straight-line reference")
    args = ap.parse_args()
    try:
        midpoint_percent(args.profile)
        if args.against is not None:
            midpoint_percent(args.against)
    except ValueError as exc:
        ap.error(str(exc))
    if (args.delay_ms is not None or args.rise_ms is not None) and args.brake_nm is None:
        ap.error("brake timing requires --brake-nm")
    if (args.against or args.profile!="linear") and args.rise_ms is None:
        ap.error("a profile comparison requires --rise-ms")
    try:
        result = measure(args.direction, args.cycle, args.load, args.brake_nm, args.delay_ms, args.rise_ms,
                         args.profile, args.against, args.quarters, args.reference_quarters, args.smooth_rise)
    except ValueError as exc:
        ap.error(str(exc))
    print(json.dumps(result, indent=2))
