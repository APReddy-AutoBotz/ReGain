"""Audit captured native READY/DECISION records and per-case exit checks, separately from live host-gate trials."""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from protocol.native_loop import _decision


INGRESS = ("version", "session", "skipped", "invalid_flag", "malformed_json", "nan", "negative_normal",
           "empty", "oversize", "short_header", "short_body")
FAULTS = {"positive_bound": ("A", "BOUNDS"), "negative_bound": ("B", "BOUNDS"),
          "nonfinite_candidate": ("C", "BOUNDS"), "excess_slew": ("C-ablation", "SLEW")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native_transcript", type=Path)
    args = parser.parse_args()
    text = args.native_transcript.read_text(encoding="utf-8-sig")
    frames, cases = {}, {}
    for line in text.splitlines():
        if line.startswith("frame "):
            _, case, body = line.split(" ", 2)
            frames.setdefault(case, []).append(body)
        elif line.startswith("case="):
            entries = dict(x.split("=", 1) for x in line.split())
            assert entries["case"] not in cases
            cases[entries["case"]] = entries
    matrix = (*INGRESS, "duplicate", "fresh_valid", *FAULTS)
    assert set(cases) == set(frames) == set(matrix)
    for name in matrix:
        observed = frames[name]
        arm = FAULTS[name][0] if name in FAULTS else "A"
        ready = {"type":"READY","version":1,"generation":1,"session_id":"wire-fixture","arm":arm}
        obj = json.loads(observed[0])
        assert obj == ready and all(type(obj[k]) is type(v) for k,v in ready.items())
        info = cases[name]
        assert info["bounded_exit"] == "1" and info["status"] == "PASS"
        assert int(info["child_exit"]) == (0 if name == "fresh_valid" else 1)
        assert len(observed) == (1 if name in INGRESS else 2)
        if len(observed) == 2:
            d = _decision(observed[1].encode())
            assert (d.generation,d.session_id,d.seq,d.host_token) == (1,"wire-fixture",1,"31")
            if name in FAULTS:
                assert d.status == "REJECTED" and d.reason == FAULTS[name][1] and d.command is None
            else:
                assert d.status == "APPROVED" and d.reason == "OK" and d.command == 0
    assert re.search(r"(?m)^guest_exit=0 ", text) and "wire_native_matrix=PASS" in text
    print(json.dumps({"status":"PASS","wire_cases":len(matrix),"rejected_wire_without_decision":list(INGRESS),
                      "duplicate_approvals":1,"duplicate_additional_approvals":0,
                      "rejected_candidates":{k:v[1] for k,v in FAULTS.items()},"fresh_approvals":1},indent=2))


if __name__ == "__main__":
    main()
