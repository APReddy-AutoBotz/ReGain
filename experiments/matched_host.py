"""Closed-loop HOST-ONLY comparison on the free-pitch Walker."""

import argparse
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import time

import mujoco
import numpy as np

from experiments import authority
from experiments.transfer import TransferWalker, smooth_fraction
from sim.g0_probe import integration_state
from sim.walker import MODEL_XML


HERE = Path(__file__).resolve().parent
REPO = HERE.parent
MATRIX = HERE / "matched-host-v1.json"
DELTAS = (
    "right_peak_resultant_n", "right_peak_normal_n", "normal_excess_peak_n",
    "normal_excess_duration_s", "normal_excess_integral_n_s", "peak_abs_pitch_rad",
    "peak_abs_pitch_rate_rad_s", "min_com_z_m", "command_total_variation",
    "peak_slew_per_s", *authority.SUPPORT_METRICS, "rms_support_z_n",
)


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def shape_config(matrix):
    config = {**json.loads(authority.CONFIG.read_bytes()), **json.loads(authority.FREE_PITCH_CONFIG.read_bytes())}
    if (config["transfer_steps"] + config["end_hold_steps"]) % matrix["physics_steps_per_control"]:
        raise ValueError("control interval must divide the physics horizon")
    return config


def prepare(config, matrix, offset, session, log):
    from controller.core.policy import Policy
    from protocol.host_gate import GateStopped, HostOnlyLoop

    plant = TransferWalker(free_pitch=True)
    group = matrix["physics_steps_per_control"]
    period = group * float(plant.model.opt.timestep)
    passive = Policy("passive", weight_n=float(plant.weight_n), envelope_fraction=1.0, period_s=period)
    steps = config["setup_ramp_steps"] + config["setup_hold_steps"]
    step, seq = 0, 0
    failure = None
    with HostOnlyLoop(session, control_period_s=period, timeout_ns=matrix["host_watchdog_ns"]) as gate:
        while step < steps and failure is None:
            seq += 1
            sample = plant.observation(session, seq, time.monotonic_ns())
            record = {"session_id": session, "seq": seq, "first_step": step + 1}

            def advance(command):
                nonlocal step, failure
                if command != 0.0:
                    raise ValueError("conditioning requires zero ankle control")
                for _ in range(min(group, steps - step)):
                    step += 1
                    flexion = config["flexion_rad"] * smooth_fraction(step, config["setup_ramp_steps"])
                    plant.transfer_step(0, flexion, command)
                    row = authority.measure_step(plant, step - steps, command)
                    reason = authority.abort_reason(row, config)
                    if reason:
                        failure = (row, f"conditioning step {step}: {reason}")
                        break

            try:
                decision = gate.cycle(sample, passive.propose, advance)
                record.update(status=decision.status, approved_command=decision.command)
            except GateStopped as error:
                row = authority.measure_step(plant, step - steps, 0.0)
                failure = (row, f"conditioning STOP: {error}")
                record.update(status="STOP", approved_command=None, reason=str(error))
            record["last_step"] = step
            log.write(json.dumps(record, separators=(",", ":")) + "\n")
    if failure is None:
        plant.data.joint("rootx").qvel[0] += offset
        mujoco.mj_forward(plant.model, plant.data)
    return integration_state(plant), failure


