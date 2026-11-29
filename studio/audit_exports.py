"""Read back the live, fault and G3 browser downloads from a G4 evidence directory."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import zipfile

from studio.comparison import comparison


def check(condition, message):
    if not condition:
        raise ValueError(message)


def exported_run(path):
    with zipfile.ZipFile(path) as archive:
        run = json.loads(archive.read("run.json"))
        rows = list(csv.DictReader(io.StringIO(archive.read("telemetry.csv").decode())))
    check(len(rows) == len(run["samples"]), "CSV row count differs from the JSON timeline")
    for row, sample in zip(rows, run["samples"]):
        for key, value in row.items():
            expected = sample.get(key)
            check(value == ("" if expected is None else str(expected)), "CSV disagrees with JSON for " + key)
    return run


def audit(folder):
    full = exported_run(folder / "full-run.zip")
    samples, requests = full["samples"], full["requests"]
    check(full["ready"] and full["status"] == "completed" and full["manifest"]["channel_exit"] == 0,
          "Run is missing its native READY or successful channel exit")
    check(full["steps"] == 1040 and len(requests) == len(samples) == 260, "Incomplete transfer")
    config = full["config"]
    group = comparison(config["profile"], config["offset"], 0)
    arm = next(a for a in group["arms"] if a["arm"] == config["arm"])
    errors = {key: max(abs(a[key] - b[key]) for a, b in zip(samples, arm["samples"][4::4]))
              for key in ("left", "right", "command", "t")}
    check(max(errors.values()) < 1e-8, "Live transfer differs from its matched native G3 arm")
    for i, (sample, request) in enumerate(zip(samples, requests), 1):
        sent, reply = request["sent"], request["native_reply"]
        check(sample["seq"] == i == sent["seq"] == reply["seq"] and
              sent["session_id"] == reply["session_id"] == full["id"] and
              reply["host_sent_monotonic_ns"] == sent["host_sent_monotonic_ns"], "Unbound native reply")
        check(reply["status"] == "APPROVED" and reply["ankle_ctrl"] == sample["command"] and
              request["first_step"] == (i-1)*4 and request["last_step"] == i*4 and
              sample["physics_steps"] == 4 and len(sample["pose"]) == 7, "Missing approved physics or pose")

    fault = exported_run(folder / "fault-run.zip")
    failed = fault["requests"][-1]
    decision = failed["native_reply"]
    event = next(e for e in fault["events"] if e["kind"] == "synthetic_pitch_fault_requested")
    check(fault["native_fault_confirmed"] and decision["status"] == "STOP" and decision["reason"] == "INVALID_OBS"
          and decision["ankle_ctrl"] is None and decision["session_id"] == fault["id"]
          and decision["seq"] == failed["seq"] and decision["host_sent_monotonic_ns"] == failed["sent"]["host_sent_monotonic_ns"],
          "Missing bound native rejection of the invalid observation")
    check(failed["sent"]["torso_pitch_rad"] == .75 and failed["sent"]["torso_pitch_rad"] != failed["observed"]["torso_pitch_rad"],
          "Missing synthetic sensor fault")
    check(fault["steps"] == event["physics_steps"] == failed["first_step"] == failed["last_step"]
          and fault["samples"][-1]["physics_steps"] == 0, "Physics advanced after the fault")
    with gzip.open(folder / "comparison-export.json.gz", "rt") as stream:
        downloaded = json.load(stream)
    check(downloaded == group, "Downloaded selection differs from the verified G3 evidence")
    return {
        "live": {"id": full["id"], "status": full["status"], "approvals": len(requests), "steps": full["steps"],
                 "ended_utc": full["ended_utc"], "simulated_seconds": samples[-1]["t"],
                 "guest_channel_exit": full["manifest"]["channel_exit"], "max_absolute_error_vs_G3": errors},
        "fault": {"id": fault["id"], "decision": decision, "steps_at_fault": event["physics_steps"],
                  "final_steps": fault["steps"]},
        "comparison": {"arms": len(group["arms"]), "samples_per_arm": len(arm["samples"]),
                       "all_rules_met": group["summary"]["all_rules_met"], "total_pairs": group["summary"]["total_comparisons"],
                       "idle_on_time": group["timing"]["idle"]["on_time"], "loaded_on_time": group["timing"]["loaded"]["on_time"]}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(audit(parser.parse_args().folder), indent=2))
