"""Audit the saved guest captures. Exit 1 on any unmet adoption condition."""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
EXPECTED_ROLES = {"one": {"single"}, "two": {"left", "right"}}
# Native QNX permission errors. The status resource manager also rejects
# write opens with EROFS. Never accept ENOENT, EINVAL, or a successful call.
EPERM, EACCES, EROFS = 1, 13, 30
ALLOWED = {
    "fork": {EPERM},
    "sched_setparam_plus_one": {EPERM},
    "sched_setparam_64": {EPERM},
    "open_status_wronly": {EPERM, EACCES, EROFS},
    "resmgr_attach": {EPERM, EACCES},
    "mmap_phys": {EPERM},
}
ROW = re.compile(r"T36 pid=(\d+) role=(\w+) op=(\w+) ret=(-?\d+) errno=(\d+)")
HEADER = re.compile(r"^pid=(\d+) ppid=(\d+) priority=(\d+)f ruid=(\d+) euid=(\d+) suid=(\d+)$")

def tables(path):
    result = {}
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        header = HEADER.fullmatch(line)
        if header:
            pid, parent, prio, ruid, euid, suid = map(int, header.groups())
            assert pid not in result
            result[pid] = (parent, prio, (ruid, euid, suid), {})
        else:
            name, flags = line.split()
            assert name not in result[pid][3]
            result[pid][3][name] = flags
    return result

def audit(mode):
    base = tables(HERE / f"{mode}-baseline-pidin.txt")
    base_policies = [p for p in base.values() if p[1] == 8]
    n = len(EXPECTED_ROLES[mode])
    assert len(base_policies) == n
    expected_uid = base_policies[0][2]
    expected_table = base_policies[0][3]
    assert expected_uid == (1000, 1000, 1000) and "eol" in expected_table
    assert all(p[2:] == (expected_uid, expected_table) for p in base_policies)

    receipts = {}
    for variant in ("baseline", "candidate", "t36"):
        receipt = json.loads((HERE / f"{mode}-{variant}.json").read_bytes())
        rows = receipt["frames"]
        assert receipt["exit"] == 0 and len(rows) == 5 and rows[0]["type"] == "READY"
        for seq, row in enumerate(rows[1:], 1):
            assert row["type"] == "DECISION" and row["seq"] == seq
            decisions = [row] if mode == "one" else row["joints"].values()
            assert all(d["status"] == "APPROVED" for d in decisions)
        receipts[variant] = [{k:v for k,v in row.items() if k not in ("received_ns","decided_ns")} for row in rows]
        proc = tables(HERE / f"{mode}-{variant}-pidin.txt")
        policies = {pid for pid, p in proc.items() if p[1] == 8}
        assert len(policies) == n
        parent, = [pid for pid,p in proc.items() if p[1] == 10]
        assert len(proc) == n + 2 and sum(p[1] == 9 for p in proc.values()) == 1
        for pid, (ppid, _, uids, flags) in proc.items():
            assert (pid == parent or ppid == parent) and uids == expected_uid
            assert flags.keys() == expected_table.keys()
            if pid in policies and variant != "baseline":
                assert all(value == "--L-" for value in flags.values())
            else:
                assert flags == expected_table
    assert receipts["baseline"] == receipts["candidate"] == receipts["t36"]
    print(f"{mode}: UID {expected_uid}, {len(expected_table)-1} named abilities and eol verified; four matching approvals")
    rows = {}
    for line in receipt["stderr"]:
        if not line.startswith("T36 "):
            continue
        match = ROW.fullmatch(line)
        assert match, line
        pid, role, name, rc, err = match.groups()
        key = (int(pid), role)
        values = rows.setdefault(key, {})
        assert name not in values
        values[name] = (int(rc), int(err))
    assert {pid for pid, _ in rows} == policies and {role for _, role in rows} == EXPECTED_ROLES[mode]
    failures = []
    for (pid, role), calls in rows.items():
        assert calls["priority_before"] == calls["priority_restored"] == (8, 0)
        for op, errors in ALLOWED.items():
            value, error = calls[op]
            ok = value == -1 and error in errors
            print(f"{role} pid={pid} {op} ret={value} errno={error} {'PASS' if ok else 'FAIL'}")
            if not ok:
                failures.append((mode, role, op, value, error))
    return failures

if __name__ == "__main__":
    failures = []
    for mode in EXPECTED_ROLES:
        failures.extend(audit(mode))
    print(f"T36 {'FAIL' if failures else 'PASS'}; {len(failures)} failed calls")
    sys.exit(bool(failures))
