import unittest

from controller.supervision.portable import Event, Kind, PortableSupervisor, Reason, Status
from protocol.host_gate import Decision, GateStopped, HostStepGate


class DegradedGuardTests(unittest.TestCase):
    def setUp(self):
        self.guard = PortableSupervisor()
        self.guard.reset(1, 250, 1, 2, .02, policy_budget_ns=50)
        self.guard.dispatch(Event(generation=1, seq=1, peer=1, kind=Kind.REGISTER, now_ns=10, valid=1,
                                  sim_time_s=1, com_z_m=1))

    def test_rejected_authorized_proposal_latches_fallback(self):
        result = self.guard.dispatch(Event(generation=1, seq=1, peer=2, kind=Kind.PROPOSE, now_ns=20, command=.51))
        self.assertEqual((result.status, result.reason, result.command), (Status.DEGRADED_APPROVED, Reason.BOUNDS, 0))
        result = self.guard.dispatch(Event(generation=1, seq=2, peer=1, kind=Kind.REGISTER, now_ns=30, valid=0))
        self.assertEqual((result.status, result.reason), (Status.STOP, Reason.INVALID_OBS))

    def test_hard_watchdog_precedes_fallback(self):
        result = self.guard.dispatch(Event(generation=1, seq=1, peer=2, kind=Kind.PROPOSE, now_ns=260))
        self.assertEqual((result.status, result.reason), (Status.STOP, Reason.TIMEOUT))

    def test_ingress_loss_at_policy_budget_stops(self):
        result = self.guard.dispatch(Event(generation=1, seq=1, peer=1, kind=Kind.DISCONNECT, now_ns=70))
        self.assertEqual((result.status, result.reason), (Status.STOP, Reason.DISCONNECTED))

    def test_host_rejects_unconfigured_fallback(self):
        authority = object()
        host = HostStepGate("test", authority, clock=lambda: 0)
        host.pending = (0, "1")
        reply = Decision(1,1,"test",1,"1","DEGRADED_APPROVED",0.0,"unknown","DISCONNECTED",1,2)
        with self.assertRaises(GateStopped):
            host.accept(reply, source=authority, advance=lambda _: self.fail("unapproved step"))
