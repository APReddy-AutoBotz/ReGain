"""Host-only sign check and quasi-static distal free-body analysis of the G3 archive."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path

import mujoco
import numpy as np

from experiments import authority
from experiments.transfer import TransferWalker, smooth_fraction
from sim.g0_probe import integration_state

ROOT = Path(__file__).resolve().parents[1]
G3 = ROOT / "evidence/g3/20261129-native/matched"


def static_sign():
    plant = TransferWalker(free_pitch=True)
    m, d = plant.model, plant.data
    d.joint("rootz").qpos[0] += 1
    m.opt.gravity[:] = 0
    j = d.joint("left_knee")
    knee_range = np.rad2deg(m.joint("left_knee").range)
    np.testing.assert_allclose(knee_range, [-150, 0])
    geometry = []
    for angle in (0, -30):
        j.qpos[0] = np.deg2rad(angle)
        mujoco.mj_forward(m, d)
        geometry.append(float(np.linalg.norm(d.joint("left_ankle").xanchor - d.joint("left_hip").xanchor)))
    assert geometry[1] < geometry[0]
    accelerations = []
    torques = []
    for command in (-0.02, 0.0, 0.02):
        d.actuator("left_knee").ctrl[0] = command
        mujoco.mj_forward(m, d)
        torques.append(float(j.qfrc_actuator[0]))
        accelerations.append(float(j.qacc[0]))
    np.testing.assert_allclose(torques, [-1, 0, 1])
    assert accelerations[0] < 0 == accelerations[1] < accelerations[2]
    return dict(status="PASS", range_deg=knee_range.tolist(), angles_deg=[0, -30],
                hip_to_ankle_m=geometry, applied_nm=torques, acceleration_rad_s2=accelerations,
                test="Airborne at rest with gravity off, then +/-1 Nm at -30 deg")


def static_moment(plant):
    """Extension torque needed to balance measured external moments about the knee."""
    m, d = plant.model, plant.data
    knee = d.joint("left_knee")
    moment = np.zeros(3)
    for name in ("left_leg", "left_foot"):
        body = d.body(name)
        moment += np.cross(body.xipos - knee.xanchor, m.body(name).mass[0] * m.opt.gravity)
    foot = m.geom("left_foot").id
    for i in range(d.ncon):
        c = d.contact[i]
        if c.efc_address < 0 or set(c.geom) != {foot, plant.floor}:
            continue
        wrench = np.zeros(6)
        mujoco.mj_contactForce(m, d, i, wrench)
        rotation = c.frame.reshape(3, 3).T
        sign = 1 if c.geom[1] == foot else -1
        moment += sign * (np.cross(c.pos - knee.xanchor, rotation @ wrench[:3]) + rotation @ wrench[3:])
    return max(0.0, -float(moment @ knee.xaxis))


def calibrate():
    manifest = json.loads((G3 / "manifest.json").read_bytes())
    for name, digest in manifest["artifact_sha256"].items():
        assert hashlib.sha256((G3 / name).read_bytes()).hexdigest() == digest, name
    cfg = json.loads(authority.CONFIG.read_bytes())
    trials = [t for t in json.loads((G3 / "results.json").read_bytes())["trials"]
              if t["arm"] == "A" and t["profile"] == "nominal" and t["offset_m_s"] == 0]
    assert len(trials) == 2
    with gzip.open(G3 / "states.jsonl.gz", "rt") as f:
        snapshots = {s["conditioning_id"]: s for s in map(json.loads, f)}
    wanted = {t["session_id"]: [] for t in trials}
    with gzip.open(G3 / "requests.jsonl.gz", "rt") as f:
        for rec in map(json.loads, f):
            if rec["session_id"] in wanted:
                wanted[rec["session_id"]].append(rec)
    repeats = []
    for trial in trials:
        p = TransferWalker(free_pitch=True)
        state = base64.b64decode(snapshots[trial["conditioning_id"]]["data_base64"])
        assert hashlib.sha256(state).hexdigest() == trial["initial_state_sha256"]
        mujoco.mj_setState(p.model, p.data, np.frombuffer(state, dtype="<f8").copy(), mujoco.mjtState.mjSTATE_INTEGRATION)
        mujoco.mj_forward(p.model, p.data)
        threshold = p.weight_n * 0.5
        loaded_cycle = None
        peak = dict(holding_nm=0)
        for seq, rec in enumerate(wanted[trial["session_id"]], 1):
            obs = rec["observation"]
            assert rec["seq"] == seq and rec["status"] == "APPROVED"
            assert p.observation(rec["session_id"], seq, int(obs["host_sent_monotonic_ns"])) == obs
            if loaded_cycle is None and obs["left"]["normal_force_n"] > threshold:
                loaded_cycle = seq
                crossing_force = obs["left"]["normal_force_n"]
                previous_force = prior_force if seq > 1 else None
            prior_force = obs["left"]["normal_force_n"]
            for step in range(rec["first_step"], rec["last_step"] + 1):
                p.transfer_step(smooth_fraction(step, cfg["transfer_steps"]), cfg["flexion_rad"], rec["approved_command"])
                left_n = p.ground_forces()[0]["left"][2]
                if left_n > threshold:
                    moment = static_moment(p)
                    if moment > peak["holding_nm"]:
                        peak = dict(holding_nm=moment, step=step, cycle=seq, left_normal_n=float(left_n))
        digest = hashlib.sha256(integration_state(p).astype("<f8").tobytes()).hexdigest()
        assert seq == 260 and step == 1040 and digest == trial["final_state_sha256"]
        assert loaded_cycle is not None and peak["holding_nm"] > 0
        repeats.append(dict(session_id=trial["session_id"], final_state_sha256=digest, peak=peak,
                            loaded_cycle=loaded_cycle, crossing_normal_n=crossing_force, prior_normal_n=previous_force))
    assert repeats[0]["peak"] == repeats[1]["peak"] and repeats[0]["loaded_cycle"] == repeats[1]["loaded_cycle"]
    return dict(status="PASS", model_weight_n=p.weight_n, threshold_n=threshold, repeats=repeats,
                capacities_nm=[repeats[0]["peak"]["holding_nm"] * k for k in (0.5, 1, 1.5)],
                loaded_cycle=loaded_cycle, g3_artifact_sha256=manifest["artifact_sha256"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=("sign", "calibrate"))
    ap.add_argument("new_output", type=Path)
    args = ap.parse_args()
    result = static_sign() if args.stage == "sign" else calibrate()
    args.new_output.parent.mkdir(parents=True, exist_ok=True)
    with args.new_output.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    print(json.dumps(result, indent=2))
