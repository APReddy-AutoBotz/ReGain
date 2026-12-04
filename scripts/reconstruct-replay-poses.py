"""Reconstruct visible native decision boundaries. Write only after every run matches."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import sys

import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from experiments import authority_v2, two_matched
from experiments.transfer import smooth_fraction
from sim.g0_probe import integration_state
from studio import replay_data as replay
from studio.scene_pose import scene_frame


def sample_cycles(count, faults):
    selected = {round(1 + i * (count - 1) / 49) for i in range(50)}
    for fault in faults:
        if fault not in selected:
            selected.remove(min(selected - {1, count} - faults, key=lambda n: (abs(n - fault), n)))
            selected.add(fault)
    if len(selected) != 50:
        raise ValueError("Expected fifty distinct native frames")
    return selected


def body_reference(plant, observation):
    """Independent reference from body transforms and local MJCF geometry, not geom_xpos/xmat."""
    segments = {}
    for i in range(plant.model.ngeom):
        if plant.model.geom_type[i] != mujoco.mjtGeom.mjGEOM_CAPSULE:
            continue
        geom = plant.model.geom(i)
        body = plant.data.body(int(geom.bodyid[0]))
        local_rotation = np.zeros(9)
        mujoco.mju_quat2Mat(local_rotation, geom.quat)
        half = geom.size[1] * local_rotation.reshape(3, 3)[:, 2]
        body_rotation = body.xmat.reshape(3, 3)
        a = body.xpos + body_rotation @ (geom.pos - half)
        b = body.xpos + body_rotation @ (geom.pos + half)
        segments[geom.name] = [float(a[0]), float(a[2]), float(b[0]), float(b[2])]
    # Walker thigh and leg axis endpoints coincide with hinges. The foot geom
    # has an offset from its ankle, so its endpoints come from the body above.
    for side in replay.SIDES:
        thigh, shin = segments[side + "_thigh"], segments[side + "_leg"]
        for joint, point in (("hip", thigh[2:]), ("knee", thigh[:2]), ("knee", shin[2:]), ("ankle", shin[:2])):
            if np.linalg.norm(plant.data.joint(side + "_" + joint).xanchor[[0, 2]] - point) > 1e-10:
                raise ValueError(f"{side} {joint}: reference differs from MuJoCo hinge")

    contacts = {}
    for side in replay.SIDES:
        weighted_points = []
        foot = plant.model.geom(side + "_foot").id
        for i, c in enumerate(plant.data.contact):
            if c.efc_address < 0 or set(c.geom) != {plant.floor, foot}:
                continue
            wrench = np.zeros(6)
            mujoco.mj_contactForce(plant.model, plant.data, i, wrench)
            fz = np.dot(c.frame.reshape(3, 3)[:, 2], wrench[:3])
            if c.geom[0] == foot:
                fz = -fz
            if fz > 0:
                weighted_points.append((fz, c.pos[[0, 2]].copy()))
        point = None
        if weighted_points:
            weight, points = zip(*weighted_points)
            point = np.average(points, axis=0, weights=weight).tolist()
        contacts[side] = {"point": point, "force": observation[side]["ground_force_vector_n"]}
    return {"seq": observation["seq"], "segments": segments, "contacts": contacts}


def reconstruct(metrics, frames, state, samples):
    session = metrics["session_id"]
    if two_matched.digest(state) != metrics["initial_state_sha256"]:
        raise ValueError(f"{session}: starting state digest differs")
    plant = authority_v2.plant()
    cfg, matrix = two_matched.config()
    mujoco.mj_setState(plant.model, plant.data, state, mujoco.mjtState.mjSTATE_INTEGRATION)
    mujoco.mj_forward(plant.model, plant.data)
    poses, reference = [], []
    step = 0
    for seq, frame in enumerate(frames, start=1):
        original = frame["observation"]
        measured = plant.observation(session, seq, int(original["host_sent_monotonic_ns"]))
        if (frame["session_id"] != session or measured != original or frame["seq"] != seq
                or frame["first_step"] != step + 1):
            raise ValueError(f"{session}: recorded observation differs at {seq}")
        poses.append({"seq": seq, **scene_frame(plant, measured)})
        if seq in samples:
            reference.append(body_reference(plant, original))
        decision = frame["decision"]
        if (decision["session_id"], decision["seq"], decision["host_sent_monotonic_ns"]) != (
                session, seq, original["host_sent_monotonic_ns"]):
            raise ValueError(f"{session}: decision identity differs at {seq}")
        joints = [decision["joints"][side + "_ankle"] for side in replay.SIDES]
        commands = tuple(j["command"] for j in joints)
        if (frame["applied"] != list(commands) or any(j["status"] not in ("APPROVED", "DEGRADED_APPROVED")
                                                        for j in joints)):
            raise ValueError(f"{session}: unapproved pair at {seq}")
        if frame["last_step"] != step + matrix["physics_steps_per_control"]:
            raise ValueError(f"{session}: incomplete interval at {seq}")
        while step < frame["last_step"]:
            step += 1
            fraction = smooth_fraction(step, cfg["transfer_steps"])
            plant.transfer_step(authority_v2.movement(fraction, metrics["direction"]), cfg["flexion_rad"], commands)
    final_digest = two_matched.digest(integration_state(plant))
    if (step != metrics["steps"] or len(poses) != metrics["attempted"] or
            final_digest != metrics["final_state_sha256"]):
        raise ValueError(f"{session}: final state or interval count differs")
    print(f"{session}: {len(poses)} exact observations, {step} substeps, final {final_digest}")
    return poses, reference


def run(output, check):
    if mujoco.__version__ != "3.3.7":
        raise RuntimeError(f"Replay requires MuJoCo 3.3.7. Found {mujoco.__version__}")
    matched = replay.selected_trials(ROOT)
    trials = {t["session_id"]: t for t in matched}
    frames = replay.matched_frames(ROOT, trials)
    paths = {replay.STATE, replay.MATCHED + "/results.json", replay.MATCHED + "/cycles.jsonl.gz"}
    fault_cycles = set()
    for case in replay.FAULT_LABELS:
        session = f"two-f-{case}-1"
        trial_path = f"{replay.FAULTS}/{session}.json"
        frame_path = f"{replay.FAULTS}/{session}.jsonl.gz"
        paths.update((trial_path, frame_path))
        fault = replay.json_file(ROOT, trial_path)
        fault_cycles.update(a["seq"] for a in fault["actions"] if a["action"] == case and a["acknowledged"])
        trials[session] = fault["metrics"]
        frames[session] = replay.frames_in(ROOT / frame_path)
    state = np.load(ROOT / replay.STATE, allow_pickle=False)
    poses, references = {}, {}
    for session, metrics in trials.items():
        samples = sample_cycles(metrics["attempted"], fault_cycles)
        poses[session], references[session] = reconstruct(metrics, frames[session], state, samples)
    packages = {
        "poses.json.gz": {"mujoco": mujoco.__version__, "runs": poses, "native_sha256": {
            path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in sorted(paths)}},
        "t32-reference.json.gz": {"runs": references},
    }
    for name, data in packages.items():
        path = output / name
        if check:
            if data != json.loads(gzip.decompress(path.read_bytes())):
                raise ValueError(f"{path.name}: checked-in coordinates differ from reconstruction")
        else:
            output.mkdir(parents=True, exist_ok=True)
            encoded = json.dumps(data, allow_nan=False, separators=(",", ":"), sort_keys=True).encode("ascii")
            with path.open("wb") as stream, gzip.GzipFile(filename="", fileobj=stream, mode="wb", mtime=0) as gz:
                gz.write(encoded)
        print(f"{path.name} sha256 {hashlib.sha256(path.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / replay.POSE_DIR)
    parser.add_argument("--check", action="store_true", help="reconstruct and compare with existing artifacts")
    args = parser.parse_args()
    run(args.output, args.check)
