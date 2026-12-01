"""Independent single-consumer step gate and explicitly HOST-ONLY loopback."""

from dataclasses import dataclass
import math
import queue
import re
import threading
import time

from controller.supervision.portable import Event, Kind, PortableSupervisor, Reason, Status
from protocol.observation import ObservationError, decode_observation, encode_observation


class GateStopped(RuntimeError):
    """The simulation is latched until an explicit new session."""


@dataclass(frozen=True)
class Decision:
    version: int
    generation: int
    session_id: str
    seq: int
    host_token: str
    status: str
    command: float | None
    phase: str
    reason: str
    received_ns: int
    decided_ns: int


class HostStepGate:
    """One accepted response invokes one control interval. Single event owner."""

    def __init__(self, session_id, authority, *, control_period_s=0.01, timeout_ns=10_000_000,
                 clock=time.monotonic_ns, allow_degraded=False):
        if type(allow_degraded) is not bool:
            raise ValueError("degraded mode requires a boolean pre-run setting")
        self.allow_degraded = allow_degraded
        if type(timeout_ns) is not int or not 0 < timeout_ns < 2**63:
            raise ValueError("invalid host deadline")
        if not 0 < control_period_s <= 0.5 or not math.isfinite(control_period_s):
            raise ValueError("invalid control interval")
        self._clock = clock
        self.timeout_ns = timeout_ns
        self.max_step = 2.0 * control_period_s
        self._authority = authority
        self.session_id = None
        self.generation = 0
        self.pending = None
        self.reset(session_id)

    def reset(self, session_id):
        if (not isinstance(session_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", session_id)
                or self.session_id == session_id or self.pending is not None):
            raise ValueError("reset requires a new session and a settled request")
        self.generation += 1
        self.session_id = session_id
        self.seq = 1
        self.last_command = 0.0
        self.last_sim_time = -1.0
        self.stopped_reason = None
        self.degraded = False

    def stop(self, reason):
        self.stopped_reason = self.stopped_reason or reason
        self.pending = None

    def _fail(self, reason):
        self.stop(reason)
        raise GateStopped(self.stopped_reason)

    def begin(self, sample):
        if self.stopped_reason or self.pending is not None:
            self._fail("overlap or stopped session")
        start = self._clock()
        try:
            frame = encode_observation(sample)
        except ObservationError as error:
            self._fail(str(error))
        if sample["session_id"] != self.session_id or sample["seq"] != self.seq:
            self._fail("observation identity")
        if sample["sim_time_s"] <= self.last_sim_time:
            self._fail("stale simulation time")
        self.last_sim_time = sample["sim_time_s"]
        self.pending = (start, sample["host_sent_monotonic_ns"])
        return frame

    def remaining_ns(self):
        if self.stopped_reason or self.pending is None:
            self._fail("no active host request")
        elapsed = self._clock() - self.pending[0]
        if elapsed < 0 or elapsed >= self.timeout_ns:
            self._fail("host deadline")
        return self.timeout_ns - elapsed

    def accept(self, response, *, source, advance):
        self.remaining_ns()
        if source is not self._authority or type(response) is not Decision:
            self._fail("untrusted supervisor response")
        expected = (1, self.generation, self.session_id, self.seq, self.pending[1])
        if ((response.version, response.generation, response.session_id, response.seq, response.host_token) != expected
                or any(type(value) is not int for value in (response.version, response.generation, response.seq))):
            self._fail("response identity")
        fallback = response.status == "DEGRADED_APPROVED" and self.allow_degraded
        if (response.status != "APPROVED" or self.degraded) and not fallback:
            self._fail(response.reason if response.status in ("STOP", "REJECTED") else "unsupported status")
        if (type(response.received_ns) is not int or type(response.decided_ns) is not int
                or not 0 <= response.received_ns <= response.decided_ns < 2**64):
            self._fail("invalid supervisor timestamps")
        command = response.command
        if type(command) not in (int, float) or not -0.5 <= command <= 0.5:
            self._fail("invalid virtual command")
        if abs(command - self.last_command) > self.max_step + 1e-12:
            self._fail("invalid virtual command slew")
        if fallback:
            expected = math.copysign(max(0, abs(self.last_command) - self.max_step), self.last_command)
            if abs(command - expected) > 1e-12:
                self._fail("invalid degraded ramp")
            self.degraded = True
        self.remaining_ns()
        self.pending = None
        self.seq += 1
        self.last_command = command
        try:
            advance(command)
        except BaseException:
            self.stop("virtual plant step failed")
            raise
        return response


class HostOnlyLoop:
    """Serialized supervisor dispatch and a separate bounded local policy mailbox."""

    def __init__(self, session_id, *, control_period_s=0.01, timeout_ns=10_000_000,
                 host_clock=time.monotonic_ns, supervisor_clock=time.monotonic_ns):
        self._source = object()
        self.host = HostStepGate(session_id, self._source, control_period_s=control_period_s,
                                 timeout_ns=timeout_ns, clock=host_clock)
        self.supervisor = PortableSupervisor()
        self._clock = supervisor_clock
        self._ingress_peer, self._policy_peer = 1, 2
        self.supervisor.reset(self.host.generation, timeout_ns, self._ingress_peer, self._policy_peer, self.host.max_step)
        self._requests = queue.Queue(maxsize=1)
        self._responses = queue.Queue(maxsize=1)
        self._closed = threading.Event()
        self._worker = threading.Thread(target=self._work, daemon=True, name="regain-host-only-policy")
        self._worker.start()

    def _work(self):
        while not self._closed.is_set():
            task = self._requests.get()
            if task is None:
                return
            generation, seq, observation, propose = task
            try:
                proposal = propose(observation)
            except BaseException:
                proposal = None
            if not self._closed.is_set():
                self._responses.put_nowait((generation, seq, proposal))

    def _event(self, kind, peer, **fields):
        return self.supervisor.dispatch(Event(kind=kind, generation=self.host.generation,
                                              seq=self.host.seq, now_ns=self._clock(), peer=peer, **fields))

    def cycle(self, sample, propose, advance):
        try:
            frame = self.host.begin(sample)
            observed = decode_observation(frame, session_id=self.host.session_id, expected_seq=self.host.seq)
            token = observed["host_sent_monotonic_ns"]
            registered = self._event(Kind.REGISTER, self._ingress_peer, valid=1,
                                     sim_time_s=observed["sim_time_s"], pitch_rad=observed["torso_pitch_rad"],
                                     com_z_m=observed["com_xz_m"][1])
            if registered.status != Status.REGISTERED:
                raise GateStopped(Reason(registered.reason).name)
            # Registration precedes dispatch. The supervisor processes events only.
            self._requests.put_nowait((self.host.generation, self.host.seq, observed, propose))
            try:
                gen, seq, proposal = self._responses.get(timeout=self.host.remaining_ns() / 1e9)
            except queue.Empty:
                self._event(Kind.TIMER, self._ingress_peer)
                raise GateStopped("host deadline") from None
            self.host.remaining_ns()
            if (gen, seq) != (self.host.generation, self.host.seq) or proposal is None:
                raise GateStopped("invalid policy reply")
            phase = getattr(proposal, "phase", None)
            reason = getattr(proposal, "reason", None)
            if not all(isinstance(label, str) and 0 < len(label) <= 128 for label in (phase, reason)):
                raise GateStopped("malformed policy proposal")
            command = getattr(proposal, "command", None)
            if type(command) not in (float, int) or not -0.5 <= command <= 0.5:
                command = float("nan")
            result = self._event(Kind.PROPOSE, self._policy_peer, command=command)
            decision = Decision(1, result.generation, self.host.session_id, result.seq, token,
                                Status(result.status).name, result.command if result.status == Status.APPROVED else None,
                                phase, reason if result.status == Status.APPROVED else Reason(result.reason).name,
                                result.received_ns, result.decided_ns)
            return self.host.accept(decision, source=self._source, advance=advance)
        except BaseException as error:
            self.close(str(error) if isinstance(error, GateStopped) else "control interval failed")
            raise

    def close(self, reason="session closed"):
        if self._closed.is_set():
            return
        self.host.stop(reason)
        self._event(Kind.DISCONNECT, self._ingress_peer)
        self._closed.set()
        try:
            self._requests.put_nowait(None)
        except queue.Full:
            pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
