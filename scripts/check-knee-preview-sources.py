"""Verify the imported host objects and retained T33/T34 evidence without running a trial."""
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
MAIN = "42fc2072989ba59aebd900e721148ea433c82392"
HOST = "0fe2e2f66721e09e08e01aafc9a252d39fecb2bf"
POSES = "evidence/final/20261204-poses"
LAST = "evidence/final/20261204-last-polish"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode().strip()


def sha(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()


def verify_objects(revision, names):
    objects = {}
    for name in names:
        original = git("rev-parse", f"{revision}:{name}")
        actual = git("hash-object", f"--path={name}", name)
        assert actual == original, name
        objects[name] = actual
    return objects


def audit():
    host = verify_objects(HOST, git("diff", "--name-only", MAIN, HOST).splitlines())
    receipt = f"{LAST}/regression/t33.txt"
    records = (ROOT / receipt).read_text()
    native = json.loads(gzip.decompress((ROOT / POSES / "poses.json.gz").read_bytes()))
    artifacts = [receipt]
    for name in ("poses.json.gz", "t32-reference.json.gz"):
        file = f"{POSES}/{name}"
        artifacts.append(file)
        assert f"{name} sha256 {sha(file)}" in records
    for name, expected in native["native_sha256"].items():
        assert sha(name) == expected, name
        artifacts.append(name)
    t33 = re.findall(r"^(.+?): (\d+) exact observations, (\d+) substeps, final ([a-f0-9]{64})$", records, re.M)
    assert len(t33) == len(native["runs"]) == 5
    assert all(len(native["runs"][session]) == int(rows) == 260 and int(steps) == 1040
               for session, rows, steps, _ in t33)
    diagnostics = f"{LAST}/native/t34-pair-retry"
    result = json.loads((ROOT / diagnostics / "results.json").read_bytes())
    assert result["status"] == "PASS" and result["supervisor_sigkill_exit"] == 0
    assert "left_state=ACTIVE" in result["fresh"] and "right_state=ACTIVE" in result["fresh"]
    assert result["last_approved_seq"] == 8 and "state=STALE" in result["stale"]
    ages = dict(re.findall(r"(left|right)_age_ns=(\d+)", result["stale"]))
    assert set(ages) == {"left", "right"} and all(int(v) > 500_000_000 for v in ages.values())
    code = ["scripts/reconstruct-replay-poses.py", "studio/scene_pose.py", "evidence/final/20261204-diagnostics/t34.py"]
    t34_files = [f"{diagnostics}/results.json", f"{diagnostics}/native-stderr/final-t34-lastpolish.log"]
    return {"status":"PASS", "base":MAIN, "host_source":HOST, "host_git_objects":host,
            "retained_objects":verify_objects(MAIN, artifacts + t34_files + code),
            "T33":{"mode":"archived reconstruction verified by digest", "sessions":5,
                   "exact_observations":1300, "substeps":5200, "receipt":receipt},
            "T34":{"mode":"archived native receipt verified by digest", "receipt":t34_files[0],
                   "fresh":result["fresh"], "stale":result["stale"]}}


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(audit(), indent=2) + "\n", encoding="utf-8")
