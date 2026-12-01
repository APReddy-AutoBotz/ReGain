"""T27 prospective two-commanded-ankle mechanical authority experiment (host only)."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess

import mujoco
import numpy as np

from controller.core.build_policy import library_path
from controller.core.policy import Policy
from experiments import authority
from experiments.g3_transport import V2_FREEZE
from experiments.matched_native import dump, frozen_runtime, source_hash
from experiments.role_equivalence import host_manifest
from experiments.transfer import TransferWalker, command_pulse, smooth_fraction
from protocol.roles import LimbRoles
from sim.g0_probe import integration_state


SPEC = Path(__file__).with_name("authority-v2.json")
SIDES = ("left", "right")
ARMS = [("reference",None,None),("passive",None,None)] + [
    (f"{side}-{level}", side, level) for side in SIDES for level in ("low","nominal","high")]


def plant():
    return TransferWalker(free_pitch=True, roles=LimbRoles.TWO)


def movement(fraction, direction):
    return fraction if direction == "right-to-left" else 1.0 - fraction


def sample(walker, step, commands):
    row = authority.measure_step(walker, step, commands[0])
    row["right_ctrl"] = commands[1]
    return row


def condition(cfg, direction, offset):
    walker = plant()
    count = cfg["setup_ramp_steps"] + cfg["setup_hold_steps"]
    rows, failure = [], None
    for step in range(1,count+1):
        flexion = cfg["flexion_rad"] * smooth_fraction(step, cfg["setup_ramp_steps"])
        walker.transfer_step(movement(0.0,direction), flexion, (0.0,0.0))
        row = sample(walker,step-count,(0.0,0.0))
        rows.append(row)
        failure = authority.abort_reason(row,cfg)
        if failure:
            failure = f"conditioning step {step}: {failure}"
            break
    if not failure:
        walker.data.joint("rootx").qvel[0] += offset
        mujoco.mj_forward(walker.model,walker.data)
    return integration_state(walker),rows,failure


def transfer(cfg, spec, direction, state, setup_failure, arm, pulse_side, level):
    walker = plant()
    mujoco.mj_setState(walker.model, walker.data, state, mujoco.mjtState.mjSTATE_INTEGRATION)
    mujoco.mj_forward(walker.model, walker.data)
    commands = (0.0,0.0)
    rows = [sample(walker,0,commands)]
    source = "right" if direction == "right-to-left" else "left"
    weight = float(walker.weight_n)
    reason = setup_failure or authority.abort_reason(rows[0],cfg)
    if rows[0][source+"_fz_n"] < weight * cfg["min_initial_right_and_terminal_left_normal_fraction_weight"]:
        reason = reason or "missing initial " + source + " stance"
    group = spec["control_substeps"]
    dt = float(walker.model.opt.timestep)
    policies = [Policy("A",side=side,weight_n=weight,envelope_fraction=cfg["right_normal_capacity_fraction_weight"],
                       period_s=group*dt) for side in SIDES]
    baseline = (0.0,0.0)
    for step in range(1,cfg["transfer_steps"]+cfg["end_hold_steps"]+1):
        if reason:
            break
        if arm != "passive" and (step-1) % group == 0:
            seq = 1+(step-1)//group
            obs = walker.observation("host-authority-v2",seq,seq)
            baseline = tuple(policy.propose(obs).command for policy in policies)
        applied = list(baseline)
        if pulse_side:
            index = SIDES.index(pulse_side)
            pulse = command_pulse(step,cfg["transfer_steps"],cfg["amplitudes"][level])
            target = max(-0.5,min(0.5,baseline[index]+pulse))
            applied[index] = max(commands[index]-2.0*dt,min(commands[index]+2.0*dt,target))
        commands = tuple(applied)
        fraction = smooth_fraction(step,cfg["transfer_steps"])
        walker.transfer_step(movement(fraction,direction),cfg["flexion_rad"],commands)
        rows.append(sample(walker,step,commands))
        reason = authority.abort_reason(rows[-1],cfg)
    # T15 names its loaded foot "right" and its destination foot "left".
    # Map just those directional inputs for the unchanged terminal and support scorer.
    metric_rows = rows
    if source == "left":
        metric_rows = [{**r,"right_fz_n":r["left_fz_n"],"left_fz_n":r["right_fz_n"],
                        "right_resultant_n":r["left_resultant_n"]} for r in rows]
    legacy = authority.metrics(metric_rows,reason,weight,cfg)
    keys = ("completed","termination","samples","window_samples","weight_n","peak_abs_pitch_rad","min_com_z_m",
            *authority.SUPPORT_METRICS)
    result = {k:legacy[k] for k in keys}
    lo,hi = cfg["window_steps_inclusive"]
    window = [r for r in rows if lo <= r["step"] <= hi]
    for side in SIDES:
        result[side+"_peak_resultant_n"] = max((r[side+"_resultant_n"] for r in window),default=None)
        result[side+"_peak_normal_n"] = max((r[side+"_fz_n"] for r in window),default=None)
        result[side+"_peak_abs_command"] = max(abs(r[side+"_ctrl"]) for r in rows)
        result[side+"_bound_samples"] = sum(abs(r[side+"_ctrl"]) >= 0.5-1e-12 for r in rows)
    return rows,result


def score(trials, spec, cfg):
    cells, directions_ok = [], set()
    tol = cfg["numerical_tolerance_si"]
    offsets = cfg["initial_root_x_velocity_offsets_m_s"]
    expected_count = len(offsets) * cfg["repeats"]
    by_key = {(t["direction"],t["offset_m_s"],t["repeat"],t["arm"]):t for t in trials}
    if len(by_key) != len(trials) or len(trials) != expected_count * len(ARMS) * len(spec["movements"]):
        raise ValueError("incomplete or duplicate T27 matrix")
    repeatable = True
    for direction in spec["movements"]:
        for offset in offsets:
            group = [t for t in trials if t["direction"]==direction and t["offset_m_s"]==offset]
            repeatable &= len({t["state_sha256"] for t in group}) == 1
            for arm,_,_ in ARMS:
                runs = [t for t in group if t["arm"]==arm]
                repeatable &= len(runs) == cfg["repeats"]
                baseline = runs[0]["metrics"]
                for repeat in runs[1:]:
                    for key, expected in baseline.items():
                        actual = repeat["metrics"][key]
                        if isinstance(expected, (float, np.floating)) and isinstance(actual, (float, np.floating)):
                            repeatable &= abs(actual - expected) <= tol
                        else:
                            repeatable &= actual == expected
        for side,opposite in (("left","right"),("right","left")):
            pairs=[]
            for offset in offsets:
                for rep in range(1,cfg["repeats"]+1):
                    low,mid,high = (by_key[direction,offset,rep,f"{side}-{level}"]["metrics"]
                                    for level in ("low","nominal","high"))
                    peak = opposite+"_peak_resultant_n"
                    delta = high[peak]-low[peak] if high[peak] is not None and low[peak] is not None else None
                    eligible = all(m["completed"] and m["window_samples"]==cfg["window_steps_inclusive"][1]-
                                   cfg["window_steps_inclusive"][0]+1 for m in (low,mid,high))
                    support_ok = body_ok = magnitude_ok = None
                    if eligible:
                        relieved,loaded = (high,low) if delta<0 else (low,high)
                        support_ok = all(relieved[k]<=loaded[k]+tol for k in authority.SUPPORT_METRICS)
                        body_ok = (relieved["peak_abs_pitch_rad"]<=loaded["peak_abs_pitch_rad"]+cfg["max_peak_pitch_degradation_rad"]
                                   and relieved["min_com_z_m"]>=loaded["min_com_z_m"]-cfg["max_com_z_drop_degradation_m"])
                        magnitude_ok = abs(delta)>=low["weight_n"]*cfg["min_effect_fraction_weight"]+tol
                    pairs.append({"offset_m_s":offset,"repeat":rep,"eligible":eligible,"observed_high_minus_low_n":delta,
                                  "window_samples_low_high":[low["window_samples"],high["window_samples"]],
                                  "support_ok":support_ok,"body_ok":body_ok,"magnitude_ok":magnitude_ok,
                                  "passes":bool(eligible and support_ok and body_ok and magnitude_ok)})
            signs = {np.sign(p["observed_high_minus_low_n"]) for p in pairs if p["eligible"]}
            passed = all(p["passes"] for p in pairs) and len(signs)==1 and 0 not in signs
            if passed:
                directions_ok.add(side)
            cells.append({"direction":direction,"ankle":side,"measured_foot":opposite,"pass":passed,"pairs":pairs})
    references = [t["metrics"]["completed"] for t in trials if t["arm"]=="reference"]
    return {"gate":"GO" if all(references) and repeatable and directions_ok==set(SIDES) else "NO-GO",
            "reference_completed":sum(references),"reference_total":len(references),
            "matched_and_repeatable":bool(repeatable),"cells":cells}


def run(out,owner_condition):
    frozen_runtime(p1=True)
    spec=json.loads(SPEC.read_bytes())
    cfg={**json.loads(authority.CONFIG.read_bytes()),**json.loads(authority.FREE_PITCH_CONFIG.read_bytes())}
    out.mkdir(parents=True,exist_ok=False)
    manifest={"stage":"B/T27","mode":"HOST-ONLY","roles":spec["roles"],"host_conditions":host_manifest(owner_condition),
              "git_head":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"mujoco":mujoco.mj_versionString(),
              "portable_policy_sha256":hashlib.sha256(library_path().read_bytes()).hexdigest(),
              "input_sha256":{p.name:source_hash(p) for p in (SPEC,Path(__file__),SPEC.with_name("authority-v2-protocol.md"),
                                 authority.CONFIG,authority.FREE_PITCH_CONFIG,V2_FREEZE)}}
    dump(out/"manifest.json",manifest)
    trials=[]
    with gzip.open(out/"substeps.csv.gz","wt",encoding="utf-8",newline="") as stream:
        writer=None
        for direction in spec["movements"]:
            for offset in cfg["initial_root_x_velocity_offsets_m_s"]:
                for rep in range(1,cfg["repeats"]+1):
                    identity={"direction":direction,"offset_m_s":offset,"repeat":rep}
                    state,setup,setup_failure=condition(cfg,direction,offset)
                    digest=hashlib.sha256(state.astype("<f8").tobytes()).hexdigest()
                    if writer is None:
                        writer=csv.DictWriter(stream,fieldnames=[*identity,"arm",*setup[0]])
                        writer.writeheader()
                    writer.writerows({**identity,"arm":"conditioning",**r} for r in setup)
                    for arm,side,level in ARMS:
                        rows,metrics=transfer(cfg,spec,direction,state,setup_failure,arm,side,level)
                        writer.writerows({**identity,"arm":arm,**r} for r in rows)
                        trials.append({**identity,"state_sha256":digest,"arm":arm,"metrics":metrics})
    result={**score(trials,spec,cfg),"trials":trials}
    dump(out/"results.json",result)
    print(result["gate"],result["reference_completed"],"/",result["reference_total"],flush=True)
    return 0 if result["gate"]=="GO" else 1


if __name__ == "__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("new_directory",type=Path)
    ap.add_argument("--owner-condition",required=True)
    args=ap.parse_args()
    raise SystemExit(run(args.new_directory,args.owner_condition))
