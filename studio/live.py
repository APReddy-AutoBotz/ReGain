"""Local, simulation-only workbench sessions over the frozen production QNX route."""
import base64
from copy import deepcopy
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import threading
import time
import uuid

import mujoco
import numpy as np

from experiments import authority
from experiments.g3_transport import native_command
from experiments.matched_native import RecordingSession, frozen_runtime, state_id
from experiments.transfer import TransferWalker, smooth_fraction
from protocol.host_gate import GateStopped
from protocol.native_loop import ARMS

ROOT = Path(__file__).resolve().parents[1]
MATCHED = ROOT / "evidence/g3/20261129-native/matched"
MATRIX = json.loads((ROOT / "experiments/matched-host-v1.json").read_bytes())
SCENARIO = {**json.loads(authority.CONFIG.read_bytes()), **json.loads(authority.FREE_PITCH_CONFIG.read_bytes())}
DEFAULT = {"arm": "C", "profile": "restricted", "offset": 0.0, "degraded": False, "policy_budget_ms": 50}
GROUP = MATRIX["physics_steps_per_control"]
INTERVALS = (SCENARIO["transfer_steps"] + SCENARIO["end_hold_steps"]) // GROUP
DISPLAY_PERIOD_S = 15 / INTERVALS
STARTUP_S = 35  # WSL launch and guest READY only. Per-command watchdogs are separate.
UNITS = {"t": "elapsed simulation s", "left": "N vertical ground reaction",
         "right": "N vertical ground reaction", "command": "dimensionless left ankle actuator control",
         "pitch": "rad", "pitch_rate": "rad/s", "support": "N signed horizontal model support",
         "support_z": "N", "support_pitch": "N m", "pose": "world x, z and capsule radius in m",
         "host_rtt_ms": "ms host monotonic", "guest_service_ms": "ms QNX monotonic"}


def _utc():
    return datetime.now(timezone.utc).isoformat()


def _config(values):
    if type(values) is not dict or set(values) - DEFAULT.keys():
        raise ValueError("Unknown live run configuration")
    selected = {**DEFAULT, **values}
    if type(selected["degraded"]) is not bool or type(selected["policy_budget_ms"]) is not int or not 1 <= selected["policy_budget_ms"] < 250:
        raise ValueError("Choose a pre-run policy budget of 1 to 249 ms")
    if selected["arm"] not in ARMS or selected["profile"] not in ("nominal", "restricted"):
        raise ValueError("Unknown controller or synthetic profile")
    offset = selected["offset"]
    if type(offset) not in (int, float) or offset not in MATRIX["root_x_velocity_offsets_m_s"]:
        raise ValueError("Choose a frozen G3 horizontal velocity offset")
    selected["offset"] = float(offset)
    return selected


def _restore(offset):
    """Restore measured G3 conditioning without advancing any live physics."""
    manifest = json.loads((MATCHED / "manifest.json").read_bytes())
    results = (MATCHED / "results.json").read_bytes()
    states = (MATCHED / "states.jsonl.gz").read_bytes()
    for name, blob in (("results.json", results), ("states.jsonl.gz", states)):
        if hashlib.sha256(blob).hexdigest() != manifest["artifact_sha256"][name]:
            raise ValueError("G3 conditioning artifact digest mismatch")
    source, = (entry for entry in json.loads(results)["conditioning"]
               if entry["offset_m_s"] == offset and entry["repeat"] == 1 and entry["completed"])
    record, = (r for r in map(json.loads, gzip.decompress(states).splitlines())
               if r["conditioning_id"] == source["conditioning_id"])
    raw = base64.b64decode(record["data_base64"], validate=True)
    spec = mujoco.mjtState.mjSTATE_INTEGRATION
    plant = TransferWalker(free_pitch=True)
    expected = source["snapshot_sha256"]
    if (record["state_spec"] != "mjSTATE_INTEGRATION" or record["dtype"] != "<f8" or
            len(raw) != mujoco.mj_stateSize(plant.model, spec) * 8 or
            hashlib.sha256(raw).hexdigest() != expected or record["sha256"] != expected):
        raise ValueError("Invalid G3 starting state")
    mujoco.mj_setState(plant.model, plant.data, np.frombuffer(raw, dtype="<f8").copy(), spec)
    mujoco.mj_forward(plant.model, plant.data)
    if state_id(plant) != expected:
        raise ValueError("Restored MuJoCo state differs from its G3 receipt")
    return plant, {"conditioning_id": source["conditioning_id"], "state_sha256": expected,
                   "conditioning_revision": manifest["git_sha"], "conditioning_source": "G3 native passive, repeat 1"}


