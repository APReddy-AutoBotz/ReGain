"""Select a digest-pinned production or instrumented QNX session for the G3 studies."""
import json
import math
from pathlib import Path
import re

from protocol.native_loop import ARMS
from protocol.qnx_ssh_session import guest_command


FREEZE = Path(__file__).with_name("g3-runtime-v1.json")
ORIGINAL_P1 = FREEZE.with_name("p1-runtime-v1.json")
P1_FREEZE = FREEZE.with_name("p1-1-runtime-v1.json")
V2_FREEZE = FREEZE.with_name("v2-runtime-v1.json")


def artifact(paced, *, p1=False, original_p1=False, followup=False):
    freeze = ORIGINAL_P1 if original_p1 else (P1_FREEZE if followup else (V2_FREEZE if p1 else FREEZE))
    builds = json.loads(freeze.read_bytes())["guest_elf_sha256"]
    name = "regain-loop-paced" if paced else "regain-loop"
    digest = builds[name]
    if not re.fullmatch("[0-9a-f]{64}", digest):
        raise ValueError("Invalid frozen guest digest")
    return f"{name}-{digest[:16]}"


def native_command(session, arm, weight, envelope, *, load=False, paced=False, p1=False, transport="stdio",
                   policy_budget_ms=None, fault_panel=False, diagnostics=False, trace=False,
                   burner_priority=None, original_p1=False):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", session) or arm not in ARMS:
        raise ValueError("Invalid G3 session or policy")
    if not math.isfinite(weight) or weight <= 0 or not 0 < envelope <= 2:
        raise ValueError("Invalid model weight or envelope")
    if load and not paced:
        raise ValueError("Only the paced fixture has a bounded load worker")
    if burner_priority is not None and (not p1 or original_p1 or not paced or not load or burner_priority not in (7, 8)):
        raise ValueError("burner priority requires the P1.1 loaded timing fixture at priority 7 or 8")
    study = ("p1" if original_p1 else "v2") if p1 else "g3"
    args = [study + ("-paced" if paced else "-matched"), session, arm,
            format(weight, ".17g"), format(envelope, ".17g")]
    if paced:
        args.append(f"load={burner_priority}" if burner_priority is not None else ("load" if load else "idle"))
    if transport == "tcp" and p1:
        args.append("tcp")
    elif transport != "stdio":
        raise ValueError("TCP requires a P1 executable")
    if policy_budget_ms is not None or fault_panel:
        if not p1 or paced:
            raise ValueError("degraded mode and faults require the P1 production executable")
        if policy_budget_ms is not None:
            if type(policy_budget_ms) is not int or not 0 < policy_budget_ms < 250:
                raise ValueError("policy budget must be 1 to 249 ms")
            args.append(f"budget={policy_budget_ms}")
        if fault_panel:
            args.append("fault-panel")
    if diagnostics:
        if paced or not p1:
            raise ValueError("diagnostics require the P1 production executable")
        args.append("diag")
    if trace:
        if not p1 or paced:
            raise ValueError("trace markers require the P1 production executable")
        args.append("trace")
    return guest_command("qsti-20261128-a", args)
