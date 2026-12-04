"""T34. Read the registered diagnostic node before and after losing its supervisor."""
import argparse
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time

import mujoco

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from experiments import authority_v2, two_matched
from experiments.g3_transport import V2_FREEZE, native_command
from experiments.transfer import smooth_fraction
from protocol.native_loop import NativeSession
from protocol.qnx_ssh_session import guest_command
from protocol.two_guest import RUNTIME, open_pair, verify_freeze
from studio.live import _restore
from studio.two_live import starting_state


def guest(command):
    prefix = guest_command(RUNTIME, [])[:-4]
    ssh = ('exec ssh -F /dev/null -T -S "$HOME/.local/state/regain/qsti-20261128-a/session-ssh.sock" '
           '-o ControlMaster=no -o BatchMode=yes -o ProxyCommand=/bin/false '
           '-o ClearAllForwardings=yes -p 45222 qnxuser@127.0.0.1 "$1"')
    return subprocess.check_output([*prefix, "sh", "-c", ssh, "sh", command],
                                   text=True, timeout=10).strip()


def supervisor(program, session, children):
    tree = {}
    for line in guest("pidin -F '%a %e %A'").splitlines():
        row = line.split()
        if len(row) >= 4 and row[2:4] == [program, session]:
            tree[int(row[0])] = int(row[1])
    roots = [pid for pid, parent in tree.items() if parent not in tree]
    if len(roots) != 1 or list(tree.values()).count(roots[0]) != children:
        raise ValueError("Could not identify this session's supervisor and its own children")
    return roots[0]


def verify(mode, session, out, report):
    cfg, matrix = two_matched.config()
    if mode == "pair":
        pins = verify_freeze()["guest_elf_sha256"]
        program = "regain-two-loop"
        plant = authority_v2.plant()
        state = starting_state("right-to-left", 0)
        mujoco.mj_setState(plant.model, plant.data, state, mujoco.mjtState.mjSTATE_INTEGRATION)
        mujoco.mj_forward(plant.model, plant.data)
        peer = open_pair(session, "X2", "right-to-left", float(plant.weight_n), out, diagnostic=True)
        children = 3
    else:
        pins = json.loads(V2_FREEZE.read_bytes())["guest_elf_sha256"]
        program = "regain-loop"
        plant, _ = _restore(0)
        command = native_command(session, "C", float(plant.weight_n),
                                 cfg["right_normal_capacity_fraction_weight"], p1=True, diagnostics=True)
        with (out / "native-stderr.txt").open("xb") as log:
            peer = NativeSession(command, session, "C", stderr=log)
        children = 2

    with peer:
        path = "/tmp/regain-20261128/" + program + "-" + pins[program][:16]
        pid = supervisor(path, session, children)
        report.update(supervisor_pid=pid, supervisor_sha256=pins[program])
        step = 0

        def advance(value):
            nonlocal step
            for _ in range(matrix["physics_steps_per_control"]):
                step += 1
                fraction = smooth_fraction(step, cfg["transfer_steps"])
                plant.transfer_step(fraction, cfg["flexion_rad"], value)

        for seq in range(1, 9):
            decision = peer.cycle(plant.observation(session, seq, time.monotonic_ns()), advance)
        report["physics_steps"] = step
        report["last_approved_seq"] = seq
        report["last_approved_guest_ns"] = decision.decided_ns
        report["fresh"] = guest("cat /dev/regain/status")
        fresh = dict(pair.split("=", 1) for pair in report["fresh"].split())
        states = ["left_state", "right_state"] if mode == "pair" else ["state"]
        if (fresh.get("seq") != str(seq) or any(fresh.get(key) != "ACTIVE" for key in states)
                or (mode == "pair" and fresh.get("session") != session)
                or (mode == "single" and fresh.get("guest_ns") != str(decision.decided_ns))):
            raise ValueError("Fresh read does not match the live approved interval")

        # Authenticate the disposable session's parent again immediately before signaling it.
        command = (f'set -- $(pidin -p {pid} arguments | tail -n 1); '
                   f'test "$1" = {pid} && test "$2" = {shlex.quote(path)} && '
                   f'test "$3" = {shlex.quote(session)} && kill -9 {pid}')
        guest(command)
        report["supervisor_sigkill_exit"] = 0
        time.sleep(0.7)
        report["stale"] = guest("cat /dev/regain/status")
        stale = dict(pair.split("=", 1) for pair in report["stale"].split())
        ages = ["left_age_ns", "right_age_ns"] if mode == "pair" else ["age_ns"]
        if (stale.get("state") != "STALE" or any(int(stale[key]) <= 500_000_000 for key in ages)
                or "ACTIVE" in report["stale"]
                or (mode == "pair" and stale.get("session") != session)
                or (mode == "single" and stale.get("seq") != fresh["seq"])):
            raise ValueError("Second read did not identify the aged snapshot")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("pair", "single"))
    parser.add_argument("session", help="Unique session given to the owner-registered reader")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r"final-t34-[a-z0-9-]{1,32}", args.session):
        parser.error("Use a new final-t34- prefixed diagnostic session")
    args.output.mkdir(parents=True, exist_ok=False)
    report = {"test": "T34", "mode": args.mode, "session": args.session, "status": "FAIL"}
    try:
        verify(args.mode, args.session, args.output, report)
        report["status"] = "PASS"
    except Exception as error:
        report["error"] = f"{type(error).__name__}: {error}"
    (args.output / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))
    return int(report["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
