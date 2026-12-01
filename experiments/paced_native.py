"""T09 paced virtual-controller trials using independent host and native guest clocks."""
import argparse
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
import gzip
import hashlib
import json
import math
from pathlib import Path
import platform
import re
import subprocess
import sys
import time
import uuid

import mujoco

from experiments import authority
from experiments.g3_transport import native_command
from experiments.transfer import TransferWalker, smooth_fraction
from protocol.host_gate import GateStopped
from protocol.native_loop import NativeSession
from sim.g0_probe import integration_state

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "experiments/paced-v1.json"
STAGES = ("guest_decode_ns", "guest_register_guard_ns", "guest_policy_ns", "guest_proposal_guard_ns")
SAMPLES = ("release_lateness_ns", "host_validated_rtt_ns", "host_cycle_from_release_ns", "host_physics_ns",
           "guest_service_ns", "inter_attempt_release_ns", "release_spacing_error_ns", *STAGES)


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def timeline(count, period, lead, attempt, *, clock=time.perf_counter_ns, sleep=time.sleep, stopped=None):
    """Absolute releases. Never launch a request for a release consumed by previous work."""
    origin = clock() + lead
    unavailable = 0
    skip = "SKIPPED_BUSY"
    rows = []
    for index in range(count):
        target = origin + index * period
        row = {"slot":index + 1, "planned_qpc_ns":target, "deadline_qpc_ns":target + period}
        rows.append(row)
        if stopped:
            row.update(status="UNATTEMPTED_AFTER_STOP", reason=stopped)
            continue
        if target < unavailable:
            row.update(status=skip)
            continue
        current = clock()
        while current < target:
            sleep((target - current) / 1e9)
            current = clock()
        if current >= target + period:
            row.update(status="SKIPPED_WAKE", woke_qpc_ns=current)
            unavailable, skip = current, "SKIPPED_WAKE"
            continue
        row.update(release_qpc_ns=current, release_lateness_ns=current-target)
        attempt(row)
        unavailable, skip = clock(), "SKIPPED_BUSY"
        row["handler_return_qpc_ns"] = unavailable
        if row["status"] != "APPROVED":
            stopped = row["reason"]
        completed = row.get("callback_end_qpc_ns")
        approved = row.get("approval_qpc_ns")
        row["approval_miss"] = approved is None or approved >= row["deadline_qpc_ns"]
        row["soft_miss"] = (row["status"] != "APPROVED" or completed is None or completed >= row["deadline_qpc_ns"])
    return rows


