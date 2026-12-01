"""T24. Replay one frozen restricted C session on QNX and the portable policy."""
import argparse
import gzip
import json
from pathlib import Path

from controller.core.policy import Policy
from experiments.g3_transport import native_command
from experiments.matched_native import RecordingSession
from experiments.release_equivalence import G3


def compare():
    result = json.loads((G3 / "results.json").read_bytes())
    cell, = (t for t in result["trials"] if t["arm"] == "C" and t["profile"] == "restricted"
             and t["offset_m_s"] == 0 and t["repeat"] == 1)
    sid = cell["session_id"]
    with gzip.open(G3 / "requests.jsonl.gz", "rt", encoding="utf-8") as f:
        records = [row for row in map(json.loads, f) if row["session_id"] == sid]
    policy = Policy("C", weight_n=cell["weight_n"], envelope_fraction=0.8)
    cmd = native_command(sid, "C", cell["weight_n"], 0.8, p1=True)
    rows = []
    with RecordingSession(cmd, sid, "C", startup_timeout_s=20) as peer:
        for record in records:
            obs = record["observation"]
            expected = policy.propose(obs)
            response = peer.cycle(obs, lambda command: None)
            rows.append({"seq": response.seq, "native_phase": response.phase, "portable_phase": expected.phase,
                         "phase_source": peer.packet().get("phase_source")})
    ok = (peer.returncode == 0 and len(rows) == 260 and all(row["native_phase"] == row["portable_phase"]
          and row["phase_source"] == "policy" for row in rows))
    return {"test": "T24", "mode": "native QNX observation replay / host portable policy",
            "physics_steps": 0, "g3_session": sid, "status": "PASS" if ok else "FAIL", "cycles": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = compare()
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(result["status"], len(result["cycles"]), "cycles")
    raise SystemExit(result["status"] != "PASS")
