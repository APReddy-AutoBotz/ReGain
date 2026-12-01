"""Compare each recorded host interval with the independent QNX process exit record."""
import json
from pathlib import Path
import re
import sys


def verify(folder):
    expected = {
        "version": "guest stream disconnected", "session": "guest stream disconnected",
        "skipped": "guest stream disconnected", "invalid_flag": "guest stream disconnected",
        "malformed_json": "guest stream disconnected", "nan": "guest stream disconnected",
        "negative_normal": "guest stream disconnected", "positive_bound": "BOUNDS",
        "negative_bound": "BOUNDS", "nonfinite_candidate": "BOUNDS", "excess_slew": "SLEW",
        "fresh": None,
    }
    rows = []
    sessions = set()
    states = set()
    for name, reason in expected.items():
        trial = folder / name
        data = json.loads((trial / "result.json").read_bytes())
        stderr = (trial / "stderr.txt").read_text(encoding="utf-8-sig")
        exits = re.findall(r"^native_exit=(\d+)$", stderr, re.M)
        fresh = name == "fresh"
        steps = 4 if fresh else 0
        episodes = data["episodes"]
        checks = [
            data["case"] == name, data["status"] == "PASS", data["ready"] is True,
            (trial / "exit.txt").read_text(encoding="utf-8-sig").strip() == "exit=0",
            data["pending"] is False, data["physics_steps"] == steps,
            exits == (["0"] if fresh else ["1"]), data["stop"] == reason,
            data["session"] not in sessions, data["next_seq"] == (2 if fresh else 1),
        ]
        if fresh:
            checks.extend([len(episodes) == 1, episodes[0]["status"] == "APPROVED",
                           episodes[0]["physics_steps"] == 4,
                           episodes[0]["decision"]["session_id"] == data["session"],
                           episodes[0]["applied_command"] == episodes[0]["decision"]["command"],
                           abs(data["after_sim_s"] - data["before_sim_s"] - .01) < 1e-10,
                           data["before_sha256"] != data["after_sha256"]])
        else:
            checks.extend([len(episodes) == 2, all(e["status"] == "STOP" and
                           e["reason"] == reason and e["physics_steps"] == 0 for e in episodes),
                           data["before_sha256"] == data["after_sha256"],
                           data["before_sim_s"] == data["after_sim_s"]])
        rows.append(dict(case=name, passed=all(checks), reason=reason, attempts=len(episodes),
                         physics_steps=data["physics_steps"], guest_exit=exits))
        sessions.add(data["session"])
        states.add(data["before_sha256"])
    return dict(passed=len(states) == 1 and all(r["passed"] for r in rows), cases=rows)


if __name__ == "__main__":
    result = verify(Path(sys.argv[1]))
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["passed"] else 1)