def telemetry(path, session):
    """Keep the raw guest file. Use only unambiguous records from this native session."""
    parsed, duplicate, problems, metas = {}, set(), [], []
    roles, decisions = {}, []
    raw = path.read_bytes().decode("utf-8", errors="replace")
    for line in raw.splitlines():
        if line.startswith("role="):
            match = re.fullmatch(r"role=(\w+) fifo=(\d+) scheduler=(\d+) requested=(\d+) assigned=(\d+) "
                                 r"effective=(\d+) set_error=(\d+) get_error=(\d+)", line)
            if not match or match[1] in roles:
                problems.append("malformed or duplicate role snapshot")
                continue
            roles[match[1]] = dict(zip(("fifo","scheduler","requested","assigned","effective","set_error","get_error"),
                                       map(int, match.groups()[1:])))
        elif line.startswith("service_decision"):
            match = re.fullmatch(r"service_decision seq=1 channel=fixed assigned=(\d+) effective=(\d+)", line)
            if match:
                decisions.append(dict(zip(("assigned","effective"), map(int, match.groups()))))
            else:
                problems.append("malformed service priority snapshot")
        elif line.startswith("PACE "):
            try:
                numbers = [int(x) for x in line[5:].split(",")]
                if len(numbers)!=10 or not 1<=numbers[0]<=260 or any(x < -1 for x in numbers[1:5]) or any(x<0 for x in numbers[5:]):
                    raise ValueError
                seq = numbers[0]
                if seq in parsed:
                    duplicate.add(seq)
                parsed[seq] = dict(zip((*STAGES,"guest_frame_open_ns","guest_register_return_ns","guest_dispatch_ack_ns",
                                        "guest_cpu_open_ns","guest_cpu_close_ns"), numbers[1:]))
            except ValueError:
                problems.append("malformed stage record")
        elif line.startswith("PACE_META "):
            try:
                meta = dict(word.split("=",1) for word in line.split()[1:])
                if meta.pop("session")!=session:
                    raise ValueError
                metas.append({k:int(v) for k,v in meta.items()})
            except (ValueError, KeyError):
                problems.append("malformed or mismatched session metadata")
    for seq in duplicate:
        parsed.pop(seq, None)
    if duplicate:
        problems.append("duplicate stage sequence")
    meta = metas[0] if len(metas)==1 else {}
    if len(metas)!=1:
        problems.append("missing or ambiguous guest metadata")
    if meta.get("rows")!=len(parsed):
        problems.append("metadata count differs from usable stage rows")
    expected_roles = {"supervisor":10, "ingress":9, "dispatch":9, "policy":8}
    for role, expected in expected_roles.items():
        actual = roles.get(role, {})
        if (actual.get("fifo") != 1 or actual.get("scheduler") != 1 or actual.get("set_error") != 0 or
                actual.get("get_error") != 0 or any(actual.get(k) != expected for k in ("requested","assigned","effective"))):
            problems.append(f"{role} FIFO priority snapshot missing or outside fixture")
    if decisions != [{"assigned":10,"effective":10}]:
        problems.append("fixed service decision priority missing or outside fixture")
    return parsed, meta, roles, decisions, problems


def quantiles(values):
    sorted_values = sorted(values)
    result = {"n": len(sorted_values)}
    for key, fraction in (("p50",.5),("p95",.95),("p99",.99),("max",1)):
        result[key] = sorted_values[math.ceil(fraction*len(sorted_values))-1] if sorted_values else None
    return result


def summarize(rows):
    attempted = [r for r in rows if r["status"] in ("APPROVED","STOP")]
    soft = [r for r in attempted if r["soft_miss"]]
    approval_late = [r for r in attempted if r["approval_miss"]]
    skipped = [r for r in rows if r["status"].startswith("SKIPPED_")]
    hard = [r for r in attempted if r.get("stop_category") in ("host_timeout","guest_timeout")]
    stopped = [r for r in attempted if r["status"]=="STOP"]
    after = [r for r in rows if r["status"]=="UNATTEMPTED_AFTER_STOP"]
    def first(choices):
        return choices[0]["slot"] if choices else None
    return {
        "complete_stage_rows":sum(all(r.get(k,-1)>=0 for k in STAGES) for r in rows),
        "stage_value_count":sum(sum(r.get(k,-1)>=0 for k in STAGES) for r in rows),
        "scheduled":len(rows), "attempted":len(attempted), "approved":sum(r["status"]=="APPROVED" for r in rows),
        "counts":dict(Counter(r["status"] for r in rows)), "soft_misses":len(soft),
        "soft_miss_fraction_attempted":len(soft)/len(attempted) if attempted else None,
        "approval_misses":len(approval_late), "first_soft_miss_slot":first(soft),
        "first_approval_miss_slot":first(approval_late), "first_skipped_slot":first(skipped),
        "first_timeout_slot":first(hard), "first_stopped_slot":first(stopped),
        "hard_timeouts":len(hard), "stop_categories":dict(Counter(r.get("stop_category") for r in stopped)),
        "skipped":len(skipped), "unattempted_after_stop":len(after),
        "slots_without_on_time_completion":len(rows)-len(attempted)+len(soft),
        "scheduled_miss_fraction":(len(rows)-len(attempted)+len(soft))/len(rows) if rows else None,
        "physics_steps":sum(r.get("physics_steps",0) for r in rows),
        "metrics_ns":{metric:quantiles(r[metric] for r in rows if r.get(metric) is not None and r[metric]>=0)
                      for metric in SAMPLES},
    }