def trial(state, setup_failure, config, matrix, identity, request_log):
    from controller.core.policy import Policy
    from protocol.host_gate import GateStopped, HostOnlyLoop

    plant = TransferWalker(free_pitch=True)
    mujoco.mj_setState(plant.model, plant.data, state, mujoco.mjtState.mjSTATE_INTEGRATION)
    mujoco.mj_forward(plant.model, plant.data)
    state_id = hashlib.sha256(integration_state(plant).astype("<f8").tobytes()).hexdigest()
    step_s = float(plant.model.opt.timestep)
    substeps = matrix["physics_steps_per_control"]
    period_s = substeps * step_s
    policy = Policy(identity["arm"], weight_n=float(plant.weight_n),
                    envelope_fraction=config["right_normal_capacity_fraction_weight"], period_s=period_s)
    session = identity["session_id"]
    gate = HostOnlyLoop(session, control_period_s=period_s, timeout_ns=matrix["host_watchdog_ns"])
    if setup_failure:
        row, failure = setup_failure
    else:
        row = authority.measure_step(plant, 0, 0.0)
        failure = authority.abort_reason(row, config)
        min_load = plant.weight_n * config["min_initial_right_and_terminal_left_normal_fraction_weight"]
        if row["right_fz_n"] < min_load:
            failure = failure or "missing initial right stance"
    rows = [row]
    approved = []
    attempted = 0
    horizon = config["transfer_steps"] + config["end_hold_steps"]
    step = 0
    with gate:
        while not failure and step < horizon:
            attempted += 1
            sample = plant.observation(session, attempted, time.monotonic_ns())
            record = {**identity, "seq": attempted, "first_step": step + 1, "observation": sample}
            request_start = time.monotonic_ns()

            def advance(command):
                nonlocal step, failure
                record["approval_elapsed_host_ns"] = time.monotonic_ns() - request_start
                approved.append(float(command))
                for _ in range(substeps):
                    step += 1
                    plant.transfer_step(smooth_fraction(step, config["transfer_steps"]), config["flexion_rad"], command)
                    current = authority.measure_step(plant, step, command)
                    rows.append(current)
                    failure = authority.abort_reason(current, config)
                    if failure:
                        break

            try:
                decision = gate.cycle(sample, policy.propose, advance)
                record.update(status=decision.status, approved_command=decision.command,
                              phase=decision.phase, reason=decision.reason)
            except GateStopped as error:
                failure = str(error)
                record.update(status="STOP", approved_command=None, reason=failure)
            record["last_step"] = step
            request_log.write(json.dumps(record, allow_nan=False, separators=(",", ":")) + "\n")

    summary = authority.metrics(rows, failure, plant.weight_n, config)
    changes = np.abs(np.diff([0.0, *approved]))
    summary.update(
        **identity, initial_state_sha256=state_id, attempted=attempted, approved=len(approved),
        envelope_n=plant.weight_n * config["right_normal_capacity_fraction_weight"],
        command_total_variation=float(changes.sum()), peak_slew_per_s=float(changes.max(initial=0)) / period_s,
        peak_abs_command=max(map(abs, approved), default=0.0),
        at_study_bound_updates=sum(abs(u) >= matrix["max_abs_command"] - 1e-12 for u in approved),
        peak_abs_pitch_rate_rad_s=max((abs(row["torso_pitch_rate_rad_s"]) for row in rows
                                      if np.isfinite(row["torso_pitch_rate_rad_s"])), default=None),
    )
    return rows, summary


