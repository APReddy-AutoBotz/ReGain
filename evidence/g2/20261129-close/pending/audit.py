"""Reconcile a five-run native fault and reset series against the fixed acceptance plan."""
import argparse
import json
from pathlib import Path
import re


def audit(folder, series):
    faults = {"policy-exit": ("DISCONNECTED", 1), "supervisor-exit": ("guest stream disconnected", 143),
              "policy-hang": ("TIMEOUT", 1)}
    controls = {}
    checks = {}
    inputs = {}
    hashes = {}
    for case in (*faults, "reset-active", "reset-passive"):
        base = folder / (case + "-" + series)
        record = json.loads(base.with_suffix(".json").read_text(encoding="utf-8"))
        stderr = base.with_suffix(".stderr.txt").read_text(encoding="utf-8-sig")
        outcomes = record["episodes"]
        observed_rc = [int(x) for x in re.findall(r"^native_exit=(\d+)$", stderr, re.M)]
        is_fault = case in faults
        expected_rc = faults[case][1] if is_fault else 0
        checks[case] = {
            "native_ready_and_exit": record.get("ready") is True and observed_rc == [expected_rc],
            "host_result": record["status"] == "PASS" and not record["pending"],
        }
        if is_fault:
            reason = faults[case][0]
            checks[case].update(
                native_registered_fault=len(re.findall("^registered_work_fault=" + case + " ", stderr, re.M)) == 1,
                both_attempts_stopped=len(outcomes) == 2 and all(e["status"] == "STOP" and
                    e.get("reason") == reason and e["physics_steps"] == 0 for e in outcomes),
                latched=record["next_seq"] == 1 and record["stopped_reason"] == reason,
                unchanged=record["step_calls"] == 0 and record["initial_hash"] == record["final_hash"]
                          and record["initial_time_s"] == record["final_time_s"])
        else:
            e = outcomes[0]
            checks[case].update(fresh_approved=e["status"] == "APPROVED" and record["next_seq"] == 2
                                and e["decision"]["session_id"] == record["session"]
                                and e["decision"]["command"] == e["applied_command"],
                                four_physics_steps=record["step_calls"] == 4 and record["final_hash"] != record["initial_hash"]
                                and abs(record["final_time_s"] - record["initial_time_s"] - .01) < 1e-10)
            controls[case] = e
        inputs[case] = record["initial_hash"]
        hashes[case] = record["elf_sha256"]
    a, b = controls["reset-active"], controls["reset-passive"]
    velocities = abs(a["after"]["left"]["velocity_rad_s"] - b["after"]["left"]["velocity_rad_s"])
    angles = abs(a["after"]["left"]["position_rad"] - b["after"]["left"]["position_rad"])
    checks["pair"] = {
        "equal_initial_integration_state": len(set(inputs.values())) == 1,
        "same_production_elf": hashes["reset-active"] == hashes["reset-passive"],
        "same_fault_elf": len({hashes[k] for k in faults}) == 1,
        "separate_fault_and_production_elf": hashes["reset-active"] != hashes["policy-exit"],
        "different_native_controls": a["applied_command"] != b["applied_command"],
        "different_subsequent_ankle_state": velocities > 1e-6 and angles > 1e-10,
    }
    return {"series": series, "pass": all(all(row.values()) for row in checks.values()), "checks": checks,
            "elf_sha256": hashes, "initial_state_sha256": inputs["reset-active"],
            "ankle_angle_difference_rad": angles, "ankle_velocity_difference_rad_s": velocities}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("series")
    args = parser.parse_args()
    summary = audit(args.folder, args.series)
    print(json.dumps(summary, indent=2))
    raise SystemExit(0 if summary["pass"] else 1)