def trial(index, output, settings):
    output.mkdir(exist_ok=False)
    session = f"g3t09-{index}-{uuid.uuid4().hex}"
    condition = settings["chronological_load"][index-1]
    v3 = "preemption" in settings
    priority = settings["burner"]["priority_by_condition"].get(condition) if v3 else (8 if condition else None)
    loaded = priority is not None
    config = {**json.loads(authority.CONFIG.read_bytes()), **json.loads(authority.FREE_PITCH_CONFIG.read_bytes())}
    initial, failed = authority.condition(config, settings["root_x_velocity_offset_m_s"])
    plant = TransferWalker(free_pitch=True)
    mujoco.mj_setState(plant.model,plant.data,initial,mujoco.mjtState.mjSTATE_INTEGRATION)
    mujoco.mj_forward(plant.model,plant.data)
    state_hash = hashlib.sha256(integration_state(plant).astype("<f8").tobytes()).hexdigest()
    g_log = output/"guest.stderr.txt"
    clock = time.perf_counter_ns
    startup_reason, close_error, returncode = None,None,None
    peer, step, seq = None,0,0
    group = settings["physics_steps_per_approved"]

    def attempt(row):
        nonlocal step,seq
        seq += 1
        row.update(seq=seq, physics_steps=0, initial_step=step)
        sample = plant.observation(session,seq,clock())
        row["before"] = sample
        def advance(command):
            nonlocal step
            row["approval_qpc_ns"] = clock()
            row["host_validated_rtt_ns"] = row["approval_qpc_ns"] - row["request_qpc_ns"]
            row["applied_ctrl"] = command
            try:
                for _ in range(group):
                    next_step = step+1
                    plant.transfer_step(smooth_fraction(next_step, config["transfer_steps"]),config["flexion_rad"],command)
                    step = next_step
                    row["physics_steps"] += 1
                    if problem := authority.abort_reason(authority.measure_step(plant,step,command),config):
                        raise GateStopped(f"plant abort: {problem}")
            finally:
                row["callback_end_qpc_ns"] = clock()
                row["host_physics_ns"] = row["callback_end_qpc_ns"] - row["approval_qpc_ns"]
                if row["physics_steps"] == group:
                    row["host_cycle_from_release_ns"] = row["callback_end_qpc_ns"] - row["planned_qpc_ns"]
        try:
            row["request_qpc_ns"] = clock()
            decision = peer.cycle(sample,advance)
            row.update(status="APPROVED",decision=asdict(decision),guest_service_ns=decision.decided_ns - decision.received_ns)
        except (GateStopped,OSError,ValueError) as exc:
            reason = str(exc)
            if reason == "host deadline":
                category = "host_timeout"
            elif reason == "TIMEOUT":
                category = "guest_timeout"
            elif reason.startswith("plant abort"):
                category = "plant_abort"
            else:
                category = "gate_or_transport"
            observed = clock()
            row.update(status="STOP", reason=reason, stop_category=category, stop_observed_qpc_ns=observed,
                       request_to_observed_stop_ns=observed-row["request_qpc_ns"])
        row["after"] = plant.observation(session, seq+1, clock())

    with g_log.open("wb") as err:
        if failed:
            startup_reason = f"conditioning failed: {failed[1]}"
        else:
            try:
                command = native_command(session,settings["arm"],float(plant.weight_n),settings["envelope_fraction"],
                                         load=loaded,paced=True,p1=settings.get("transport") == "tcp",
                                         burner_priority=priority if v3 else None,
                                         original_p1=settings["id"] == "p1-paced-native-v2",
                                         transport=settings.get("transport", "stdio"))
                peer = NativeSession(command,session,settings["arm"],startup_timeout_s=settings["startup_timeout_s"],
                                     timeout_ns=settings["hard_watchdog_ns"],stderr=err,
                                     transport=settings.get("transport", "stdio"))
            except (GateStopped,OSError,ValueError) as exc:
                startup_reason = f"startup: {exc}"
        try:
            rows = timeline(settings["slots_per_trial"],settings["period_ns"],settings["ready_lead_ns"],
                            attempt,stopped=startup_reason)
        finally:
            if peer is not None:
                try:
                    peer.close()
                    returncode = peer.returncode
                except (OSError,subprocess.TimeoutExpired) as exc:
                    close_error = str(exc)
    guest, meta, roles, service_priority, problems = telemetry(g_log, session)
    for row in rows:
        if row.get("seq") in guest:
            row.update(guest[row["seq"]])
    previous = None
    for row in rows:
        if "seq" not in row:
            continue
        if previous is not None:
            gap = row["release_qpc_ns"] - previous["release_qpc_ns"]
            row["inter_attempt_release_ns"] = gap
            row["release_spacing_error_ns"] = abs(gap - (row["planned_qpc_ns"] - previous["planned_qpc_ns"]))
        previous = row
    actual_seq = {r["seq"] for r in rows if "seq" in r}
    if set(guest)-actual_seq:
        problems.append("guest rows outside host sequence")
    valid = [r for r in rows if r.get("guest_frame_open_ns",0) and r.get("guest_register_return_ns",0)]
    fraction = None
    if valid:
        wall = valid[-1]["guest_register_return_ns"]-valid[0]["guest_frame_open_ns"]
        cpu = valid[-1]["guest_cpu_close_ns"]-valid[0]["guest_cpu_open_ns"]
        if wall > 0 and 0 <= cpu <= wall:
            fraction = cpu/wall
    masks = all(meta.get(k)==1 for k in ("decode_mask","policy_mask","supervisor_mask","dispatch_mask"))
    load_qualified = (meta.get("loaded")==int(loaded) and masks and meta.get("worker_ok")==1 and
                      ((not loaded and meta.get("load_mask")==0 and meta.get("load_cpu")==0) or
                       (loaded and meta.get("load_mask")==1 and meta.get("load_policy")==2 and
                       meta.get("load_assigned")==priority and meta.get("load_effective")==priority and fraction is not None and
                       fraction>=settings["burner"]["minimum_qualified_cpu_fraction"])))
    report = {**summarize(rows),"trial":index,"loaded":loaded,"session":session,"state_sha256":state_hash,
              "startup_failure":startup_reason,"native_channel_exit":returncode,"close_error":close_error,
              "guest_meta":meta,"role_readbacks":roles,"service_priority":service_priority,"telemetry_problems":problems,"unmatched_host_requests":sorted(actual_seq-set(guest)),
              "missing_stage_values":{k:sum(r.get(k,-1)<0 for r in rows if r.get("seq")) for k in STAGES},
              "load_fraction_one_cpu":fraction,"condition_qualified":load_qualified and not problems,
              "condition":condition, "requested_burner_priority":priority}
    with gzip.open(output/"slots.jsonl.gz","wt",encoding="utf-8") as stream:
        for row in rows: stream.write(json.dumps(row,allow_nan=False,separators=(",",":"))+"\n")
    write_json(output/"result.json",report)
    return report