def paired_results(trials, matrix, step_s):
    """Compare complete, matched pairs and count every missing or aborted trial."""
    keyed = {(t["profile"], t["offset_m_s"], t["repeat"], t["arm"]): t for t in trials}
    expected = {(profile, offset, rep, arm) for profile in matrix["right_normal_envelope_fraction"]
                for offset in matrix["root_x_velocity_offsets_m_s"] for rep in range(1, matrix["repeats"] + 1)
                for arm in matrix["arms"]}
    if keyed.keys() != expected or len(keyed) != len(trials):
        raise ValueError("missing or duplicate trial identity")
    tol = matrix["repeat_tolerance_si"]
    repeatable = True
    matched = True
    pairs = []
    for offset in matrix["root_x_velocity_offsets_m_s"]:
        matched &= len({t["initial_state_sha256"] for t in trials if t["offset_m_s"] == offset}) == 1
        for profile in matrix["right_normal_envelope_fraction"]:
            for arm in matrix["arms"]:
                ref = keyed[profile, offset, 1, arm]
                for repeat in range(2, matrix["repeats"] + 1):
                    other = keyed[profile, offset, repeat, arm]
                    for key in (*DELTAS, "completed", "termination", "samples", "attempted", "approved"):
                        a, b = ref[key], other[key]
                        if isinstance(a, (float, np.floating)) and isinstance(b, (float, np.floating)):
                            repeatable &= bool(abs(a - b) <= tol)
                        else:
                            repeatable &= a == b
            for repeat in range(1, matrix["repeats"] + 1):
                c = keyed[profile, offset, repeat, "C"]
                for arm in matrix["comparison_baselines"]:
                    baseline = keyed[profile, offset, repeat, arm]
                    pair = {"profile": profile, "offset_m_s": offset, "repeat": repeat, "baseline": arm,
                            "c_outcome": c["termination"], "baseline_outcome": baseline["termination"],
                            "eligible": False, "across_metric_improvement": False}
                    if (c["completed"] and baseline["completed"] and
                            c["initial_state_sha256"] == baseline["initial_state_sha256"]):
                        delta = {key: c[key] - baseline[key] for key in DELTAS}
                        rules = {
                            "meaningful_peak_drop": delta["right_peak_resultant_n"] <= -matrix["peak_effect_fraction_weight"] * c["weight_n"],
                            "integral": delta["normal_excess_integral_n_s"] <= tol,
                            "duration": delta["normal_excess_duration_s"] <= step_s + tol,
                            "support": all(delta[key] <= tol for key in (*authority.SUPPORT_METRICS, "rms_support_z_n")),
                            "body": delta["peak_abs_pitch_rad"] <= 0.05 and delta["min_com_z_m"] >= -0.025,
                            "command_bounds": c["peak_abs_command"] <= matrix["max_abs_command"] + tol
                                              and c["peak_slew_per_s"] <= matrix["slew_limit_per_s"] + tol,
                        }
                        pair.update(eligible=True, c_minus_baseline=delta, rules={k: bool(v) for k, v in rules.items()},
                                    across_metric_improvement=all(rules.values()))
                    pairs.append(pair)
    return {"matched_initial_states": matched, "repeatable_metrics": repeatable, "paired_comparisons": pairs}


