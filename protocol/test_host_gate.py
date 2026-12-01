import copy
from dataclasses import replace
import itertools
import threading
from types import SimpleNamespace
import unittest

from controller.supervision.portable import Event, Kind, PortableSupervisor, Reason, Status
from protocol.host_gate import Decision, GateStopped, HostOnlyLoop, HostStepGate
from protocol.test_observation import GOLDEN


class SupervisorEventTests(unittest.TestCase):
    def setUp(self):
        self.guard = PortableSupervisor()
        self.guard.reset(1, 10, 11, 22, 0.02)

    def event(self, kind, *, now=5, seq=1, gen=1, peer=None, **overrides):
        values = dict(kind=kind, now_ns=now, seq=seq, generation=gen,
                      peer=peer if peer is not None else (22 if kind == Kind.PROPOSE else 11),
                      valid=1, sim_time_s=seq / 100, pitch_rad=0, com_z_m=0.78, command=0.01)
        values.update(overrides)
        return self.guard.dispatch(Event(**values))

    def test_registration_before_dispatch_and_exactly_one_approval(self):
        self.assertEqual(self.event(Kind.PROPOSE).status, Status.IGNORED)
        self.assertEqual(self.event(Kind.REGISTER, peer=22).status, Status.IGNORED)
        self.assertEqual(self.event(Kind.REGISTER).status, Status.REGISTERED)
        self.assertEqual(self.event(Kind.TIMER, now=14).status, Status.IGNORED)
        reply = self.event(Kind.PROPOSE, now=14)
        self.assertEqual((reply.status, reply.seq, reply.received_ns, reply.decided_ns, reply.command),
                         (Status.APPROVED, 1, 5, 14, 0.01))
        self.assertEqual(self.event(Kind.PROPOSE, now=14).status, Status.IGNORED)
        self.assertEqual(self.event(Kind.CANCEL, now=14).status, Status.IGNORED)
        self.assertEqual(self.event(Kind.REGISTER, now=20, seq=2).status, Status.REGISTERED)
        self.assertEqual(self.event(Kind.CANCEL, now=21, seq=1).status, Status.IGNORED)
        self.assertEqual(self.event(Kind.PROPOSE, now=22, seq=2).status, Status.APPROVED)

    def test_timestamp_boundary_independent_of_delivery_order(self):
        for order in itertools.permutations((Kind.TIMER, Kind.PROPOSE, Kind.CANCEL)):
            with self.subTest(order=order):
                self.setUp()
                self.event(Kind.REGISTER)
                replies = [self.event(kind, now=15) for kind in order]
                self.assertEqual([r.status for r in replies], [Status.STOP, Status.IGNORED, Status.IGNORED])
                self.assertEqual(replies[0].reason, Reason.TIMEOUT)
                self.assertTrue(self.guard.stopped)

    def test_predeadline_race_one_terminal(self):
        for first, second in ((Kind.CANCEL, Kind.PROPOSE), (Kind.PROPOSE, Kind.CANCEL),
                              (Kind.DISCONNECT, Kind.PROPOSE), (Kind.PROPOSE, Kind.DISCONNECT)):
            self.setUp()
            self.event(Kind.REGISTER)
            first_reply, second_reply = self.event(first, now=8), self.event(second, now=9)
            self.assertIn(first_reply.status, (Status.APPROVED, Status.STOP))
            self.assertEqual(second_reply.status, Status.IGNORED)
            if Kind.DISCONNECT in (first, second):
                self.assertTrue(self.guard.stopped)

    def test_stale_generation_and_pulse_after_reset(self):
        self.event(Kind.REGISTER)
        with self.assertRaises(ValueError):
            self.guard.reset(2, 10, 11, 22, 0.02)
        self.assertEqual(self.event(Kind.CANCEL).reason, Reason.CANCELED)
        with self.assertRaises(ValueError):
            self.guard.reset(1, 10, 11, 22, 0.02)
        self.guard.reset(2, 10, 11, 22, 0.02)
        self.assertEqual(self.event(Kind.REGISTER, gen=2).status, Status.REGISTERED)
        for stale in (Kind.TIMER, Kind.CANCEL, Kind.DISCONNECT, Kind.PROPOSE):
            self.assertEqual(self.event(stale, gen=1).status, Status.IGNORED)
        self.assertEqual(self.event(Kind.PROPOSE, gen=2).status, Status.APPROVED)

    def test_independently_registered_observation_limits(self):
        for invalid in ({"valid": 0}, {"pitch_rad": -0.61}, {"com_z_m": 0.54},
                        {"sim_time_s": float("nan")}, {"sim_time_s": -0.1}):
            self.setUp()
            self.assertEqual(self.event(Kind.REGISTER, **invalid).reason, Reason.INVALID_OBS)
            self.assertTrue(self.guard.stopped)
        self.setUp()
        self.event(Kind.REGISTER)
        self.event(Kind.PROPOSE)
        self.assertEqual(self.event(Kind.REGISTER, seq=2, sim_time_s=0.01).reason, Reason.INVALID_OBS)

    def test_overlap_wrong_sequence_sender_and_command(self):
        for kind, fields, expected in (
                (Kind.REGISTER, {}, Reason.OVERLAP),
                (Kind.PROPOSE, {"peer": 11}, Reason.UNAUTHORIZED),
                (Kind.PROPOSE, {"command": float("nan")}, Reason.BOUNDS),
                (Kind.PROPOSE, {"command": float("inf")}, Reason.BOUNDS),
                (Kind.PROPOSE, {"command": -0.51}, Reason.BOUNDS),
                (Kind.PROPOSE, {"command": 0.021}, Reason.SLEW),
                (Kind.PROPOSE, {"now": 4}, Reason.CLOCK)):
            with self.subTest(expected=expected):
                self.setUp()
                self.event(Kind.REGISTER)
                self.assertEqual(self.event(kind, **fields).reason, expected)
                self.assertTrue(self.guard.stopped)
        self.setUp()
        self.assertEqual(self.event(Kind.REGISTER, seq=2).reason, Reason.IDENTITY)