def read_rows(directory):
    with gzip.open(directory/"slots.jsonl.gz","rt",encoding="utf-8") as source:
        return [json.loads(line) for line in source]


def collect(output, settings):
    output.mkdir(parents=True,exist_ok=False)
    tcp = settings.get("transport") == "tcp"
    v3 = "preemption" in settings
    revision = "paced-v3" if v3 else "paced-v2"
    runtime = ROOT/"experiments"/("p1-1-runtime-v1.json" if v3 else ("p1-runtime-v1.json" if tcp else "g3-runtime-v1.json"))
    files = [
        PROTOCOL.with_name(revision + ".json") if tcp else PROTOCOL, Path(__file__),
        ROOT/"experiments"/(revision + "-protocol.md" if tcp else "paced-protocol.md"), ROOT/"experiments/g3_transport.py",
        ROOT/"scripts/build-qnx-paced.sh", ROOT/"controller/qnx/paced_instrumentation.cpp", runtime,
        ROOT/"protocol/native_loop.py", ROOT/"protocol/host_gate.py", ROOT/"protocol/observation.py",
        ROOT/"protocol/qnx_ssh_session.py", ROOT/"experiments/authority.py", ROOT/"experiments/transfer.py",
        ROOT/"sim/walker.py", ROOT/"sim/third_party/dm_control/walker.xml",authority.CONFIG,authority.FREE_PITCH_CONFIG,
        ROOT/"build/qnx/regain-loop-paced",
    ]
    frozen = json.loads(runtime.read_bytes())
    actual = digest(files[-1])
    if frozen["guest_elf_sha256"]["regain-loop-paced"] != actual:
        raise ValueError("measurement ELF differs from the runtime freeze")
    meta = {"protocol_id":settings["id"],"started_utc":datetime.now(timezone.utc).isoformat(),
            "git_head":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
            "git_branch":subprocess.check_output(["git","branch","--show-current"],cwd=ROOT,text=True).strip(),
            "python":platform.python_version(),"mujoco":mujoco.mj_versionString(),
            "host_clock":time.get_clock_info("perf_counter").implementation,
            "host_resolution_s":time.get_clock_info("perf_counter").resolution,
            "host_watchdog_clock":time.get_clock_info("monotonic").implementation,
            "guest_clock":"CLOCK_MONOTONIC; worker CLOCK_THREAD_CPUTIME_ID",
            "working_sha256":{str(p.resolve().relative_to(ROOT).as_posix()):digest(p) for p in files},
            "trials":[]}
    write_json(output/"manifest.json",meta)
    trials, pools = [], {key: [] for key in settings["chronological_load"]}
    for i, load in enumerate(settings["chronological_load"],1):
        directory = output/f"trial-{i:02}"
        command = [sys.executable,"-m","experiments.paced_native",str(directory),"--trial",str(i)]
        if tcp:
            command.append("--v3" if v3 else "--tcp")
        try:
            p = subprocess.run(command,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                               timeout=settings["outer_trial_timeout_s"])
            code, out, err = p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired as exc:
            code, out, err = 124,exc.stdout or b"",(exc.stderr or b"")+b"\nouter trial deadline\n"
        directory.mkdir(exist_ok=True)
        (directory/"host.stderr.txt").write_bytes(err)
        (directory/"host.stdout.txt").write_bytes(out)
        result_path = directory/"result.json"
        if result_path.exists():
            result=json.loads(result_path.read_bytes())
            pools[load].extend(read_rows(directory))
        else:
            # No stage/physics totals can be inferred after loss of the trial recorder.
            result={"trial":i,"condition":load,"loaded":load != "idle" if v3 else load,"scheduled":settings["slots_per_trial"],"unobserved":True,
                    "host_process_exit":code,"reason":"host trial terminated before recording completed"}
            write_json(result_path,result)
        trials.append(result)
        meta["trials"].append({"index":i,"load":load,"exit":code,"result_sha256":digest(result_path)})
        write_json(output/"manifest.json",meta)
        print(f"trial {i} load={load} attempted={result.get('attempted')} approved={result.get('approved')}"
              f" soft_misses={result.get('soft_misses')} skipped={result.get('skipped')} hard={result.get('hard_timeouts')}",flush=True)
    grouped={}
    for load, rows in pools.items():
        participants=[t for t in trials if t["condition"]==load]
        pool=summarize(rows)
        # Slot numbers restart in each trial. Each result retains its first affected slot.
        for key in [name for name in pool if name.startswith("first_")]: del pool[key]
        pool.update(planned_trials=len(participants), planned_slots=len(participants)*settings["slots_per_trial"],
                    unobserved_slots=len(participants)*settings["slots_per_trial"]-len(rows),
                    qualified_trials=sum(bool(t.get("condition_qualified")) for t in participants),
                    startup_failures=sum(bool(t.get("startup_failure")) for t in participants),
                    per_trial_load_fraction=[t.get("load_fraction_one_cpu") for t in participants])
        on_time = len(rows)-pool["slots_without_on_time_completion"]
        pool["on_time_slots_min"] = on_time
        pool["on_time_slots_max"] = on_time+pool["unobserved_slots"]
        label = load if v3 else ("loaded" if load else "idle")
        pool["nfr_02"] = "PASS" if on_time == pool["planned_slots"] else "FAIL"
        pool["valid_service_measurement"] = all(
            t.get("condition_qualified") and t.get("native_channel_exit") == 0
            and t["guest_meta"].get("native_rc") == 0 and t["guest_meta"].get("overflow") == 0
            and not t["unmatched_host_requests"] and not any(t["missing_stage_values"].values())
            and not t["close_error"] and t["attempted"] > 0 and t["attempted"] == t["approved"]
            and t["metrics_ns"]["guest_service_ns"]["n"] == t["approved"] for t in participants)
        grouped[label]=pool
    known=[t for t in trials if not t.get("unobserved")]
    states={t.get("state_sha256") for t in known}
    complete= len(known)==len(trials) and len(states)==1 and all(
        t.get("native_channel_exit")==0 and t["guest_meta"].get("native_rc")==0
        and t["guest_meta"].get("overflow")==0 and not t["telemetry_problems"] and not t["unmatched_host_requests"]
        and not any(t["missing_stage_values"].values()) and t["condition_qualified"] and not t["startup_failure"]
        and not t["close_error"] and t["attempted"]>0 and not t["counts"].get("STOP")
        for t in known)
    observed_misses = sum(pool["slots_without_on_time_completion"] for pool in grouped.values())
    all_deadlines = "FAIL" if observed_misses else ("PASS" if complete else "UNVERIFIED")
    summary={"status":"MEASURED" if complete else "PARTIAL","all_scheduled_deadlines_met":all_deadlines,"per_condition":grouped,
             "matched_initial_state": len(known)==len(trials) and len(states)==1,
             "initial_state_sha256":sorted(states),"trial_results":[f"trial-{i:02}/result.json" for i in range(1,len(trials)+1)]}
    if v3:
        idle, below = (grouped[c]["metrics_ns"]["guest_service_ns"]["p99"] for c in ("idle", "below"))
        eligible = len(states) == 1 and all(grouped[c]["valid_service_measurement"] and
                                            grouped[c]["qualified_trials"] == 3 for c in ("idle","below"))
        rules = settings["preemption"]
        within_ms = below is not None and below <= rules["max_below_p99_ns"]
        within_ratio = below is not None and idle is not None and below <= rules["max_ratio_to_idle_p99"] * idle
        summary["T25"] = {"status":("PASS" if within_ms and within_ratio else "FAIL") if eligible else "BLOCKED",
                          "idle_p99_ns":idle,"below_p99_ns":below,"absolute_limit_met":within_ms,
                          "relative_limit_met":within_ratio,"qualified_comparison":eligible}
    write_json(output/"summary.json",summary)
    render_report(output, summary, trials)
    meta["ended_utc"]=datetime.now(timezone.utc).isoformat()
    write_json(output/"manifest.json",meta)
    print(summary["status"],flush=True)
    return 0 if complete else 1


