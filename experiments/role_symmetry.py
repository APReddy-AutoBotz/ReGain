"""Replay the frozen G3 restricted cell with independent own-side portable policy states."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import struct

from controller.core.policy import ARMS, Policy
from experiments.release_equivalence import G3
from experiments.matched_native import dump


def compare():
    original = json.loads((G3 / "results.json").read_bytes())
    trial = next(t for t in original["trials"] if t["arm"] == "C" and t["profile"] == "restricted"
                 and t["offset_m_s"] == 0 and t["repeat"] == 1)
    with gzip.open(G3 / "requests.jsonl.gz", "rt", encoding="utf-8") as stream:
        samples = [row["observation"] for row in map(json.loads, stream) if row["session_id"] == trial["session_id"]]
    if len(samples) != 260:
        raise ValueError("incomplete original G3 session")
    results = []
    swap_phase = {"right-support":"left-support", "left-support":"right-support",
                  "unknown":"unknown", "double-support":"double-support"}
    for arm in ARMS:
        for side, other in (("left","right"),("right","left")):
            a,b = (Policy(arm, weight_n=trial["weight_n"], envelope_fraction=0.8, side=s) for s in (side,other))
            digest = hashlib.sha256()
            for sample in samples:
                mirrored = {**sample,"left":sample["right"],"right":sample["left"]}
                x,y = a.propose(sample),b.propose(mirrored)
                if (struct.pack(">d", x.command) != struct.pack(">d", y.command)
                        or x.reason != y.reason or y.phase != swap_phase[x.phase]):
                    raise ValueError(f"symmetry mismatch for {arm}, {side}, sequence {sample['seq']}")
                digest.update(struct.pack(">d", x.command))
            results.append({"arm":arm,"original_side":side,"comparisons":len(samples),"command_sha256":digest.hexdigest()})
    return {"status":"PASS","mode":"HOST-ONLY replay","source_session":trial["session_id"],"cases":results}


if __name__ == "__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("receipt",type=Path)
    args=ap.parse_args()
    dump(args.receipt,compare())
