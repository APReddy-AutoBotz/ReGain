"""Host tests of lifecycle and presentation. The transport double never opens a guest."""
import json
import threading
import time
import unittest
from unittest.mock import patch

from protocol.host_gate import Decision, GateStopped
from studio import live


class TestTransport:
    """Deterministic test double with a stop reply and optional in-flight barrier."""
    hold = None

    def __init__(self, command, session, arm, **kwargs):
        self.session = session
        self.last_body = {"type": "READY", "session_id": session, "arm": arm}
        self.returncode = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.returncode = 0

    def packet(self):
        return self.last_body

    def cycle(self, sample, advance):
        if self.hold:
            started, release = self.hold
            started.set()
            if not release.wait(3):
                raise GateStopped("Test barrier expired")
        invalid = sample["torso_pitch_rad"] == 0.75
        self.last_body = {"type":"DECISION", "version":1, "generation":1, "session_id":self.session, "seq":sample["seq"],
                          "host_sent_monotonic_ns":sample["host_sent_monotonic_ns"],
                          "status":"STOP" if invalid else "APPROVED", "phase":"UNREPORTED",
                          "reason":"INVALID_OBS" if invalid else "OK", "ankle_ctrl":None if invalid else 0.0,
                          "received_ns":"10", "decided_ns":"30"}
        if invalid:
            raise GateStopped("INVALID_OBS")
        advance(0.0)
        return Decision(1,1,self.session,sample["seq"],sample["host_sent_monotonic_ns"],"APPROVED",0.0,
                        "UNREPORTED","OK",10,30)


def wait_for(condition, seconds=8):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        value = condition()
        if value:
            return value
        time.sleep(.005)
    raise AssertionError("Timed out waiting for local test state")


class WorkbenchTests(unittest.TestCase):
    def setUp(self):
        self.runs = live.LiveRuns()
        self.addCleanup(self.runs.close)
        self.peer = patch("studio.live.RecordingSession", TestTransport)
        self.peer.start()
        self.addCleanup(self.peer.stop)

    def test_actual_recorded_preview_in_world_metres(self):
        data = live.preview()
        self.assertEqual(len(data["pose"]),7)
        self.assertEqual(data["state_sha256"],"16fc2990c17d19a8ac4f1fd8062eb519c659bfcc8b49b6155153616637febeed")
        torso = next(p for p in data["pose"] if p["name"]=="torso")
        self.assertAlmostEqual(((torso["x1"]-torso["x2"])**2 + (torso["z1"]-torso["z2"])**2)**.5,.60)
        self.assertAlmostEqual(torso["r"],.07)
        self.assertFalse(self.runs.snapshot()["samples"])
        with self.assertRaises(ValueError):
            live.preview(float("nan"))

    def test_locked_configuration_and_faults_with_zero_unauthorized_steps(self):
        self.runs.start({"arm":"A","profile":"restricted","offset":0})
        wait_for(lambda:self.runs.snapshot()["samples"])
        for operation in (lambda:self.runs.start({"arm":"B"}),self.runs.reset):
            with self.assertRaises(RuntimeError):
                operation()
        boundary = self.runs.fault()["steps"]
        end = wait_for(lambda:self.runs.snapshot()["status"]=="fault" and self.runs.export())
        self.assertTrue(end["native_fault_confirmed"])
        self.assertEqual(end["steps"],boundary)
        last = end["samples"][-1]
        req = end["requests"][-1]
        self.assertEqual((last["decision"],last["physics_steps"],last["command"]),("STOP",0,None))
        self.assertNotEqual(req["observed"]["torso_pitch_rad"],req["sent"]["torso_pitch_rad"])
        self.assertEqual(req["sent"]["torso_pitch_rad"],.75)
        self.assertAlmostEqual(end["envelope_n"],.8*end["weight_n"])
        self.assertIsInstance(json.dumps(end,allow_nan=False),str)
        self.assertEqual(end["samples"][-1]["pose"],end["samples"][-2]["pose"])
        self.assertEqual(self.runs.reset()["status"],"idle")

    def test_fault_reply_absent_preserves_host_stop_attribution(self):
        def disconnected(sample, advance):
            raise GateStopped("guest stream disconnected")
        with patch.object(TestTransport,"cycle",side_effect=disconnected):
            self.runs.start({})
            end = wait_for(lambda:self.runs.snapshot()["status"]=="fault" and self.runs.export())
        self.assertFalse(end["native_fault_confirmed"])
        self.assertEqual(end["steps"],0)
        self.assertEqual(end["samples"][-1]["decision"],"HOST_STOP")
        self.assertIsNone(end["requests"][-1]["native_reply"])

    def test_stop_serializes_with_inflight_step_and_remains_latched(self):
        begin, release = threading.Event(), threading.Event()
        with patch.object(TestTransport,"hold",(begin,release)):
            self.runs.start({})
            self.assertTrue(begin.wait(8))
            try:
                stopped = self.runs.stop()
                self.assertEqual((stopped["status"],stopped["steps"]),("stopped",0))
            finally:
                release.set()
            wait_for(lambda:self.runs.export()["requests"])
        snap=self.runs.snapshot()
        self.assertEqual((snap["status"],snap["steps"]),("stopped",0))
        self.assertEqual(self.runs.snapshot()["steps"],snap["steps"])
        with self.assertRaises(RuntimeError):
            self.runs.start({})

    def test_shortened_local_fixture_completes_only_after_gate(self):
        with patch("studio.live.INTERVALS",3),patch("studio.live.DISPLAY_PERIOD_S",0):
            self.runs.start({"arm":"passive","profile":"nominal"})
            end = wait_for(lambda:self.runs.snapshot()["status"]=="completed" and self.runs.export())
        self.assertEqual([s["seq"] for s in end["samples"]],[1,2,3])
        self.assertEqual(end["steps"],12)
        self.assertAlmostEqual(end["samples"][-1]["t"],.03)
        self.assertEqual(end["manifest"]["channel_exit"],0)
        self.assertEqual(end["samples"][-1]["guest_phase"],"UNREPORTED")
        self.assertEqual(end["samples"][-1]["guest_ms"],.00002)
        for s in end["samples"]:
            self.assertEqual(s["decision"],"APPROVED")
            self.assertGreaterEqual(s["host_ms"],0)
            self.assertEqual(len(s["pose"]),7)

    def test_config_only_accepts_frozen_values(self):
        for cfg in ({"arm":None},{"profile":"custom"},{"offset":True},{"offset":0.3},{"other":1}):
            with self.assertRaises(ValueError):
                self.runs.start(cfg)


if __name__ == "__main__":
    unittest.main()