def render_report(output, summary, trials):
    lines = ["# Paced native controller results", "",
             f"Evidence collection **{summary['status']}**. All 10 ms scheduled deadlines met **{summary['all_scheduled_deadlines_met']}**.",
             "", "Each trial scheduled 260 releases. Guest and host times use independent clocks.", "",
             "| Trial | Guest load | Sent | Approved | Late/failed attempts | Skipped | After STOP | Hard timeouts | First late / skipped / timeout slot | Load CPU |",
             "|---:|---|---:|---:|---:|---:|---:|---:|---|---:|"]
    def display(value):
        return "—" if value is None else str(value)
    for t in trials:
        first = " / ".join(display(t.get(k)) for k in ("first_soft_miss_slot","first_skipped_slot","first_timeout_slot"))
        fraction = t.get("load_fraction_one_cpu")
        cells = [t["trial"], t["condition"] if isinstance(t["condition"],str) else ("loaded" if t["loaded"] else "idle"),
                 *(display(t.get(k)) for k in ("attempted","approved","soft_misses","skipped","unattempted_after_stop","hard_timeouts")),
                 first, f"{fraction:.1%}" if fraction is not None else "—"]
        lines.append("| " + " | ".join(map(str,cells)) + " |")
    for label, pool in summary["per_condition"].items():
        lines += ["", f"## {label.capitalize()}", "", f"NFR-02 **{pool['nfr_02']}**.", "",
                  f"{pool['attempted']} attempted requests produced {pool['physics_steps']} physics substeps. "
                  f"{pool['complete_stage_rows']} requests have all four guest stage timings. "
                  f"{pool['qualified_trials']} of {pool['planned_trials']} trials met load and affinity checks.", "",
                  f"{pool['soft_misses']} of {pool['attempted']} attempts missed their completion deadline. "
                  f"{pool['slots_without_on_time_completion']} of {pool['scheduled']} observed slots lacked an on-time completion. "
                  f"{pool['unobserved_slots']} of {pool['planned_slots']} scheduled slots lacked a recorder outcome.", "",
                  "| Metric (ms) | Samples | p50 | p95 | p99 | Maximum |", "|---|---:|---:|---:|---:|---:|"]
        for name, stat in pool["metrics_ns"].items():
            vals = ["—" if stat[k] is None else f"{stat[k]/1e6:.4f}" for k in ("p50","p95","p99","max")]
            lines.append("| " + " | ".join([name.removesuffix("_ns"),str(stat["n"]),*vals]) + " |")
    if "T25" in summary:
        score = summary["T25"]
        lines += ["", f"## T25 {score['status']}", "",
                  f"Guest service p99 measured {score['idle_p99_ns']} ns idle and {score['below_p99_ns']} ns below. "
                  f"The 1 ms limit was met: {score['absolute_limit_met']}. The three-times-idle limit was met: {score['relative_limit_met']}.",
                  "", "At priority 8 an executing round-robin burner can retain the CPU until it blocks or consumes its timeslice. "
                  "A FIFO policy thread becoming ready at that same priority can therefore wait, while a ready priority-8 thread "
                  "can preempt a priority-7 burner on their shared CPU. "
                  "[QNX SDP 8 scheduling policies](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/kernel_SchedulingAlgorithms.html) · "
                  "[Round-robin scheduling](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/kernel_Round_robin_scheduling.html)"]
    lines += ["", "Quantiles use the nearest rank. Recorded maxima apply to these sessions on this virtual target. "
              "The per-trial JSON records, original guest stderr and compressed slot files retain missing values, STOP reasons and approval decisions.", ""]
    (output/"report.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_output_directory",type=Path)
    parser.add_argument("--trial",type=int,choices=range(1,10),help=argparse.SUPPRESS)
    variants = parser.add_mutually_exclusive_group()
    variants.add_argument("--v3", action="store_true", help="Run the nine-session T25 comparison")
    variants.add_argument("--tcp",action="store_true",help="Run the predeclared P1 loopback TCP study")
    args=parser.parse_args()
    source = PROTOCOL.with_name("paced-v3.json") if args.v3 else (PROTOCOL.with_name("paced-v2.json") if args.tcp else PROTOCOL)
    settings=json.loads(source.read_bytes())
    if args.trial and args.trial > len(settings["chronological_load"]):
        parser.error("trial is outside the selected study")
    directory=args.new_output_directory.resolve()
    if args.trial is not None:
        trial(args.trial,directory,settings)
        return 0
    return collect(directory,settings)


if __name__=="__main__":
    sys.exit(main())
