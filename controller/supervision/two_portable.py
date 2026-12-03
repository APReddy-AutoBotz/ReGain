"""Host-only two-ankle comparison using the same portable guard for each ankle."""
import time

from controller.core.policy import Policy
from controller.supervision.portable import Event, Kind, PortableSupervisor, Reason, Status
from protocol.host_gate import GateStopped, HostStepGate, JointDecision, JointFrame
from protocol.native_loop import _decision, encode_joint_decision
from protocol.observation import decode_observation
from protocol.roles import LimbRoles


ARMS = {"L2": "A", "X2": "C", "X2-ablation": "C-ablation", "Passive": "passive"}
DIRECTIONS = ("right-to-left", "left-to-right")


def ankle_arm(arm, direction, side):
    """T27 qualifies the destination ankle in each movement for load adjustment."""
    if direction not in DIRECTIONS or side not in ("left", "right"):
        raise ValueError("unknown movement or commanded ankle")
    if arm == "X2" and side != direction.split("-to-")[1]:
        return "C-ablation"
    return ARMS[arm]


class PortablePair:
    def __init__(self, session, arm, direction, weight):
        self.authority = object()
        self.host = HostStepGate(session, self.authority, roles=LimbRoles.TWO, timeout_ns=1_000_000_000)
        self.policies = [Policy(ankle_arm(arm, direction, side), side=side, weight_n=weight,
                                envelope_fraction=0.8) for side in ("left", "right")]
        self.guards = [PortableSupervisor(), PortableSupervisor()]
        for peer, guard in enumerate(self.guards, 2):
            guard.reset(1, 250_000_000, 1, peer, self.host.max_step)
        self.last_reply = None

    def cycle(self, observation, advance):
        self.last_reply = None
        wire = self.host.begin(observation)
        seq, session = self.host.seq, self.host.session_id
        observed = decode_observation(wire, session_id=session, expected_seq=seq)
        received = time.monotonic_ns()
        joints = []
        for guard in self.guards:
            outcome = guard.dispatch(Event(kind=Kind.REGISTER, generation=1, seq=seq, peer=1, now_ns=received,
                                           valid=1, sim_time_s=observed["sim_time_s"],
                                           pitch_rad=observed["torso_pitch_rad"], com_z_m=observed["com_xz_m"][1]))
            if outcome.status != Status.REGISTERED:
                self.host.stop(Reason(outcome.reason).name)
                raise GateStopped(self.host.stopped_reason)
        for i, (guard, policy) in enumerate(zip(self.guards, self.policies)):
            proposal = policy.propose(observed)
            outcome = guard.dispatch(Event(kind=Kind.PROPOSE, generation=1, seq=seq, peer=2+i,
                                           now_ns=time.monotonic_ns(), command=proposal.command))
            ok = outcome.status == Status.APPROVED
            joints.append(JointDecision(self.host.roles.joints[i], Status(outcome.status).name,
                                        outcome.command if ok else None, proposal.reason if ok else Reason(outcome.reason).name))
        frame = JointFrame(2, 1, session, seq, observed["host_sent_monotonic_ns"], tuple(joints),
                           received, outcome.decided_ns)
        self.last_reply = encode_joint_decision(frame)[4:]
        return self.host.accept(_decision(self.last_reply, roles=LimbRoles.TWO), source=self.authority, advance=advance)

    def close(self):
        self.host.stop("session closed")
