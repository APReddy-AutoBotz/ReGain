"""Prospectively matched two-commanded-ankle experiment and common transfer loop."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import time

import mujoco
import numpy as np

from controller.supervision.two_portable import ARMS, DIRECTIONS, PortablePair
from experiments import authority, authority_v2, matched_host
from experiments.matched_native import dump, frozen_runtime, source_hash
from experiments.role_equivalence import host_manifest
from experiments.transfer import smooth_fraction
from protocol.host_gate import GateStopped
from sim.g0_probe import integration_state


def digest(state):
    return hashlib.sha256(state.astype("<f8").tobytes()).hexdigest()


def loaded_side(direction):
    return direction.split("-to-")[0]


def measure(rows, failure, weight, cfg, matrix, direction, commands):
    source = loaded_side(direction)
    target = direction.split("-to-")[1]
    directed = [{**r, "right_fz_n": r[source+"_fz_n"], "left_fz_n": r[target+"_fz_n"],
                 "right_resultant_n": r[source+"_resultant_n"]} for r in rows]
    stats = authority.metrics(directed, failure, weight, cfg)
    stats["loaded_peak_resultant_n"] = stats.pop("right_peak_resultant_n")
    stats["loaded_peak_normal_n"] = stats.pop("right_peak_normal_n")
    stats.pop("saturated_samples")
    lo, hi = cfg["window_steps_inclusive"]
    window = [r for r in rows if lo <= r["step"] <= hi]
    period = cfg["step_s"] * matrix["physics_steps_per_control"]
    for i, side in enumerate(authority_v2.SIDES):
        controls = [0.0, *(pair[i] for pair in commands)]
        changes = np.abs(np.diff(controls))
        stats[side+"_peak_resultant_n"] = max((r[side+"_resultant_n"] for r in window), default=None)
        stats[side+"_peak_normal_n"] = max((r[side+"_fz_n"] for r in window), default=None)
        stats[side+"_command_total_variation"] = float(changes.sum())
        stats[side+"_peak_slew_per_s"] = float(changes.max(initial=0.0)) / period
        stats[side+"_peak_abs_command"] = max(map(abs, controls))
    stats["peak_abs_pitch_rate_rad_s"] = max(abs(r["torso_pitch_rate_rad_s"]) for r in rows)
    return stats


def trial(state, setup_failure, cfg, matrix, identity, peer, record, *, inject=None, on_cycle=None):
    walker = authority_v2.plant()
    mujoco.mj_setState(walker.model, walker.data, state, mujoco.mjtState.mjSTATE_INTEGRATION)
    mujoco.mj_forward(walker.model, walker.data)
    direction, session = identity["direction"], identity["session_id"]
    step, seq = 0, 0
    commands = []
    rows = [authority_v2.sample(walker, 0, (0.0, 0.0))]
    weight = float(walker.weight_n)
    failure = setup_failure or authority.abort_reason(rows[0], cfg)
    if rows[0][loaded_side(direction)+"_fz_n"] < weight * cfg["min_initial_right_and_terminal_left_normal_fraction_weight"]:
        failure = failure or "missing initial stance"
    try:
        while not failure and step < cfg["transfer_steps"] + cfg["end_hold_steps"]:
            seq += 1
            obs = walker.observation(session, seq, time.monotonic_ns())
            entry = {**identity, "seq": seq, "first_step": step + 1, "observation": obs}
            def advance(pair):
                nonlocal step, failure
                commands.append(tuple(pair))
                for _ in range(matrix["physics_steps_per_control"]):
                    step += 1
                    fraction = smooth_fraction(step, cfg["transfer_steps"])
                    walker.transfer_step(authority_v2.movement(fraction, direction), cfg["flexion_rad"], pair)
                    rows.append(authority_v2.sample(walker, step, pair))
                    failure = authority.abort_reason(rows[-1], cfg)
                    if failure:
                        break
            peer.last_reply = None
            try:
                if inject:
                    inject(peer, seq, obs)
                peer.cycle(obs, advance)
                entry["applied"] = commands[-1]
            except (GateStopped, OSError) as exc:
                failure = str(exc)
                entry.update(applied=None, stop=failure)
            entry.update(last_step=step, decision=json.loads(peer.last_reply) if peer.last_reply else None)
            record(entry)
            if on_cycle:
                on_cycle(entry, rows[-1], walker)
            if failure and "host deadline" in failure:
                raise GateStopped(f"{session} cycle {seq}: {failure}")
    finally:
        peer.close()
    return rows, {**identity, **measure(rows, failure, weight, cfg, matrix, direction, commands),
                  "initial_state_sha256": digest(state), "final_state_sha256": digest(integration_state(walker)),
                  "attempted": seq, "approved": len(commands), "steps": step}


def compare(trials, matrix, step_s):
    offsets, reps = matrix["root_x_velocity_offsets_m_s"], range(1, matrix["repeats"]+1)
    by = {(t["direction"], t["offset_m_s"], t["repeat"], t["arm"]): t for t in trials}
    expected = {(d, o, r, a) for d in DIRECTIONS for o in offsets for r in reps for a in ARMS}
    if by.keys() != expected or len(by) != len(trials):
        raise ValueError("incomplete or duplicated two-ankle matrix")
    pairs, repeated, matched = [], True, True
    tol = matrix["repeat_tolerance_si"]
    for d in DIRECTIONS:
        for o in offsets:
            matched &= len({by[d,o,r,a]["initial_state_sha256"] for r in reps for a in ARMS}) == 1
            for a in ARMS:
                first = by[d,o,1,a]
                for r in reps:
                    for k, v in first.items():
                        if k in ("session_id","repeat"):
                            continue
                        other = by[d,o,r,a][k]
                        repeated &= (abs(other-v) <= tol if isinstance(v, float) else other == v)
            for r in reps:
                x = by[d,o,r,"X2"]
                for a in ("L2","X2-ablation"):
                    b = by[d,o,r,a]
                    eligible = bool(x["completed"] and b["completed"] and
                                    x["initial_state_sha256"] == b["initial_state_sha256"])
                    rules, delta = {}, {}
                    if eligible:
                        for k, v in x.items():
                            if isinstance(v, (float, int)) and not isinstance(v, bool) and k not in ("repeat","offset_m_s"):
                                delta[k] = v - b[k]
                        rules = {
                            "meaningful_peak_drop": delta["loaded_peak_resultant_n"] <= -matrix["peak_effect_fraction_weight"]*x["weight_n"],
                            "integral": delta["normal_excess_integral_n_s"] <= tol,
                            "duration": delta["normal_excess_duration_s"] <= step_s + tol,
                            "support": all(delta[k] <= tol for k in (*authority.SUPPORT_METRICS, "rms_support_z_n")),
                            "body": delta["peak_abs_pitch_rad"] <= 0.05 and delta["min_com_z_m"] >= -0.025,
                            "command_bounds": all(t[s+"_peak_abs_command"] <= matrix["max_abs_command"]+tol and
                                                  t[s+"_peak_slew_per_s"] <= matrix["slew_limit_per_s"]+tol
                                                  for t in (x,b) for s in authority_v2.SIDES)}
                    pairs.append({"direction":d, "offset_m_s":o, "repeat":r, "baseline":a,
                                  "eligible":eligible, "rules":rules, "x2_minus_baseline":delta,
                                  "combined":eligible and all(rules.values())})
    return {"matched": bool(matched), "repeatable": bool(repeated), "paired_comparisons": pairs}


def config():
    matrix = json.loads(matched_host.MATRIX.read_bytes())
    cfg = matched_host.shape_config(matrix)
    cfg["step_s"] = float(authority_v2.plant().model.opt.timestep)
    cfg["right_normal_capacity_fraction_weight"] = matrix["right_normal_envelope_fraction"]["restricted"]
    return cfg, matrix


def run(out, condition, native=False):
    frozen_runtime(p1=True)
    cfg, matrix = config()
    out.mkdir(parents=True, exist_ok=False)
    sources = [Path(__file__), Path(authority_v2.__file__), Path("controller/supervision/two_portable.py"),
               matched_host.MATRIX, Path("experiments/v2-matched-protocol.md"), Path("experiments/v2-runtime-v1.json")]
    if native:
        from protocol.two_guest import verify_freeze
        verify_freeze()
        sources.append(Path("experiments/two-native-v1.json"))
    dump(out/"manifest.json", {"mode":"NATIVE-QNX" if native else "HOST-ONLY", "setup":"HOST-ONLY",
        "host_conditions":host_manifest(condition), "git_head":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
        "mujoco":mujoco.mj_versionString(), "input_sha256":{str(p.name): source_hash(p) for p in sources}})
    trials = []
    with gzip.open(out/"cycles.jsonl.gz", "wt", encoding="utf-8") as cycles, gzip.open(out/"substeps.csv.gz","wt",newline="") as steps:
        writer = None
        for d in DIRECTIONS:
            for index, offset in enumerate(matrix["root_x_velocity_offsets_m_s"]):
                for rep in range(1,matrix["repeats"]+1):
                    state, _, failure = authority_v2.condition(cfg, d, offset)
                    states = out / "states"
                    states.mkdir(exist_ok=True)
                    np.save(states / f"{d}-{index}-{rep}.npy", state, allow_pickle=False)
                    for arm in ARMS:
                        session = f"two-{'q' if native else 'h'}-{d}-{index}-{rep}-{arm}"
                        identity = dict(session_id=session, direction=d, offset_m_s=offset, repeat=rep, arm=arm)
                        try:
                            weight = float(authority_v2.plant().weight_n)
                            if native:
                                from protocol.two_guest import open_pair
                                peer = open_pair(session, arm, d, weight, out)
                            else:
                                peer = PortablePair(session, arm, d, weight)
                            rows, result = trial(state, failure, cfg, matrix, identity, peer,
                                lambda entry: cycles.write(json.dumps(entry, separators=(",", ":"), allow_nan=False)+"\n"))
                        except Exception as exc:
                            dump(out/"interruption.json", {**identity, "completed_runs":len(trials), "error":str(exc)})
                            raise
                        if writer is None:
                            writer = csv.DictWriter(steps, fieldnames=[*identity, *rows[0]])
                            writer.writeheader()
                        writer.writerows({**identity, **row} for row in rows)
                        trials.append(result)
                        print(len(trials), session, result["termination"], flush=True)
    results = compare(trials, matrix, float(authority_v2.plant().model.opt.timestep))
    dump(out/"results.json", {**results, "trials":trials})
    return 0 if results["matched"] and results["repeatable"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--owner-condition", required=True)
    parser.add_argument("--native", action="store_true")
    args = parser.parse_args()
    raise SystemExit(run(args.directory, args.owner_condition, args.native))
