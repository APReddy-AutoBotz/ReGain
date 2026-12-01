"""Matched Walker study with persistent native QNX sessions and host-gated MuJoCo steps."""

import argparse
import base64
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import platform
import re
import tempfile
import subprocess
import time
from uuid import uuid4

import mujoco
import numpy as np

from experiments import authority, matched_host
from experiments.transfer import TransferWalker, smooth_fraction
from protocol.host_gate import GateStopped
from protocol.native_loop import NativeSession
from sim.g0_probe import integration_state
from sim.walker import MODEL_XML

ROOT = matched_host.REPO
STUDY_INPUTS = (
    "experiments/matched_native.py", "experiments/audit_matched_native.py", "experiments/g3_transport.py",
    "experiments/matched_host.py", "experiments/matched-host-v1.json", "experiments/matched-host-protocol.md",
    "experiments/authority.py", "experiments/authority-v1.json", "experiments/free-pitch-v1.json",
    "experiments/transfer.py", "sim/g0_probe.py", "sim/walker.py", "protocol/native_loop.py",
    "protocol/host_gate.py", "protocol/observation.py", "controller/qnx/native_loop.cpp",
    "controller/qnx/supervisor_service.cpp", "controller/core/policy.cpp", "controller/supervision/guard.cpp",
    "experiments/g3-runtime-v1.json", "protocol/qnx_ssh_session.py",
)


def numpy_scalar(value):
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(f"unsupported measurement value: {type(value).__name__}")


def dump(path, value):
    path.write_text(json.dumps(value, allow_nan=False, indent=2, default=numpy_scalar) + "\n", encoding="utf-8")


def line(stream, value):
    stream.write(json.dumps(value, allow_nan=False, separators=(",", ":")) + "\n")


def state_bytes(plant):
    return integration_state(plant).astype("<f8").tobytes()


def state_id(plant):
    return hashlib.sha256(state_bytes(plant)).hexdigest()


def physics_row(plant, step):
    actual = float(plant.data.actuator("left_ankle").ctrl[0])
    row = authority.measure_step(plant, step, actual)
    row["sim_time_s"] = float(plant.data.time)
    velocity = plant.data.sensor("torso_subtreelinvel").data
    row["com_velocity_x_m_s"], row["com_velocity_z_m_s"] = float(velocity[0]), float(velocity[2])
    for side in ("left", "right"):
        joint = plant.data.joint(side + "_ankle")
        row[f"{side}_ankle_rad"] = float(joint.qpos[0])
        row[f"{side}_ankle_rad_s"] = float(joint.qvel[0])
    return row


class RecordingSession(NativeSession):
    """Retain the bytes returned by the normal reader, including non-approved decisions."""

    last_body = None

    def _receive(self, seconds):
        body = super()._receive(seconds)
        self.last_body = body
        return body

    def packet(self):
        if self.last_body is None:
            return None
        try:
            return json.loads(self.last_body)
        except (ValueError, RecursionError):
            return {"invalid_response_base64": base64.b64encode(self.last_body).decode("ascii")}


_DIAGNOSTIC = re.compile(r"(?:role=(?:supervisor|policy|ingress|dispatch) fifo=\d+ scheduler=\d+ "
                         r"requested=\d+ assigned=\d+ effective=\d+ set_error=\d+ get_error=\d+|"
                         r"service_decision seq=\d+ channel=fixed assigned=\d+ effective=\d+|supervisor errno=\d+)")


