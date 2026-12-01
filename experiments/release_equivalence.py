"""T22. Compare all approved native commands by matrix cell and reintegrate the candidate."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import struct

from experiments import matched_native, readback_matched_native
from experiments.g3_transport import P1_FREEZE, V2_FREEZE

G3 = matched_native.ROOT / "evidence/g3/20261129-native/matched"


def commands(folder):
    manifest = json.loads((folder / "manifest.json").read_bytes())
    results = json.loads((folder / "results.json").read_bytes())
    if manifest["mode"] != "NATIVE QNX LOCKSTEP" or results["status"] != "PASS":
        raise ValueError("incomplete native matched study")
    for name in ("requests.jsonl.gz", "results.json", "states.jsonl.gz", "physics.csv.gz"):
        with (folder / name).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != manifest["artifact_sha256"][name]:
                raise ValueError(f"artifact hash mismatch: {name}")
    sessions = {}
    cells = {}
    for stage, group, cycles, expected in (("conditioning", "conditioning", 400, 10),
                                            ("scored", "trials", 260, 120)):
        if len(results[group]) != expected:
            raise ValueError(f"incomplete {stage} matrix")
        for item in results[group]:
            key = (stage, item["offset_m_s"], item["repeat"], item["profile"], item["arm"])
            sid = item["session_id"]
            if (key in cells or sid in sessions or item["stage"] != stage or not item["completed"]
                    or item["approved"] != cycles or item["attempted"] != cycles or item["channel_exit"] != 0):
                raise ValueError(f"duplicate or incomplete cell: {key}")
            cells[key] = bytearray()
            sessions[sid] = (key, cycles)
    with gzip.open(folder / "requests.jsonl.gz", "rt", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            sid, seq = row["session_id"], row["seq"]
            key, cycles = sessions[sid]
            reply = row["native_reply"]
            command = row["approved_command"]
            if (seq != len(cells[key]) // 8 + 1 or seq > cycles or row["status"] != "APPROVED"
                    or reply["status"] != "APPROVED" or reply["session_id"] != sid or reply["seq"] != seq
                    or type(command) not in (int, float) or type(reply["ankle_ctrl"]) not in (int, float)
                    or struct.pack(">d", command) != struct.pack(">d", reply["ankle_ctrl"])):
                raise ValueError(f"invalid approval at {key} cycle {seq}")
            cells[key].extend(struct.pack(">d", command))
    if any(len(cells[key]) != cycles * 8 for key, cycles in sessions.values()):
        raise ValueError("missing approved commands")
    return cells, set(sessions)


def verify(candidate):
    manifest = json.loads((candidate / "manifest.json").read_bytes())
    freeze = V2_FREEZE if manifest["test_ids"] == ["T26"] else P1_FREEZE
    pin = json.loads(freeze.read_bytes())["guest_elf_sha256"]["regain-loop"]
    if (manifest["native_elf_sha256"] != pin or manifest["test_ids"] not in (["T22"], ["T26"]) or
            manifest["input_sha256"].get(freeze.relative_to(matched_native.ROOT).as_posix()) != matched_native.source_hash(freeze)):
        raise ValueError("candidate was not recorded with the current P1 freeze")
    expected, reference_ids = commands(G3)
    actual, candidate_ids = commands(candidate)
    if reference_ids & candidate_ids or expected.keys() != actual.keys():
        raise ValueError("candidate must contain new sessions for the exact G3 matrix")
    for key, original in expected.items():
        if original != actual[key]:
            seq = next(i // 8 + 1 for i in range(0, len(original), 8)
                       if original[i:i+8] != actual[key][i:i+8])
            raise ValueError(f"command bits differ at {key} cycle {seq}")
    return {"commands": "PASS", "conditioning": 10, "scored": 120, "approved_commands": 35200,
            "production_sha256": pin, "physics": readback_matched_native.replay(candidate)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    result = verify(args.candidate)
    with (args.candidate / "equivalence.json").open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2)
        out.write("\n")
    print(json.dumps(result))
