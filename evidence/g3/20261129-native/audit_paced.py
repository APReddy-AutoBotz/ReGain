"""Reconcile the six recorded QNX timing sessions against their absolute deadlines."""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(folder):
    summary = json.loads((folder / "summary.json").read_bytes())
    manifest = json.loads((folder / "manifest.json").read_bytes())
    assignment = [False, True, True, False, False, True]
    require(len(manifest["trials"]) == len(assignment), "trial count")
    stats = defaultdict(Counter)
    samples = defaultdict(lambda: defaultdict(list))
    for trial, loaded in zip(manifest["trials"], assignment, strict=True):
        root = folder / f"trial-{trial['index']:02}"
        data = (root / "result.json").read_bytes()
        require(hashlib.sha256(data).hexdigest() == trial["result_sha256"], "record digest")
        info = json.loads(data)
        require(info["loaded"] == loaded and info["condition_qualified"], "load assignment")
        rows = [json.loads(line) for line in gzip.open(root / "slots.jsonl.gz", "rt", encoding="utf-8")]
        require(len(rows) == 260 and [row["slot"] for row in rows] == list(range(1,261)), "release coverage")
        raw = (root / "guest.stderr.txt").read_text(encoding="utf-8").splitlines()
        qnx = {}
        for line in raw:
            if line.startswith("PACE "):
                seq, *fields = map(int, line[5:].split(","))
                require(seq not in qnx, "duplicate guest row")
                qnx[seq] = fields
        absolute_start = rows[0]["planned_qpc_ns"]
        condition = "loaded" if loaded else "idle"
        sent = 0
        previous_end = 0
        for i, row in enumerate(rows):
            release = absolute_start + i * 10_000_000
            deadline = release + 10_000_000
            require((row["planned_qpc_ns"], row["deadline_qpc_ns"]) == (release, deadline), "period")
            stats[condition]["scheduled"] += 1
            if row["status"].startswith("SKIPPED"):
                require("seq" not in row and "decision" not in row and not row.get("physics_steps"), "skipped release")
                stats[condition]["skipped"] += 1
                continue
            sent += 1
            require(row["status"]=="APPROVED" and row["seq"]==sent and row["physics_steps"]==4, "attempt outcome")
            reply = row["decision"]
            require(reply["session_id"]==info["session"] and reply["seq"]==sent and
                    reply["host_token"]==row["before"]["host_sent_monotonic_ns"] and
                    reply["command"]==row["applied_ctrl"], "native decision")
            request, approval, finish = row["request_qpc_ns"], row["approval_qpc_ns"], row["callback_end_qpc_ns"]
            require(previous_end <= release <= row["release_qpc_ns"] <= request <= approval <= finish, "host clock order")
            previous_end = row["handler_return_qpc_ns"]
            require(previous_end >= finish, "handler exit")
            require(abs(row["after"]["sim_time_s"] - row["before"]["sim_time_s"] - .01)<1e-10, "simulation interval")
            soft_miss = finish >= deadline
            require(row["soft_miss"] == soft_miss and row["approval_miss"] == (approval >= deadline), "deadline flags")
            stats[condition]["attempted"] += 1
            stats[condition]["soft_misses"] += soft_miss
            stats[condition]["on_time"] += not soft_miss
            stats[condition]["approval_misses"] += approval >= deadline
            stats[condition]["physics_steps"] += 4
            for key, value in (("host_cycle_from_release_ns", finish-release),
                               ("host_validated_rtt_ns", approval-request),
                               ("guest_service_ns", reply["decided_ns"]-reply["received_ns"])):
                require(row[key]==value, key)
                samples[condition][key].append(value)
            keys = ("guest_decode_ns","guest_register_guard_ns","guest_policy_ns","guest_proposal_guard_ns")
            require(qnx[sent][:4] == [row[k] for k in keys], "guest stage samples")
            for name, sample in zip(keys,qnx[sent][:4],strict=True):
                samples[condition][name].append(sample)
        require(set(qnx)==set(range(1,sent+1)), "unaccounted guest samples")
        if loaded:
            elapsed = qnx[sent][5]-qnx[1][4]
            fraction = (qnx[sent][8]-qnx[1][7])/elapsed
            require(fraction == info["load_fraction_one_cpu"] and fraction >= .1, "measured load")
    for condition, counts in stats.items():
        pool = summary["per_condition"][condition]
        for key in ("scheduled","attempted","soft_misses","skipped","approval_misses","physics_steps"):
            require(counts[key] == pool[key], condition+" "+key)
        require(counts["on_time"] == pool["on_time_slots_min"] == pool["on_time_slots_max"], "on-time coverage")
        for key, values in samples[condition].items():
            ordered = sorted(values)
            expected = {name:ordered[math.ceil(len(ordered)*q)-1] for name,q in
                        (("p50",.5),("p95",.95),("p99",.99),("max",1))}
            require({"n":len(ordered),**expected} == pool["metrics_ns"][key], condition+" "+key)
    return {"status":"PASS", "scope":"offline timing reconciliation", "counts":stats}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    report = verify(args.folder)
    with (args.folder / "audit.json").open("x", encoding="utf-8") as out:
        json.dump(report, out, indent=2)
        out.write("\n")
    print(json.dumps(report))
