"""Launch the digest-pinned, two-policy simulator using the established local QNX sign-in."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shlex
import stat

from protocol.host_gate import GateStopped
from protocol.native_loop import NativeSession, _object
from protocol.qnx_ssh_session import guest_command
from protocol.roles import LimbRoles


ROOT = Path(__file__).resolve().parents[1]
FREEZE = ROOT / "experiments/two-native-v1.json"
RUNTIME = "qsti-20261128-a"
WIRE_ARMS = {"L2":"A", "X2":"C", "X2-ablation":"C-ablation", "Passive":"passive"}
ACTIONS = {"kill-left","kill-right","kill-both","hang-left","hang-right","hang-both",
           "wrong-joint","duplicate","missing","restart-left","loss-ingress","loss-supervisor"}


def verify_freeze():
    pins = json.loads(FREEZE.read_bytes())
    host = json.loads((ROOT/"experiments/two-host-v1.json").read_bytes())
    baseline = json.loads((ROOT/pins["baseline"]).read_bytes())
    for name, expected in {**baseline["input_sha256"], **host["input_sha256"], **pins["input_sha256"]}.items():
        actual = hashlib.sha256((ROOT/name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        if actual != expected:
            raise ValueError("two-prosthesis runtime differs from its freeze: " + name)
    return pins


class NativePair(NativeSession):
    def _receive(self, seconds):
        payload = super()._receive(seconds)
        if _object(payload).get("type") == "DECISION":
            self.last_reply = payload
        return payload

    def cycle(self, observation, advance):
        self.last_reply = None
        return super().cycle(observation, advance)

    def fault_policy(self, action):
        if action not in ACTIONS or self.host.stopped_reason or self.host.pending:
            raise GateStopped("joint fault control requires an active interval boundary")
        try:
            body = json.dumps({"type":"FAULT","action":action}, separators=(",", ":")).encode("ascii")
            self._requests.put_nowait(len(body).to_bytes(4,"big")+body)
            ack = _object(self._receive(self.host.timeout_ns / 1e9))
            if ack != {"type":"FAULT_ACK","action":action,"session_id":self.host.session_id}:
                raise GateStopped("missing native joint fault acknowledgement")
        except BaseException:
            self._abort("joint fault control disconnected")
            raise


def open_pair(session, arm, direction, weight, directory, *, degraded=False, faults=False, diagnostic=False, trace=False):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,58}",session) or arm not in WIRE_ARMS:
        raise ValueError("invalid two-ankle session or arm")
    if direction not in ("right-to-left","left-to-right") or not math.isfinite(weight) or weight<=0:
        raise ValueError("invalid two-ankle study configuration")
    args = [session,arm,direction,format(weight,".17g")]
    args += [flag for flag, enabled in (("degraded",degraded),("fault-panel",faults),("diag",diagnostic),("trace",trace)) if enabled]
    command = guest_command(RUNTIME, [])[:-3] + ["-B","-m","protocol.two_guest",*args]
    logs = Path(directory)/"native-stderr"
    logs.mkdir(parents=True,exist_ok=True)
    with (logs/(session+".log")).open("xb") as stderr:
        peer = NativePair(command,session,WIRE_ARMS[arm],roles=LimbRoles.TWO,allow_degraded=degraded,stderr=stderr)
    peer.last_reply = None
    return peer


def launch():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("session")
    p.add_argument("arm",choices=WIRE_ARMS)
    p.add_argument("direction",choices=("right-to-left","left-to-right"))
    p.add_argument("weight",type=float)
    p.add_argument("options",nargs="*")
    args = p.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,58}",args.session) or not math.isfinite(args.weight) or args.weight<=0:
        p.error("invalid run identity or model weight")
    if set(args.options) - {"degraded","fault-panel","diag","trace"}:
        p.error("unrecognized preview option")
    runtime = Path.home()/".local/state/regain"/RUNTIME
    socket = runtime/"session-ssh.sock"
    for path, kind in ((runtime,stat.S_ISDIR),(socket,stat.S_ISSOCK)):
        s = path.lstat()
        if not kind(s.st_mode) or s.st_uid != os.getuid() or s.st_mode & 0o077:
            raise ValueError("Sign in to the private local ReGain guest")
    digest = json.loads(FREEZE.read_bytes())["guest_elf_sha256"]["regain-two-loop"]
    if not re.fullmatch(r"[0-9a-f]{64}",digest):
        raise ValueError("invalid preview executable digest")
    program = "/tmp/regain-20261128/regain-two-loop-"+digest[:16]
    remote = shlex.join([program,args.session,args.arm,args.direction,format(args.weight,".17g"),*args.options])
    os.execvp("ssh",["ssh","-F","/dev/null","-T","-S",str(socket),"-o","ControlMaster=no","-o","BatchMode=yes",
                     "-o","ProxyCommand=/bin/false","-o","ClearAllForwardings=yes","-p","45222","qnxuser@127.0.0.1",remote])


if __name__ == "__main__":
    launch()