def _pose(plant):
    parts = []
    for i in range(plant.model.ngeom):
        if plant.model.geom_type[i] != mujoco.mjtGeom.mjGEOM_CAPSULE:
            continue
        axis = plant.data.geom_xmat[i].reshape(3, 3)[:, 2]
        center = plant.data.geom_xpos[i]
        radius, half_length = plant.model.geom_size[i][:2]
        a, b = center - half_length * axis, center + half_length * axis
        parts.append({"name": plant.model.geom(i).name, "x1": float(a[0]), "z1": float(a[2]),
                      "x2": float(b[0]), "z2": float(b[2]), "r": float(radius)})
    return parts


def preview(offset=0):
    """Measured starting geometry from the native-conditioned G3 snapshot."""
    selected = _config({"offset": offset})
    plant, receipt = _restore(selected["offset"])
    return {"pose": _pose(plant), "source": "Recorded G3 conditioned starting pose", **receipt}


def _sample(plant, observation, origin, command, decision, guest_phase):
    left, right = observation["left"], observation["right"]
    contact = (left["contact"], right["contact"])
    phase = {(True, True): "double support", (True, False): "left support",
             (False, True): "right support", (False, False): "no foot contact"}[contact]
    return {
        "seq": observation["seq"], "t": observation["sim_time_s"] - origin, "sim_time_s": observation["sim_time_s"],
        "left": left["normal_force_n"], "right": right["normal_force_n"],
        "left_contact": contact[0], "right_contact": contact[1], "pitch": observation["torso_pitch_rad"],
        "pitch_rate": observation["pitch_rate_rad_s"], "com_xz": observation["com_xz_m"],
        "support": float(plant.data.joint("rootx").qfrc_applied[0]),
        "support_z": float(plant.data.joint("rootz").qfrc_applied[0]),
        "support_pitch": float(plant.data.joint("rooty").qfrc_applied[0]),
        "phase": phase, "guest_phase": guest_phase, "command": command, "decision": decision, "pose": _pose(plant),
    }


def _blank():
    return {"id": None, "status": "idle", "reason": None, "config": DEFAULT.copy(),
            "samples": [], "steps": 0, "source": "Live QNX 8.0 + MuJoCo", "simulation_only": True,
            "ready": False, "fault_pending": False, "native_fault_confirmed": False,
            "phase_source": "MuJoCo foot contacts", "units": UNITS.copy(), "weight_n": None, "envelope_n": None,
            "started_utc": None, "ended_utc": None, "manifest": {}, "events": [], "closed": False}


