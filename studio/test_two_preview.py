"""Workbench contracts for immutable preview configuration and cancellation of an in-flight pair."""
import threading
import unittest
from unittest.mock import patch

from protocol.host_gate import GateStopped
from studio import live
from studio.scene_pose import one_limb_preview
from studio.test_live import TestTransport, wait_for
from studio.two_live import DisplayPeer, WorkbenchRuns, preview


class PreviewTests(unittest.TestCase):
    def test_scene_contacts_follow_post_command_one_limb_sample(self):
        runs = WorkbenchRuns()
        self.addCleanup(runs.close)
        with (patch("studio.live.RecordingSession", TestTransport),
              patch("studio.live.INTERVALS", 3), patch("studio.live.DISPLAY_PERIOD_S", 0)):
            runs.start({"roles": "one-prosthesis"})
            end = wait_for(lambda: runs.snapshot()["status"] == "completed" and runs.export())
        for sample, following in zip(end["samples"], end["requests"][1:]):
            for side, contact in sample["contacts"].items():
                self.assertEqual(contact["force"], following["observed"][side]["ground_force_vector_n"])
                self.assertEqual(contact["force"][2], sample[side])
                self.assertEqual(contact["point"] is not None, sample[side] > 0)
        self.assertEqual(one_limb_preview(0)["pose"], live.preview(0)["pose"])

    def test_preview_uses_each_measured_starting_pose(self):
        for direction in ("right-to-left", "left-to-right"):
            record = preview(direction, 0)
            self.assertTrue(record["pose"])
            self.assertEqual(len(record["state_sha256"]), 64)
        self.assertNotEqual(preview("right-to-left", 0)["state_sha256"], preview("left-to-right", 0)["state_sha256"])

    def test_configuration_stays_fixed_until_reset(self):
        hold = threading.Event()
        runs = WorkbenchRuns()
        try:
            with patch.object(runs, "_run_pair", lambda *_: hold.wait(4)):
                selected = runs.start({"roles":"two-prosthesis","arm":"X2","direction":"left-to-right"})
                self.assertEqual(selected["config"]["direction"],"left-to-right")
                self.assertEqual(runs.export()["format"], "regain-studio-two-prosthesis-v2")
                with self.assertRaises(RuntimeError):
                    runs.start({"roles":"one-prosthesis"})
                runs.stop()
                hold.set()
                runs.reset()
            with self.assertRaises(ValueError):
                runs.start({"roles":"two-prosthesis","arm":"B"})
            with self.assertRaises(ValueError):
                runs.start({"roles":"two-prosthesis","policy_budget_ms":49})
        finally:
            hold.set()
            runs.close()

    def test_manual_stop_withholds_pair_even_after_guest_reply(self):
        runs = WorkbenchRuns()
        entered, release = threading.Event(), threading.Event()
        errors, applied = [], []
        class Held:
            def cycle(self, obs, advance):
                entered.set()
                release.wait(3)
                advance((0.01, 0.01))
        peer = DisplayPeer(Held(),runs)
        runs._state["status"]="running"
        def wait_for_pair():
            try:
                peer.cycle({},applied.append)
            except GateStopped as e:
                errors.append(str(e))
        worker=threading.Thread(target=wait_for_pair)
        worker.start()
        try:
            self.assertTrue(entered.wait(1))
            runs.stop()
            release.set()
            worker.join(2)
            self.assertEqual(errors,["Host stop requested"])
            self.assertEqual(applied,[])
        finally:
            release.set()
            worker.join(2)
            runs.close()