def run_session(plant, identity, config, matrix, streams, failure=None, *, p1=False, transport="stdio", log_directory=None):
    """One fresh control process tree, a single sequential send per attempted interval."""
    from experiments.g3_transport import native_command

    physics, requests = streams
    setup = identity["stage"] == "conditioning"
    horizon = (config["setup_ramp_steps"] + config["setup_hold_steps"] if setup else
               config["transfer_steps"] + config["end_hold_steps"])
    n = matrix["physics_steps_per_control"]
    start_hash = state_id(plant)
    session = identity["session_id"]
    row = physics_row(plant, 0)
    physics.writerow({**identity, **row})
    rows = [row]
    if not failure and not setup:
        failure = authority.abort_reason(row, config)
        if row["right_fz_n"] < plant.weight_n * config["min_initial_right_and_terminal_left_normal_fraction_weight"]:
            failure = failure or "missing initial right stance"
    envelope = 1.0 if setup else config["right_normal_capacity_fraction_weight"]
    commands = []
    step = attempted = 0
    peer = None
    ready = None
    diagnostics = []
    other_diagnostics = []
    if not failure:
        stderr = ((log_directory / (session + ".stderr.txt")).open("w+b") if log_directory else tempfile.TemporaryFile())
        try:
            cmd = native_command(session, identity["arm"], float(plant.weight_n), envelope, p1=p1, transport=transport)
            with RecordingSession(cmd, session, identity["arm"], startup_timeout_s=20,
                                  timeout_ns=matrix["host_watchdog_ns"], stderr=stderr, transport=transport) as peer:
                ready = peer.packet()
                while step < horizon and not failure:
                    attempted += 1
                    observed = plant.observation(session, attempted, time.perf_counter_ns())
                    start_ns = time.perf_counter_ns()
                    record = {"session_id": session, "seq": attempted, "first_step": step + 1,
                              "observation": observed, "host_cycle_start_ns": start_ns,
                              "host_gate_enter_ns": None, "approved_command": None}
                    peer.last_body = None

                    def advance(command):
                        nonlocal step, failure
                        # Only NativeSession.host.accept calls this function, after validating the reply.
                        record["host_gate_enter_ns"] = time.perf_counter_ns()
                        record["approved_command"] = command
                        commands.append(command)
                        if setup and command != 0:
                            failure = "nonzero conditioning command"
                            return
                        for _ in range(min(n, horizon - step)):
                            step += 1
                            fraction = smooth_fraction(step, config["setup_ramp_steps"] if setup else config["transfer_steps"])
                            plant.transfer_step(0.0 if setup else fraction,
                                                config["flexion_rad"] * (fraction if setup else 1), command)
                            current = physics_row(plant, step)
                            rows.append(current)
                            physics.writerow({**identity, **current})
                            failure = authority.abort_reason(current, config)
                            if failure:
                                break

                    try:
                        peer.cycle(observed, advance)
                        record["status"] = "APPROVED"
                    except (GateStopped, OSError, ValueError, subprocess.SubprocessError) as error:
                        failure = str(error) if isinstance(error, GateStopped) else type(error).__name__
                        record["status"] = "STOP"
                    record.update(last_step=step, native_reply=peer.packet(),
                                  host_cycle_end_ns=time.perf_counter_ns(), failure=failure)
                    line(requests, record)
        except (GateStopped, OSError, ValueError, subprocess.SubprocessError) as error:
            failure = str(error) if isinstance(error, GateStopped) else type(error).__name__
        finally:
            stderr.seek(0)
            for raw in stderr:
                msg = raw.decode("ascii", errors="replace").strip()
                if _DIAGNOSTIC.fullmatch(msg):
                    diagnostics.append(msg)
                else:
                    other_diagnostics.append(hashlib.sha256(raw).hexdigest())
            stderr.close()
    channel_exit = peer.returncode if peer is not None else None
    if peer is not None and channel_exit != 0:
        failure = failure or f"native transport exited {channel_exit}"
    base = {**identity, "initial_state_sha256": start_hash, "final_state_sha256": state_id(plant),
            "ready": ready, "native_diagnostics": diagnostics, "other_stderr_sha256": other_diagnostics,
            "channel_exit": channel_exit, "attempted": attempted, "approved": len(commands),
            "physics_steps": step, "samples": len(rows), "envelope_n": float(plant.weight_n) * envelope,
            "weight_n": float(plant.weight_n), "failure": failure}
    if setup:
        return {**base, "completed": not failure and step == horizon}
    changes = np.abs(np.diff([0.0, *commands]))
    metrics = authority.metrics(rows, failure, float(plant.weight_n), config)
    metrics.update(base,
                   command_total_variation=float(changes.sum()),
                   peak_slew_per_s=float(changes.max(initial=0)) / (n * plant.model.opt.timestep),
                   peak_abs_command=max(map(abs, commands), default=0.0),
                   at_study_bound_updates=sum(abs(x) >= matrix["max_abs_command"] - 1e-12 for x in commands),
                   peak_abs_pitch_rate_rad_s=max((abs(r["torso_pitch_rate_rad_s"]) for r in rows
                                                  if np.isfinite(r["torso_pitch_rate_rad_s"])), default=None))
    return metrics


