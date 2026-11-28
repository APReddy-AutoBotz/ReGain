"""HOST-REPLAY of recorded native approvals to verify the saved physics observations and driver progression."""

import gzip
import hashlib
import json
from pathlib import Path
import sys

import mujoco

run = Path(__file__).resolve().parent
root = run.parents[2]
sys.path.insert(0, str(root))
from experiments import authority
from experiments.transfer import TransferWalker, smooth_fraction
from sim.g0_probe import integration_state


def sensors(sample):
    return {k:v for k,v in sample.items() if k not in ("host_sent_monotonic_ns", "session_id", "seq")}


cfg = {**json.loads(authority.CONFIG.read_bytes()), **json.loads(authority.FREE_PITCH_CONFIG.read_bytes())}
initial, failed = authority.condition(cfg, 0.0)
assert failed is None
rows = [json.loads(line) for line in gzip.open(run / "cycles.jsonl.gz", "rt")]
manifest = json.loads((run / "manifest.json").read_bytes())
assert all(hashlib.sha256((run / p).read_bytes()).hexdigest() == v for p, v in manifest["output_sha256"].items())
result = {"mode": "HOST-REPLAY OF RECORDED QNX APPROVALS", "arms": {}, "identical_signed_physics_observations": True}
for arm in manifest["arms"]:
    plant = TransferWalker(free_pitch=True)
    mujoco.mj_setState(plant.model, plant.data, initial, mujoco.mjtState.mjSTATE_INTEGRATION)
    mujoco.mj_forward(plant.model, plant.data)
    samples = [r for r in rows if r["arm"] == arm]
    assert len(samples) == manifest["planned_cycles_per_arm"]
    for seq, r in enumerate(samples, 1):
        d = r["decision"]
        assert d["status"] == "APPROVED" and d["seq"] == seq == r["before"]["seq"]
        assert d["session_id"] == r["before"]["session_id"] and d["host_token"] == r["before"]["host_sent_monotonic_ns"]
        assert hashlib.sha256(integration_state(plant).astype("<f8").tobytes()).hexdigest() == r["initial_state_sha256"]
        assert sensors(plant.observation("audit", seq, seq)) == sensors(r["before"])
        for step in range(4 * (seq-1) + 1, 4 * seq + 1):
            plant.transfer_step(smooth_fraction(step, cfg["transfer_steps"]), cfg["flexion_rad"], d["command"])
            assert authority.abort_reason(authority.measure_step(plant, step, d["command"]), cfg) is None
        assert sensors(plant.observation("audit", seq+1, seq+1)) == sensors(r["after"])
    result["arms"][arm] = {
        "native_approvals_and_observation_pairs_checked": len(samples),
        "independently_integrated_recorded_command_substeps": 4 * len(samples),
        "max_post_right_resultant_n_across_120_control_endpoints": max(r["after"]["right"]["resultant_force_n"] for r in samples),
        "command_cycle_11": samples[10]["decision"]["command"],
        "post_right_resultant_n_cycle_11": samples[10]["after"]["right"]["resultant_force_n"],
        "command_cycle_50": samples[49]["decision"]["command"],
        "post_right_resultant_n_cycle_50": samples[49]["after"]["right"]["resultant_force_n"]}
print(json.dumps(result, indent=2))
