"""One-cycle guest-to-MuJoCo causality probe on a matched G1 state (T03)."""

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import time
import uuid

import mujoco

from experiments import authority
from experiments.transfer import TransferWalker, smooth_fraction
from protocol.host_gate import GateStopped
from protocol.native_loop import NativeSession, native_ssh_command
from protocol.replay import serial_helper_command
from sim.g0_probe import integration_state
from sim.walker import MODEL_XML


def one_interval(plant, config, peer, session):
    sample = plant.observation(session, 1, time.monotonic_ns())
    before = integration_state(plant)
    episode = {"initial_state_sha256": hashlib.sha256(before.astype("<f8").tobytes()).hexdigest(),
               "before": sample, "physics_steps": 0}
    start = time.monotonic_ns()

    def advance(command):
        episode["host_to_approval_ns"] = time.monotonic_ns() - start
        for step in range(1, 5):
            plant.transfer_step(smooth_fraction(step, config["transfer_steps"]), config["flexion_rad"], command)
            episode["physics_steps"] += 1
            if failure := authority.abort_reason(authority.measure_step(plant, step, command), config):
                raise GateStopped(f"plant abort: {failure}")

    try:
        decision = peer.cycle(sample, advance)
        episode.update(status="APPROVED", decision=asdict(decision),
                       guest_service_ns=decision.decided_ns - decision.received_ns)
    except (GateStopped, OSError, ValueError) as error:
        episode.update(status="STOP", reason=str(error))
    episode["after"] = plant.observation(session, 2, time.monotonic_ns())
    return episode


def serial_command(runtime, session, arm, weight_n, envelope, timeout_s):
    return [*serial_helper_command(runtime, timeout_s), "loop", session, arm,
            format(weight_n, ".17g"), format(envelope, ".17g")]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_output_directory", type=Path)
    route = parser.add_mutually_exclusive_group(required=True)
    route.add_argument("--address", help="private IPv4 guest or SSH forward")
    route.add_argument("--serial-runtime", help="owner-only QEMU runtime under ~/.local/state/regain in WSL Ubuntu")
    parser.add_argument("--user")
    parser.add_argument("--port", type=int, default=22)
    parser.add_argument("--known-hosts", type=Path)
    parser.add_argument("--identity", type=Path)
    parser.add_argument("--startup-timeout-s", type=float, default=15.0)
    parser.add_argument("--cycle-timeout-ms", type=float, default=1000.0)
    parser.add_argument("--run-timeout-s", type=float, default=60.0)
    args = parser.parse_args()
    if args.address and (not args.user or not args.known_hosts):
        parser.error("SSH requires --user and --known-hosts")
    if args.serial_runtime and (args.user or args.known_hosts or args.identity or args.port != 22):
        parser.error("SSH options cannot be used with a serial runtime")
    if (not 0 < args.startup_timeout_s <= 60 or not 0 < args.cycle_timeout_ms <= 10000 or
            not 0 < args.run_timeout_s <= 180):
        parser.error("timeouts outside probe bounds")
    args.new_output_directory.mkdir(parents=True, exist_ok=False)
    deadline = time.monotonic() + args.run_timeout_s
    config = {**json.loads(authority.CONFIG.read_bytes()), **json.loads(authority.FREE_PITCH_CONFIG.read_bytes())}
    initial, failed = authority.condition(config, 0.0)
    report = {"mode": "PRIVATE-SERIAL LOCKSTEP" if args.serial_runtime else "PINNED-SSH LOCKSTEP", "test_id": "T03", "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
              "source_sha": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=authority.CONFIG.parent, text=True).strip(),
              "walker_xml_sha256": hashlib.sha256(MODEL_XML.read_bytes()).hexdigest(), "mujoco": mujoco.mj_versionString(),
              "host_watchdog_ms": args.cycle_timeout_ms, "guest_watchdog_ms": 250,
              "scope": "One interval, two guest control processes, native guest identity and build require separate evidence.",
              "conditioning": "Host zero-input preparation from the G1 free-pitch reference",
              "status": "FAIL", "runs": []}
    if failed:
        report["reason"] = failed[1]
    else:
        for arm in ("A", "passive"):
            plant = TransferWalker(free_pitch=True)
            mujoco.mj_setState(plant.model, plant.data, initial, mujoco.mjtState.mjSTATE_INTEGRATION)
            mujoco.mj_forward(plant.model, plant.data)
            session = "t03-" + uuid.uuid4().hex
            try:
                if args.serial_runtime:
                    command = serial_command(args.serial_runtime, session, arm, float(plant.weight_n), 0.8,
                                             min(args.run_timeout_s, 120))
                else:
                    command = native_ssh_command(args.address, args.port, args.user, args.known_hosts, session,
                                                 arm, float(plant.weight_n), 0.8, args.identity)
                startup = min(args.startup_timeout_s, deadline - time.monotonic())
                if startup <= 0:
                    raise GateStopped("run deadline before startup")
                with NativeSession(command, session, arm, startup_timeout_s=startup,
                                   timeout_ns=int(args.cycle_timeout_ms * 1e6)) as peer:
                    remaining_ns = int((deadline - time.monotonic()) * 1e9)
                    if remaining_ns <= 0:
                        raise GateStopped("run deadline before cycle")
                    peer.host.timeout_ns = min(peer.host.timeout_ns, remaining_ns)
                    episode = one_interval(plant, config, peer, session)
            except (ValueError, OSError, GateStopped, subprocess.SubprocessError) as error:
                # Avoid recording local SSH identity paths or account identifiers.
                reason = str(error) if isinstance(error, GateStopped) else type(error).__name__
                episode = {"status": "STOP", "reason": reason, "physics_steps": 0}
            report["runs"].append({"arm": arm, **episode})
            if episode["status"] != "APPROVED" or time.monotonic() > deadline:
                report["reason"] = episode.get("reason", "run deadline")
                break
        else:
            a, b = report["runs"]
            dt = float(plant.model.opt.timestep)
            angle_delta = abs(a["after"]["left"]["position_rad"] - b["after"]["left"]["position_rad"])
            speed_delta = abs(a["after"]["left"]["velocity_rad_s"] - b["after"]["left"]["velocity_rad_s"])
            matched = a["initial_state_sha256"] == b["initial_state_sha256"]
            advanced = all(r["physics_steps"] == 4 and abs(r["after"]["sim_time_s"] - r["before"]["sim_time_s"] - 4 * dt) <= 1e-10
                           for r in (a, b))
            distinct = a["decision"]["command"] != b["decision"]["command"]
            passed = matched and advanced and distinct and angle_delta > 1e-10 and speed_delta > 1e-6
            report.update(status="PASS" if passed else "FAIL", matched_initial_states=matched,
                          distinct_approved_commands=distinct, both_advanced_one_interval=advanced,
                          next_angle_delta_rad=angle_delta, next_speed_delta_rad_s=speed_delta)
    (args.new_output_directory / "result.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"T03 paired guest causality: {report['status']}")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