def frozen_runtime(p1=False):
    runtime = json.loads((ROOT / "experiments/g3-runtime-v1.json").read_bytes())
    if p1:
        candidate = json.loads((ROOT / "experiments/v2-runtime-v1.json").read_bytes())
        runtime["input_sha256"].update(candidate["input_sha256"])
        runtime["guest_elf_sha256"] = candidate["guest_elf_sha256"]
    for name, expected in runtime["input_sha256"].items():
        actual = hashlib.sha256((ROOT / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        if actual != expected:
            raise ValueError(f"frozen source digest changed: {name}")
    versions = (platform.python_version(), mujoco.mj_versionString(), np.__version__)
    if versions != tuple(runtime[key] for key in ("python", "mujoco", "numpy")):
        raise ValueError("runtime versions differ from frozen study")
    return runtime


def source_hash(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def run(destination, freeze, transport="stdio", host_conditions=None):
    from experiments.g3_transport import V2_FREEZE
    if freeze.name in ("p1-runtime-v1.json", "p1-1-runtime-v1.json"):
        raise ValueError('Use the retained P1 checkout to run the original P1 host freeze')
    p1 = freeze == V2_FREEZE
    runtime = frozen_runtime(p1)
    matrix = json.loads(matched_host.MATRIX.read_bytes())
    config = matched_host.shape_config(matrix)
    step_s = float(TransferWalker(free_pitch=True).model.opt.timestep)
    destination.mkdir(parents=True, exist_ok=False)
    paths = [ROOT / x for x in STUDY_INPUTS] + [MODEL_XML, *sorted(MODEL_XML.parent.glob("common/*.xml")), freeze]
    manifest = {
        "mode": "NATIVE QNX LOCKSTEP", "study": "G3 matched native Walker comparison", "test_ids": ["T06","T10","T17"],
        "git_sha": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "branch": subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip(),
        "started_utc": datetime.now(timezone.utc).isoformat(), "freeze": freeze.relative_to(ROOT).as_posix(),
        "input_sha256": {p.relative_to(ROOT).as_posix(): source_hash(p) for p in paths},
        "source_hash_encoding": "file bytes with CRLF normalized to LF",
        "environment": {"os": platform.platform(), "python": platform.python_version(), "numpy": np.__version__,
                        "mujoco": mujoco.mj_versionString()},
        "physics_step_s": step_s, "control_period_s": step_s * matrix["physics_steps_per_control"],
        "host_interval_timeout_ns": matrix["host_watchdog_ns"], "host_startup_timeout_s": 20,
        "host_clock": "time.perf_counter_ns", "guest_clock": "QNX CLOCK_MONOTONIC",
        "matrix": matrix, "model_weight_n": float(TransferWalker(free_pitch=True).weight_n),
        "native_elf_sha256": runtime["guest_elf_sha256"]["regain-loop"],
        "ordering": "offset, independent repeat, envelope, controller arm",
    }
    if p1:
        manifest.update(study="One-prosthesis role equivalence to G3", test_ids=["T26"], transport=transport,
                        roles="one-prosthesis", host_conditions=host_conditions)
    dump(destination / "manifest.json", manifest)
    trials, setups = [], []
    log_directory = destination / "native" if p1 else None
    if log_directory:
        log_directory.mkdir()

    def capture(*args, **kwargs):
        result = run_session(*args, **kwargs, log_directory=log_directory)
        if p1:
            with (destination / "sessions.jsonl").open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(result, allow_nan=False, default=numpy_scalar) + "\n")
            if result["ready"] is None or result["failure"] == "host deadline":
                dump(destination / "interruption.json", result)
                raise RuntimeError(f"Stage interrupted in {result['session_id']}: {result['failure']}")
        return result

    run_tag = uuid4().hex[:12]
    identity_keys = ["stage", "offset_m_s", "repeat", "profile", "arm", "session_id", "conditioning_id"]
    with (gzip.open(destination / "physics.csv.gz", "wt", newline="", encoding="utf-8", compresslevel=2) as physics_stream,
          gzip.open(destination / "requests.jsonl.gz", "wt", encoding="utf-8", compresslevel=2) as requests,
          gzip.open(destination / "states.jsonl.gz", "wt", encoding="utf-8", compresslevel=2) as states):
        writer = csv.DictWriter(physics_stream, fieldnames=[*identity_keys, *physics_row(TransferWalker(free_pitch=True), 0)])
        writer.writeheader()
        for index, offset in enumerate(matrix["root_x_velocity_offsets_m_s"]):
            for repeat in range(1, matrix["repeats"] + 1):
                setup_plant = TransferWalker(free_pitch=True)
                setup_id = f"g3-{run_tag}-setup-{index}-{repeat}"
                common = {"offset_m_s": offset, "repeat": repeat, "conditioning_id": setup_id}
                ident = {**common, "stage":"conditioning", "profile":"setup", "arm":"passive", "session_id":setup_id}
                setup = capture(setup_plant, ident, config, matrix, (writer, requests), p1=p1, transport=transport)
                if setup["completed"]:
                    setup_plant.data.joint("rootx").qvel[0] += offset
                    mujoco.mj_forward(setup_plant.model, setup_plant.data)
                state = integration_state(setup_plant)
                buf = state.astype("<f8").tobytes()
                setup["snapshot_sha256"] = hashlib.sha256(buf).hexdigest()
                line(states, {"conditioning_id": setup_id, "dtype":"<f8", "state_spec":"mjSTATE_INTEGRATION",
                              "sha256":setup["snapshot_sha256"], "data_base64":base64.b64encode(buf).decode("ascii")})
                setups.append(setup)
                for profile, envelope in matrix["right_normal_envelope_fraction"].items():
                    cfg = {**config, "right_normal_capacity_fraction_weight": envelope}
                    for arm in matrix["arms"]:
                        plant = TransferWalker(free_pitch=True)
                        mujoco.mj_setState(plant.model, plant.data, state, mujoco.mjtState.mjSTATE_INTEGRATION)
                        mujoco.mj_forward(plant.model, plant.data)
                        name = f"g3-{run_tag}-{index}-{repeat}-{profile}-{arm}"
                        ident = {**common, "stage":"scored", "profile":profile, "arm":arm, "session_id":name}
                        failure = None if setup["completed"] else "conditioning failed: " + str(setup["failure"])
                        summary = capture(plant, ident, cfg, matrix, (writer, requests), failure,
                                              p1=p1, transport=transport)
                        trials.append(summary)
                        print(f"{len(trials)}/120 {name} {summary['termination']} steps={summary['physics_steps']}", flush=True)
                physics_stream.flush()
                requests.flush()
    result = matched_host.paired_results(trials, matrix, step_s)
    passed = (all(s["completed"] for s in setups) and all(s["completed"] for s in trials) and
              result["repeatable_metrics"] and result["matched_initial_states"])
    result.update(status="PASS" if passed else "FAIL", mode=manifest["mode"], trials=trials, conditioning=setups)
    dump(destination / "results.json", result)
    manifest["ended_utc"] = datetime.now(timezone.utc).isoformat()
    manifest["artifact_sha256"] = {name: matched_host.sha256(destination / name)
                                    for name in ("states.jsonl.gz", "physics.csv.gz", "requests.jsonl.gz", "results.json")}
    dump(destination / "manifest.json", manifest)
    return passed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new output directory")
    parser.add_argument("--freeze", required=True, type=Path, help="committed G3 protocol or freeze manifest")
    parser.add_argument("--transport", choices=("stdio", "tcp"), default="stdio")
    args = parser.parse_args()
    raise SystemExit(0 if run(args.destination, args.freeze.resolve(), args.transport) else 1)