def manifest(destination, trials, matrix, step_s, result):
    from controller.core.build_policy import library_path

    inputs = [MATRIX, Path(__file__), HERE / "matched-host-protocol.md", authority.CONFIG, authority.FREE_PITCH_CONFIG,
              HERE / "authority.py", HERE / "transfer.py", REPO / "sim/walker.py", REPO / "sim/g0_probe.py",
              REPO / "sim/requirements-win-py312.txt", MODEL_XML, REPO / "protocol/observation.py",
              REPO / "protocol/host_gate.py"]
    inputs.extend(sorted(path for path in (REPO / "controller").rglob("*")
                         if path.suffix in {".h", ".hpp", ".cpp", ".py"}))
    inputs.extend(sorted(MODEL_XML.parent.glob("common/*.xml")))
    data = json.loads((REPO / "evidence/run-manifest.template.json").read_bytes())
    data.update(template_only=False, run_id=destination.name, schema_version=2,
                recorded_at_utc=datetime.now(timezone.utc).isoformat(),
                git_sha=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip(),
                scenario_id=matrix["id"], controller=matrix["arms"], test_ids=["T06", "T10", "T17"])
    data["source_sha256"] = {path.relative_to(REPO).as_posix(): sha256(path) for path in inputs}
    data["host_library_sha256"] = {name: sha256(library_path(name)) for name in ("policy", "guard")}
    data["host_library_build"] = ["python -m controller.core.build_policy " + name for name in ("policy", "guard")]
    data["profile"].update(id=list(matrix["right_normal_envelope_fraction"]), sha256=sha256(MATRIX))
    data["model"].update(id="dm_control-walker-1.0.34", sha256=sha256(MODEL_XML), license="Apache-2.0",
                         physics_step_s=step_s, support_constraints="Sagittal plane and horizontal root spring-damper")
    data["environment"].update(host_os=platform.platform(), python=platform.python_version(),
                               mujoco=mujoco.mj_versionString(), numpy=np.__version__)
    data["execution"].update(mode="LOCKSTEP", source_mode="HOST-ONLY", target_native=False,
                             supervisor_mode="portable supervisor and independent host gate",
                             control_period_ns=round(matrix["physics_steps_per_control"] * step_s * 1e9),
                             attempted_cycles=sum(t["attempted"] for t in trials),
                             accepted_cycles=sum(t["approved"] for t in trials),
                             host_clock="time.monotonic_ns", terminal_outcome=result["status"])
    data["experiment"].update(stage="G2 portable comparison", protocol_sha256=sha256(HERE / "matched-host-protocol.md"),
                              comparison_group=matrix["id"], biological_driver_sha256=sha256(HERE / "transfer.py"),
                              transition_window="steps 160â€“480 inclusive", force_definition="world-frame right-foot resultant (N)",
                              ablation_features=["continuous right normal and resultant load with exposure memory"])
    data["outcome"] = {"status": result["status"], "reason": "Matrix integrity, completion and repeatability; paired research outcomes in results.json"}
    data["limitations"] = ["Single free-pitch Walker maneuver on this host", "Envelope-only variation; biological motor capabilities fixed",
                           "Host-only lockstep supervision; native QNX timing and adaptive efficacy unverified"]
    data["artifacts"] = ["conditioning.jsonl.gz", "physics.csv.gz", "requests.jsonl.gz", "results.json"]
    (destination / "manifest.json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def run(destination):
    from controller.core.policy import PROFILES

    matrix = json.loads(MATRIX.read_bytes())
    if PROFILES != matrix["right_normal_envelope_fraction"]:
        raise ValueError("policy profiles differ from the frozen matrix")
    config = shape_config(matrix)
    step_s = float(TransferWalker(free_pitch=True).model.opt.timestep)
    destination.mkdir(parents=True, exist_ok=False)
    trials = []
    with (gzip.open(destination / "physics.csv.gz", "wt", newline="", encoding="utf-8", compresslevel=3) as physics,
          gzip.open(destination / "requests.jsonl.gz", "wt", encoding="utf-8", compresslevel=3) as requests,
          gzip.open(destination / "conditioning.jsonl.gz", "wt", encoding="utf-8", compresslevel=3) as conditioning):
        writer = None
        for index, offset in enumerate(matrix["root_x_velocity_offsets_m_s"]):
            for rep in range(1, matrix["repeats"] + 1):
                initial, setup_failure = prepare(config, matrix, offset, f"setup-{index}-{rep}", conditioning)
                for profile, fraction in matrix["right_normal_envelope_fraction"].items():
                    case = {**config, "right_normal_capacity_fraction_weight": fraction}
                    for arm in matrix["arms"]:
                        identity = {"offset_m_s": offset, "repeat": rep, "profile": profile, "arm": arm,
                                    "session_id": f"host-g2-{index}-{rep}-{profile}-{arm}"}
                        rows, summary = trial(initial, setup_failure, case, matrix, identity, requests)
                        trials.append(summary)
                        if writer is None:
                            writer = csv.DictWriter(physics, fieldnames=[*identity, *rows[0]])
                            writer.writeheader()
                        writer.writerows({**identity, **row} for row in rows)
    result = paired_results(trials, matrix, step_s)
    completed = sum(t["completed"] for t in trials)
    passed = result["repeatable_metrics"] and result["matched_initial_states"] and completed == len(trials)
    result.update(mode="HOST-ONLY", status="PASS" if passed else "FAIL", trials=trials)
    (destination / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    manifest(destination, trials, matrix, step_s, result)
    print(f"HOST-ONLY matrix {result['status']}: {completed}/{len(trials)} completed")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_output_directory", type=Path)
    args = parser.parse_args()
    raise SystemExit(0 if run(args.new_output_directory)["status"] == "PASS" else 1)