class LiveRuns:
    """A single simulated plant and native session. Mutations return their resulting snapshot."""

    def __init__(self, *, transport="stdio", native_stderr=subprocess.DEVNULL):
        if transport not in ("stdio", "tcp"):
            raise ValueError("Unknown workbench transport")
        self._transport = transport
        self._native_stderr = native_stderr
        self._lock = threading.RLock()
        # Injection takes effect at an interval boundary. Manual STOP can also cancel a pending native reply.
        self._interval = threading.Lock()
        self._wake = threading.Event()
        self._thread = None
        self._closed = False
        self._state = _blank()
        self._requests = []

    def _copy(self, include_requests=False):
        with self._lock:
            state = dict(self._state)
            state["samples"] = list(state["samples"])
            state["events"] = list(state["events"])
            state["manifest"] = dict(state["manifest"])
            if include_requests:
                state["requests"] = list(self._requests)
        return deepcopy(state)

    def snapshot(self):
        return self._copy()

    def export(self):
        return {"format": "regain-studio-run-v1", **self._copy(include_requests=True)}

    def _event(self, kind, **fields):
        self._state["events"].append({"kind": kind, "utc": _utc(), "host_monotonic_ns": str(time.monotonic_ns()), **fields})

    def start(self, config):
        selected = _config(config)
        with self._lock:
            if self._closed or self._state["status"] != "idle" or (self._thread and self._thread.is_alive()):
                raise RuntimeError("Reset the terminal session before starting a new live run")
            session = "studio-" + uuid.uuid4().hex
            self._state = {**_blank(), "id": session, "status": "starting", "config": selected, "started_utc": _utc()}
            self._requests = []
            self._wake.clear()
            self._event("start_requested")
            self._thread = threading.Thread(target=self._run, args=(session, selected), name="regain-studio", daemon=True)
            self._thread.start()
        return self.snapshot()

    def stop(self):
        with self._lock:
            if self._state["status"] in ("starting", "running"):
                self._state.update(status="stopped", reason="Host stop requested", fault_pending=False, ended_utc=_utc())
                self._event("host_stop", physics_steps=self._state["steps"])
                self._wake.set()
        return self.snapshot()

    def fault(self, kind="pitch"):
        with self._interval, self._lock:
            if (self._state["status"] != "running" or self._state["fault_pending"] or
                    self._state["steps"] == INTERVALS * GROUP):
                raise RuntimeError("A running native session is required to inject a fault")
            self._state["fault_pending"] = True
            self._state["fault_kind"] = kind
            self._event("policy_kill_requested" if kind == "policy" else "synthetic_pitch_fault_requested",
                        physics_steps=self._state["steps"])
            self._wake.set()
        return self.snapshot()

    def reset(self):
        with self._lock:
            if self._closed or self._state["status"] in ("starting", "running"):
                raise RuntimeError("Stop the current live run before resetting")
            thread = self._thread
        if thread:
            thread.join(STARTUP_S + 5)
        with self._lock:
            if self._closed or self._thread is not thread or (thread and thread.is_alive()):
                raise RuntimeError("The native session is still closing")
            self._thread = None
            self._state = _blank()
            self._requests = []
        return self.snapshot()

    def close(self):
        with self._lock:
            self._closed = True
            self._state["closed"] = True
        self.stop()
        if self._thread:
            self._thread.join(STARTUP_S + 5)

    def _run(self, session, config):
        try:
            runtime = frozen_runtime(p1=True)
            plant, receipt = _restore(config["offset"])
            envelope = MATRIX["right_normal_envelope_fraction"][config["profile"]]
            with self._lock:
                if self._state["status"] != "starting":
                    return
                self._state.update(weight_n=float(plant.weight_n), envelope_n=float(plant.weight_n * envelope))
                self._state["manifest"] = {
                    **receipt, "g3_baseline_revision": runtime["production_revision"],
                    "production_freeze": "experiments/p1-1-runtime-v1.json", "transport": self._transport,
                    "production_elf_sha256": runtime["guest_elf_sha256"]["regain-loop"], "mujoco": mujoco.mj_versionString(),
                    "scenario": SCENARIO["id"], "seed": None, "deterministic_driver": True, "steps_per_interval": GROUP,
                    "physics_timestep_s": float(plant.model.opt.timestep), "requested_intervals": INTERVALS,
                    "display_interval_s": DISPLAY_PERIOD_S, "host_gate_timeout_ns": MATRIX["host_watchdog_ns"],
                    "host_interval_clock": "perf_counter_ns", "host_token_clock": "monotonic_ns",
                    "guest_watchdog_ns": 250000000, "right_normal_envelope_fraction": envelope,
                }

            command = native_command(session, config["arm"], float(plant.weight_n), envelope, p1=True, fault_panel=True,
                                     transport=self._transport,
                                     policy_budget_ms=config["policy_budget_ms"] if config["degraded"] else None)
            with RecordingSession(command, session, config["arm"], startup_timeout_s=STARTUP_S,
                                  timeout_ns=MATRIX["host_watchdog_ns"], stderr=self._native_stderr, transport=self._transport,
                                  allow_degraded=config["degraded"]) as peer:
                with self._lock:
                    if self._state["status"] != "starting":
                        return
                    self._state.update(ready=True, status="running")
                    self._event("native_ready", packet=peer.packet())
                self._transfer(plant, peer, session)
            with self._lock:
                self._state["manifest"]["channel_exit"] = peer.returncode
                if self._state["status"] == "running":
                    if peer.returncode != 0:
                        raise GateStopped("Native transport exited before clean shutdown")
                    self._state.update(status="completed", ended_utc=_utc())
                    self._event("completed", physics_steps=self._state["steps"])
        except Exception as exc:
            with self._lock:
                if self._state["status"] in ("starting", "running"):
                    reason = str(exc) or type(exc).__name__
                    if not self._state["ready"]:
                        reason = "QNX startup failed before READY. " + reason
                    self._state.update(status="fault", reason=reason,
                                       fault_pending=False, ended_utc=_utc())
                    self._event("session_failed", reason=self._state["reason"], physics_steps=self._state["steps"])

    def _transfer(self, plant, peer, session):
        origin = float(plant.data.time)
        for seq in range(1, INTERVALS + 1):
            release = time.monotonic()
            with self._interval:
                with self._lock:
                    if self._state["status"] != "running":
                        return
                    pending_fault = self._state.get("fault_kind") if self._state["fault_pending"] else None
                    inject = pending_fault == "pitch"
                    step = self._state["steps"]
                observed = plant.observation(session, seq, time.monotonic_ns())
                sent = {**observed, "torso_pitch_rad": 0.75} if inject else observed
                first_step, applied, approved_ns = step, None, None
                host_start = time.perf_counter_ns()

                def advance(value):
                    nonlocal step, applied, approved_ns
                    with self._lock:
                        if self._state["status"] != "running":
                            raise GateStopped("Host stop requested")
                        approved_ns = time.perf_counter_ns()
                        if inject:
                            raise GateStopped("Unexpected approval of the injected pitch, host withheld physics")
                        applied = value
                        for _ in range(GROUP):
                            step += 1
                            plant.transfer_step(smooth_fraction(step, SCENARIO["transfer_steps"]), SCENARIO["flexion_rad"], value)
                            self._state["steps"] = step
                            if reason := authority.abort_reason(authority.measure_step(plant, step, value), SCENARIO):
                                raise GateStopped(f"Plant stopped: {reason}")


                peer.last_body = None
                failure = None
                try:
                    if pending_fault == "policy":
                        peer.fault_policy("kill")
                        with self._lock:
                            self._state["fault_pending"] = False
                            self._state["policy_killed"] = True
                            self._wake.clear()
                            self._event("policy_killed", before_seq=seq, receipt=peer.packet())
                        peer.last_body = None
                    reply = peer.cycle(sent, advance)
                except (GateStopped, OSError, ValueError, subprocess.SubprocessError) as exc:
                    failure = str(exc) or type(exc).__name__
                    reply = None
                end_ns = time.perf_counter_ns()
                packet = peer.packet()
                # Only HostStepGate's identity-checked terminal reply can confirm native STOP.
                native_stop = (failure == "INVALID_OBS" and isinstance(packet, dict) and
                               packet.get("type") == "DECISION" and packet.get("status") == "STOP" and
                               packet.get("reason") == "INVALID_OBS" and packet.get("session_id") == session and
                               packet.get("seq") == seq and packet.get("host_sent_monotonic_ns") == sent["host_sent_monotonic_ns"])
                decision = reply.status if reply else ("STOP" if native_stop else "HOST_STOP")
                guest_phase = packet.get("phase") if isinstance(packet, dict) else None
                after = plant.observation(session, seq, time.monotonic_ns())
                sample = _sample(plant, after, origin, applied, decision, guest_phase)
                sample["guest_phase_source"] = packet.get("phase_source") if isinstance(packet, dict) else None
                service_ms = None
                if reply:
                    service_ms = (reply.decided_ns - reply.received_ns) / 1e6
                elif native_stop:
                    service_ms = (int(packet["decided_ns"]) - int(packet["received_ns"])) / 1e6
                sample.update(physics_steps=step-first_step, host_rtt_ms=(approved_ns-host_start)/1e6 if approved_ns else None,
                              guest_service_ms=service_ms, injected=inject)
                sample.update(host_ms=sample["host_rtt_ms"], guest_ms=sample["guest_service_ms"])
                with self._lock:
                    self._state["steps"] = step
                    self._state["samples"].append(sample)
                    self._requests.append({"seq": seq, "observed": observed, "sent": sent, "native_reply": packet,
                                           "host_start_ns": str(host_start), "host_end_ns": str(end_ns),
                                           "first_step": first_step, "last_step": step, "failure": failure})
                    if self._state["status"] == "stopped":
                        return
                    if failure:
                        self._state.update(status="fault", reason=failure, native_fault_confirmed=bool(inject and native_stop),
                                           fault_pending=False, ended_utc=_utc())
                        self._event("native_stop" if native_stop else "host_gate_stop", seq=seq, reason=failure)
                        return
            if seq < INTERVALS:
                self._wake.wait(max(0.0, release + DISPLAY_PERIOD_S - time.monotonic()))
