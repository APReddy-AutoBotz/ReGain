"""Independently reconcile native decisions, actual MuJoCo rows, endpoints and matched scores."""

import argparse
import base64
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
from itertools import groupby
import json
import math
from pathlib import Path
import re
import subprocess

import mujoco
import numpy as np

from experiments import authority, matched_host
from experiments.transfer import TransferWalker
from protocol.observation import validate_observation
from sim.g0_probe import integration_state

IDS = ("stage", "offset_m_s", "repeat", "profile", "arm", "session_id", "conditioning_id")
PROD_SHA = "cde51a94a7012e8897bebed0538700bd2720b8772e2b4c536d54286d4060c365"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def same(x, y, what, tol=1e-8):
    if isinstance(x, (float, int)) and not isinstance(x, bool) and isinstance(y, (float, int)) and not isinstance(y, bool):
        require(math.isclose(x, y, rel_tol=0, abs_tol=tol), f"{what}: {x!r} differs from {y!r}")
    else:
        require(x == y, f"{what}: {x!r} differs from {y!r}")


def json_lines(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        for item in stream:
            yield json.loads(item)


def physical(row):
    values = {k: float(v) for k, v in row.items() if k not in IDS and k != "finite_state"}
    require(row["finite_state"] in ("True", "False"), "invalid finite-state flag")
    values["finite_state"] = row["finite_state"] == "True"
    return values


def compare_observation(obs, row):
    validate_observation(obs)
    for value, column in ((obs["sim_time_s"], "sim_time_s"), (obs["torso_pitch_rad"], "torso_pitch_rad"),
                          (obs["pitch_rate_rad_s"], "torso_pitch_rate_rad_s"), (obs["com_xz_m"][0], "com_x_m"),
                          (obs["com_xz_m"][1], "com_z_m"), (obs["com_velocity_xz_m_s"][0], "com_velocity_x_m_s"),
                          (obs["com_velocity_xz_m_s"][1], "com_velocity_z_m_s")):
        same(value, row[column], column)
    for side in ("left", "right"):
        limb = obs[side]
        for field, col in (("position_rad","ankle_rad"), ("velocity_rad_s","ankle_rad_s"),
                           ("normal_force_n","fz_n"), ("resultant_force_n","resultant_n")):
            same(limb[field], row[f"{side}_{col}"], f"{side}/{field}")
        for v, axis in zip(limb["ground_force_vector_n"], "xyz", strict=True):
            same(v, row[f"{side}_f{axis}_n"], f"{side} force {axis}")
        same(limb["contact"], row[f"{side}_contacts"] > 0, side + " contact")


def raw_metrics(rows, controls, cfg, m, step_s, summary):
    weight = summary["weight_n"]
    lo, hi = cfg["window_steps_inclusive"]
    finite = [row for row in rows if all(math.isfinite(v) for v in row.values())]
    window = [row for row in finite if lo <= row["step"] <= hi]
    dwell = rows[-cfg["terminal_dwell_steps"]:]
    horizon = cfg["transfer_steps"] + cfg["end_hold_steps"]
    complete = not summary["failure"] and len(rows) == horizon + 1 and all(
        r["left_fz_n"] >= weight * cfg["min_initial_right_and_terminal_left_normal_fraction_weight"] and
        r["left_fz_n"] + r["right_fz_n"] >= weight * cfg["min_terminal_total_normal_fraction_weight"] and
        abs(r["torso_pitch_rad"]) <= cfg["max_terminal_abs_pitch_rad"] and
        abs(r["torso_pitch_rate_rad_s"]) <= cfg["max_terminal_abs_pitch_rate_rad_s"] for r in dwell)
    cap = weight * m["right_normal_envelope_fraction"][summary["profile"]]
    excess = [max(0, r["right_fz_n"] - cap) for r in window]
    change = [abs(b-a) for a,b in zip([0.0, *controls], controls)]
    rms = lambda v: math.sqrt(math.fsum(x*x for x in v)/len(v)) if v else None
    metrics = {"completed": complete, "termination": summary["failure"] or ("completed" if complete else "terminal dwell failed"),
               "samples": len(rows), "window_samples": len(window), "weight_n": weight, "envelope_n": cap,
               "right_peak_resultant_n": max((math.hypot(*(r[f"right_f{a}_n"] for a in "xyz")) for r in window), default=None),
               "right_peak_normal_n": max((r["right_fz_n"] for r in window), default=None),
               "normal_excess_peak_n": max(excess, default=None), "normal_excess_integral_n_s": math.fsum(excess)*step_s,
               "normal_excess_duration_s": sum(x > 0 for x in excess)*step_s,
               "peak_abs_pitch_rad": max((abs(r["torso_pitch_rad"]) for r in finite), default=None),
               "peak_abs_pitch_rate_rad_s": max((abs(r["torso_pitch_rate_rad_s"]) for r in rows
                                                 if math.isfinite(r["torso_pitch_rate_rad_s"])), default=None),
               "min_com_z_m": min((r["com_z_m"] for r in finite), default=None),
               "saturated_samples": sum(abs(r["left_ctrl"]) >= 1 for r in rows),
               "command_total_variation": math.fsum(change), "peak_abs_command": max(map(abs,controls),default=0),
               "peak_slew_per_s": max(change,default=0)/(step_s*m["physics_steps_per_control"]),
               "at_study_bound_updates": sum(abs(c) >= m["max_abs_command"]-1e-12 for c in controls)}
    for axis in ("x_n","z_n","y_nm"):
        val = [r["support_"+axis] for r in finite]
        metrics["peak_abs_support_"+axis] = max(map(abs,val),default=None)
        metrics["rms_support_"+axis] = rms(val)
    for k,v in metrics.items():
        same(v, summary[k], summary["session_id"]+"/"+k)
    return metrics


def audit_session(summary, rows, requests, counts, matrix, cfg, step_s):
    sid = summary["session_id"]
    setup = summary["stage"] == "conditioning"
    every = matrix["physics_steps_per_control"]
    valid_ready = {"type":"READY", "version":1, "generation":1, "session_id":sid, "arm":summary["arm"]}
    if summary["ready"] is not None or requests:
        same(summary["ready"], valid_ready, sid + " ready")
    roles = {}
    for entry in summary["native_diagnostics"]:
        if entry.startswith("role="):
            datum = dict(field.split("=", 1) for field in entry.split())
            roles[datum["role"]] = datum
    if summary["completed"]:
        require(summary["channel_exit"] == 0 and set(roles) == {"ingress", "supervisor", "policy", "dispatch"}, sid+" native roles or exit")
        expected_levels = {"supervisor":10,"policy":8,"ingress":9,"dispatch":9}
        for role,level in expected_levels.items():
            entry = roles[role]
            require(entry["fifo"] == entry["scheduler"] == "1" and
                    all(int(entry[k]) == level for k in ("requested","assigned","effective")) and
                    entry["set_error"] == entry["get_error"] == "0", sid+" "+role)
        require("service_decision seq=1 channel=fixed assigned=10 effective=10" in summary["native_diagnostics"], sid+" missing supervisor priority")
    for i,row in enumerate(rows):
        same(row["step"],i,sid+" physics index")
        same(row["sim_time_s"]-rows[0]["sim_time_s"], i*step_s,sid+" physics time")
        same(row["transfer_time_s"],i*step_s,sid+" relative physics time")
        for side in ("left","right"):
            if all(math.isfinite(row[f"{side}_f{a}_n"]) for a in "xyz"):
                same(math.hypot(*(row[f"{side}_f{a}_n"] for a in "xyz")),row[f"{side}_resultant_n"],sid+" resultant")
    cursor = 0
    controls = []
    previous_guest = previous_token = previous_end = -1
    for n,record in enumerate(requests,1):
        obs = record["observation"]
        require(record["first_step"] == cursor+1 and record["seq"] == obs["seq"] == n and
                obs["session_id"] == sid and record["session_id"] == sid, sid+" request identity or range")
        compare_observation(obs,rows[cursor])
        token = int(obs["host_sent_monotonic_ns"])
        start,end = record["host_cycle_start_ns"],record["host_cycle_end_ns"]
        require(previous_token < token <= start <= end and previous_end <= start, sid+" host clock")
        previous_token,previous_end = token,end
        if record["status"] == "STOP":
            require(n == len(requests) and record["last_step"] == cursor and record["host_gate_enter_ns"] is None and
                    record["approved_command"] is None,sid+" unauthorized advance")
            counts["stopped_requests"] += 1
            continue
        reply = record["native_reply"]
        require(record["status"] == "APPROVED" and reply["type"] == "DECISION" and reply["version"] == reply["generation"] == 1 and
                reply["seq"] == n and reply["session_id"] == sid and reply["host_sent_monotonic_ns"] == str(token) and
                reply["status"] == "APPROVED" and reply["reason"] == "OK",sid+" native approval identity")
        received,decided = int(reply["received_ns"]),int(reply["decided_ns"])
        require(0 < received <= decided and previous_guest <= received and decided-received < 250000000, sid+" guest clock/deadline")
        previous_guest = decided
        gate_time = record["host_gate_enter_ns"]
        require(start <= gate_time <= end and gate_time-start <= matrix["host_watchdog_ns"],sid+" host approval clock")
        command = reply["ankle_ctrl"]
        same(command,record["approved_command"],sid+" accepted value",0)
        require(abs(command) <= matrix["max_abs_command"] and abs(command-(controls[-1] if controls else 0.0)) <=
                matrix["slew_limit_per_s"]*every*step_s+1e-12,sid+" command limits")
        controls.append(command)
        if setup:
            same(command,0.0,sid+" setup command",0)
        stop = record["last_step"]
        require(cursor < stop <= cursor+every,sid+" approved interval")
        if stop-cursor < every:
            require(record["failure"] and n == len(requests),sid+" unaccounted partial interval")
        for k in range(cursor+1,stop+1):
            same(rows[k]["left_ctrl"],command,sid+" observed actuator",0)
        cursor = stop
    require(cursor == len(rows)-1 == summary["physics_steps"] and len(rows)==summary["samples"],sid+" step accounting")
    require(len(controls)==summary["approved"] and len(requests)==summary["attempted"],sid+" approval accounting")
    counts["conditioning" if setup else "scored"].update(sessions=1,physics_steps=cursor,approved=len(controls),attempted=len(requests))
    if setup:
        require(summary["completed"] == (not summary["failure"] and cursor == cfg["setup_ramp_steps"]+cfg["setup_hold_steps"]),sid+" setup horizon")
    else:
        return raw_metrics(rows,controls,cfg,matrix,step_s,summary)


def pair_audit(trials, reported, matrix, dt):
    by = {(t["profile"],t["offset_m_s"],t["repeat"],t["arm"]):t for t in trials}
    expected = {(p,o,i,a) for p in matrix["right_normal_envelope_fraction"] for o in matrix["root_x_velocity_offsets_m_s"]
                for i in range(1,matrix["repeats"]+1) for a in matrix["arms"]}
    require(set(by) == expected and len(trials) == len(expected),"incomplete or duplicate scored design")
    counts = defaultdict(lambda: {"total":0,"eligible":0,"all_rules":0,"rule_pass_counts":Counter(),"delta_ranges":{}})
    pairs = {(p["profile"],p["offset_m_s"],p["repeat"],p["baseline"]):p for p in reported["paired_comparisons"]}
    n = 0
    for (profile,offset,repeat,arm),c in by.items():
        if arm != "C":
            continue
        for base in matrix["comparison_baselines"]:
            b = by[profile,offset,repeat,base]
            pair = pairs[profile,offset,repeat,base]
            entry = counts[profile+"/"+base]
            entry["total"] += 1
            n += 1
            eligible = c["completed"] and b["completed"] and c["initial_state_sha256"] == b["initial_state_sha256"]
            same(eligible,pair["eligible"],"paired eligibility")
            same(c["termination"],pair["c_outcome"],"paired C outcome")
            same(b["termination"],pair["baseline_outcome"],"paired baseline outcome")
            if not eligible:
                require(not pair["across_metric_improvement"],"benefit reported for ineligible contrast")
                continue
            entry["eligible"] += 1
            delta = {key:c[key]-b[key] for key in matched_host.DELTAS}
            for k,v in delta.items():
                same(v,pair["c_minus_baseline"][k],k)
                region=entry["delta_ranges"].setdefault(k,[v,v])
                region[0],region[1]=min(region[0],v),max(region[1],v)
            tol=matrix["repeat_tolerance_si"]
            rules={"meaningful_peak_drop":delta["right_peak_resultant_n"] <= -matrix["peak_effect_fraction_weight"]*c["weight_n"],
                   "integral":delta["normal_excess_integral_n_s"] <= tol,
                   "duration":delta["normal_excess_duration_s"] <= dt+tol,
                   "support":all(delta[k] <= tol for k in (*authority.SUPPORT_METRICS,"rms_support_z_n")),
                   "body":delta["peak_abs_pitch_rad"]<=0.05 and delta["min_com_z_m"]>=-0.025,
                   "command_bounds":c["peak_abs_command"]<=matrix["max_abs_command"]+tol and
                                    c["peak_slew_per_s"]<=matrix["slew_limit_per_s"]+tol}
            same(rules,pair["rules"],"individual pair tests")
            same(all(rules.values()),pair["across_metric_improvement"],"combined pair test")
            entry["all_rules"] += int(all(rules.values()))
            entry["rule_pass_counts"].update({k:int(v) for k,v in rules.items()})
    require(n==len(pairs)==len(reported["paired_comparisons"]),"missing pair")
    for entry in counts.values():
        entry["profile_wide_effect"]=entry["all_rules"]==entry["total"]
    repeat_ok=True
    for (p,o,i,a),r in by.items():
        if i==1:
            continue
        ref=by[p,o,1,a]
        for k in (*matched_host.DELTAS,"completed","termination","samples","attempted","approved"):
            x,y=ref[k],r[k]
            if isinstance(x,float) and isinstance(y,float):
                repeat_ok &= abs(x-y)<=matrix["repeat_tolerance_si"]
            else:
                repeat_ok &= x==y
    same(repeat_ok,reported["repeatable_metrics"],"repeat tolerance")
    return dict(counts), repeat_ok


def audit(directory):
    manifest = json.loads((directory/"manifest.json").read_bytes())
    results = json.loads((directory/"results.json").read_bytes())
    matrix = json.loads(matched_host.MATRIX.read_bytes())
    same(manifest["matrix"],matrix,"frozen design")
    same(manifest["native_elf_sha256"],PROD_SHA,"production guest ELF")
    auditor_name = Path(__file__).resolve().relative_to(matched_host.REPO).as_posix()
    executing_auditor = hashlib.sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    for name,digest in manifest["input_sha256"].items():
        if name == auditor_name:
            # An evidence reader can be repaired after measurement. Authenticate
            # the exact original reader and record the new reader independently.
            frozen = subprocess.check_output(["git", "show", manifest["git_sha"] + ":" + name], cwd=matched_host.REPO)
            actual = hashlib.sha256(frozen.replace(b"\r\n", b"\n")).hexdigest()
        else:
            actual = hashlib.sha256((matched_host.REPO/name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        same(actual,digest,"input "+name)
    for name,digest in manifest["artifact_sha256"].items():
        same(matched_host.sha256(directory/name),digest,"artifact "+name)
    cfg = matched_host.shape_config(matrix)
    dt=manifest["physics_step_s"]
    same(dt,0.0025,"MuJoCo period")
    sessions = {t["session_id"]:t for t in [*results["conditioning"],*results["trials"]]}
    require(len(sessions)==130 and len(results["conditioning"])==10 and len(results["trials"])==120,"session design")
    expected_setups = {(o,r) for o in matrix["root_x_velocity_offsets_m_s"] for r in range(1,matrix["repeats"]+1)}
    require({(s["offset_m_s"],s["repeat"]) for s in results["conditioning"]} == expected_setups, "conditioning matrix")
    cached={}
    for item in json_lines(directory/"states.jsonl.gz"):
        buf=base64.b64decode(item["data_base64"],validate=True)
        digest=hashlib.sha256(buf).hexdigest()
        sid=item["conditioning_id"]
        require(sid not in cached and digest==item["sha256"]==sessions[sid]["snapshot_sha256"],"invalid setup snapshot")
        plant=TransferWalker(free_pitch=True)
        mujoco.mj_setState(plant.model,plant.data,np.frombuffer(buf,dtype="<f8").copy(),mujoco.mjtState.mjSTATE_INTEGRATION)
        mujoco.mj_forward(plant.model,plant.data)
        normalized=hashlib.sha256(integration_state(plant).astype("<f8").tobytes()).hexdigest()
        cached[sid]=(normalized,plant.observation("audit",1,1))
    require(set(cached)=={t["session_id"] for t in results["conditioning"]},"setup snapshots")
    counts={"conditioning":Counter(),"scored":Counter(),"stopped_requests":0}
    by_request=groupby(json_lines(directory/"requests.jsonl.gz"),key=lambda x:x["session_id"])
    pending=next(by_request,None)
    visited=set()
    repeated_physics = defaultdict(list)
    repeated_commands = defaultdict(list)
    with gzip.open(directory/"physics.csv.gz","rt",newline="",encoding="utf-8") as stream:
        for sid,group in groupby(csv.DictReader(stream),key=lambda x:x["session_id"]):
            require(sid in sessions and sid not in visited,"duplicate/untracked physics group")
            visited.add(sid)
            summary=sessions[sid]
            rows=[]
            for row in group:
                require(all(row[k]==str(summary[k]) for k in IDS),"physical trial identity")
                rows.append(physical(row))
            reqs=[]
            if pending and pending[0]==sid:
                reqs=list(pending[1])
                pending=next(by_request,None)
            if summary["stage"]=="scored":
                setup = sessions[summary["conditioning_id"]]
                same((setup["offset_m_s"],setup["repeat"]), (summary["offset_m_s"],summary["repeat"]), "conditioning block identity")
                digest,obs=cached[summary["conditioning_id"]]
                same(digest,summary["initial_state_sha256"],"restored trial state")
                if sessions[summary["conditioning_id"]]["completed"]:
                    compare_observation(obs,rows[0])
            audit_session(summary,rows,reqs,counts,matrix,cfg,dt)
            if summary["stage"] == "scored":
                key = (summary["profile"], summary["offset_m_s"], summary["arm"])
                physics_bytes = np.asarray([list(row.values()) for row in rows],dtype="<f8").tobytes()
                commands = [r["approved_command"] for r in reqs if r["status"] == "APPROVED"]
                repeated_physics[key].append(hashlib.sha256(physics_bytes).hexdigest())
                repeated_commands[key].append(hashlib.sha256(np.asarray(commands,dtype="<f8").tobytes()).hexdigest())
    require(visited==set(sessions) and pending is None,"unmatched request or trial groups")
    matched=all(len({t["initial_state_sha256"] for t in results["trials"] if t["offset_m_s"]==o})==1
                for o in matrix["root_x_velocity_offsets_m_s"])
    same(matched,results["matched_initial_states"],"initial state matching")
    pairs,repeat=pair_audit(results["trials"],results,matrix,dt)
    complete=sum(t["completed"] for t in results["trials"])
    setup_complete=sum(t["completed"] for t in results["conditioning"])
    same(results["status"],"PASS" if complete==120 and setup_complete==10 and repeat and matched else "FAIL","study disposition")
    passive = {}
    for profile in matrix["right_normal_envelope_fraction"]:
        refs = [t for t in results["trials"] if t["profile"] == profile and t["arm"] == "passive"]
        passive[profile] = {"complete":sum(t["completed"] for t in refs), "total":len(refs), "metric_ranges":{}}
        for key in matched_host.DELTAS:
            vals = [t[key] for t in refs if t["completed"] and t[key] is not None]
            passive[profile]["metric_ranges"][key] = [min(vals),max(vals)] if vals else None
    return {"audit":"PASS", "executing_auditor_sha256":executing_auditor,
            "measurement_auditor_sha256":manifest["input_sha256"][auditor_name],
            "study_status":results["status"], "passive_reference":passive,
            "bit_identical_physics_repeat_pairs":sum(len(set(v))==1 for v in repeated_physics.values()),
            "bit_identical_command_repeat_pairs":sum(len(set(v))==1 for v in repeated_commands.values()),
            "total_repeat_pairs":len(repeated_physics),"completed_scored":complete,"completed_conditioning":setup_complete,
            "matched_initial_states":matched,"repeatable_metrics":repeat,"reconciled":counts,
            "comparison_summary":pairs,"termination_counts":dict(Counter(t["termination"] for t in results["trials"]))}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    args=parser.parse_args()
    report=audit(args.directory)
    (args.directory/"audit.json").write_text(json.dumps(report,allow_nan=False,indent=2)+"\n",encoding="utf-8")
    print(report["audit"],report["study_status"],report["reconciled"])