class HostGateTests(unittest.TestCase):
    def setUp(self):
        self.authority = object()
        self.now = 2**53 + 100
        self.gate = HostStepGate(GOLDEN["session_id"], self.authority, timeout_ns=10, clock=lambda: self.now)
        self.commands = []
        self.sample = copy.deepcopy(GOLDEN)

    def response(self):
        return Decision(1, self.gate.generation, self.sample["session_id"], self.sample["seq"],
                        self.sample["host_sent_monotonic_ns"], "APPROVED", 0.01, "double", "ok", 12, 13)

    def test_host_consumes_one_supervisor_approval_and_compares_only_local_time(self):
        self.gate.begin(self.sample)
        self.gate.accept(self.response(), source=self.authority, advance=self.commands.append)
        with self.assertRaises(GateStopped):
            self.gate.accept(self.response(), source=self.authority, advance=self.commands.append)
        self.assertEqual(self.commands, [0.01])

    def test_cross_session_sequence_provenance_bounds_and_degraded_never_step(self):
        for fields in ({"version": True}, {"seq": True}, {"status": "DEGRADED_APPROVED"}, {"status": "STOP"},
                       {"generation": 4}, {"session_id": "other"}, {"seq": 2}, {"host_token": "wrong"},
                       {"command": float("nan")}, {"command": True}, {"command": 1.0}, {"command": -0.03},
                       {"received_ns": 100}, {"source": object()}):
            with self.subTest(fields=fields):
                self.setUp()
                self.gate.begin(self.sample)
                changes = fields.copy()
                source = changes.pop("source", self.authority)
                with self.assertRaises(GateStopped):
                    self.gate.accept(replace(self.response(), **changes), source=source, advance=self.commands.append)
                self.assertEqual(self.commands, [])
                self.assertTrue(self.gate.stopped_reason)

    def test_host_deadline_stop_and_explicit_reset(self):
        self.gate.begin(self.sample)
        self.now += 10
        with self.assertRaisesRegex(GateStopped, "host deadline"):
            self.gate.accept(self.response(), source=self.authority, advance=self.commands.append)
        with self.assertRaises(ValueError):
            self.gate.reset(self.sample["session_id"])
        self.sample["session_id"] = "new-session"
        self.gate.reset(self.sample["session_id"])
        self.gate.begin(self.sample)
        self.gate.accept(self.response(), source=self.authority, advance=self.commands.append)
        self.assertEqual(self.commands, [0.01])

    def test_invalid_observation_and_stale_response_after_disconnect(self):
        self.sample["valid"] = False
        with self.assertRaises(GateStopped):
            self.gate.begin(self.sample)
        self.assertFalse(self.commands)
        self.setUp()
        self.gate.begin(self.sample)
        self.gate.stop("guest lost")
        with self.assertRaises(GateStopped):
            self.gate.accept(self.response(), source=self.authority, advance=self.commands.append)
        self.assertFalse(self.commands)

    def test_held_policy_cannot_block_host_watchdog_or_advance(self):
        release = threading.Event()
        returned = threading.Event()

        def delayed(_observation):
            release.wait(2.0)
            returned.set()
            return SimpleNamespace(command=0, phase="double", reason="delayed")

        with HostOnlyLoop(self.sample["session_id"], timeout_ns=100_000_000) as loop:
            try:
                with self.assertRaisesRegex(GateStopped, "host deadline"):
                    loop.cycle(self.sample, delayed, self.commands.append)
                self.assertFalse(returned.is_set())
                self.assertTrue(loop.supervisor.stopped)
                self.assertFalse(self.commands)
            finally:
                release.set()
            self.assertTrue(returned.wait(1.0))
            self.assertFalse(self.commands)

    def test_bad_policy_and_failed_plant_stop_session_without_retry(self):
        def broken(_value):
            raise RuntimeError("injected callback fault")

        with HostOnlyLoop(self.sample["session_id"], timeout_ns=500_000_000) as loop:
            with self.assertRaisesRegex(GateStopped, "invalid policy reply"):
                loop.cycle(self.sample, broken, self.commands.append)
            self.assertFalse(self.commands)
        with HostOnlyLoop(self.sample["session_id"], timeout_ns=500_000_000) as loop:
            with self.assertRaisesRegex(GateStopped, "malformed policy proposal"):
                loop.cycle(self.sample, lambda _: object(), self.commands.append)
            self.assertFalse(self.commands)
        with HostOnlyLoop(self.sample["session_id"], timeout_ns=500_000_000) as loop:
            with self.assertRaises(RuntimeError):
                loop.cycle(self.sample, lambda _: SimpleNamespace(command=0.0, phase="double", reason="ok"), broken)
            self.assertTrue(loop.host.stopped_reason)
