"""HOST-ONLY framed subprocess peers. No native QNX evidence is produced."""

import json
import sys
import time
import unittest

from protocol.host_gate import GateStopped
from protocol.native_loop import NativeSession, _decision
from protocol.test_observation import GOLDEN


PEER = r"""
import json, struct, sys, time
mode, session, arm = sys.argv[1:]
inp, out = sys.stdin.buffer, sys.stdout.buffer
def send(obj):
    body = json.dumps(obj, separators=(',', ':')).encode()
    frame = struct.pack('!I', len(body)) + body
    for start in range(0, len(frame), 7):
        out.write(frame[start:start+7])
        out.flush()
ready = dict(type='READY', version=1, generation=1, arm=arm, session_id=session)
if mode == 'bad-ready':
    ready['version'] = True
if mode == 'no-ready':
    time.sleep(5)
send(ready)
while header := inp.read(4):
    sample = json.loads(inp.read(struct.unpack('!I', header)[0]))
    if mode == 'slow':
        time.sleep(5)
    if mode == 'die':
        sys.exit(0)
    if mode == 'short':
        out.write(struct.pack('!I', 20)+b'{')
        out.flush()
        sys.exit(0)
    if mode == 'oversized':
        out.write(struct.pack('!I', 3000))
        out.flush()
        time.sleep(5)
    reply = dict(type='DECISION', version=1, generation=1, session_id=session,
                 seq=sample['seq'], host_sent_monotonic_ns=sample['host_sent_monotonic_ns'],
                 status='APPROVED', ankle_ctrl=0.01, phase='UNREPORTED', reason='OK',
                 received_ns='9007199254740993', decided_ns='9007199254740994')
    if mode == 'stale':
        reply['seq'] += 1
    if mode == 'token':
        reply['host_sent_monotonic_ns'] = '0'
    if mode == 'wrong-session':
        reply['session_id'] = 'old-session'
    if mode == 'STOP':
        reply.update(status='STOP', ankle_ctrl=None, reason='TIMEOUT')
    if mode == 'slew':
        reply['ankle_ctrl'] = 0.5
    if arm == 'passive':
        reply['ankle_ctrl'] = 0.0
    send(reply)
"""


def connect(mode, arm="A", **kwargs):
    session = GOLDEN["session_id"]
    return NativeSession([sys.executable, "-u", "-c", PEER, mode, session, arm], session, arm, **kwargs)


class FramedNativeAdapterTests(unittest.TestCase):
    def test_two_fragmented_approvals_consumed_once(self):
        calls = []
        with connect("normal") as peer:
            reply = peer.cycle(GOLDEN, calls.append)
            self.assertEqual(reply.decided_ns - reply.received_ns, 1)
            second = dict(GOLDEN, seq=2, sim_time_s=0.01, host_sent_monotonic_ns="9007199254740994")
            peer.cycle(second, calls.append)
            with self.assertRaises(GateStopped):
                peer.cycle(second, calls.append)
        self.assertEqual(calls, [0.01, 0.01])

    def test_wrong_startup_and_startup_timeout(self):
        for mode in ("bad-ready", "no-ready"):
            with self.subTest(mode=mode), self.assertRaises(GateStopped):
                connect(mode, startup_timeout_s=0.4 if mode == "no-ready" else 5)

    def test_failed_decision_latches_stop(self):
        for mode in ("stale", "wrong-session", "token", "die", "short", "oversized", "slew", "STOP", "slow"):
            with self.subTest(mode=mode):
                calls = []
                with connect(mode, timeout_ns=100_000_000 if mode == "slow" else 2_000_000_000) as peer:
                    start = time.monotonic()
                    with self.assertRaises(GateStopped):
                        peer.cycle(GOLDEN, calls.append)
                    self.assertLess(time.monotonic() - start, 4)
                    with self.assertRaises(GateStopped):
                        peer.cycle(GOLDEN, calls.append)
                self.assertEqual(calls, [])

    def test_closed_decision_shape_and_clock_domains(self):
        obj = dict(type="DECISION", version=1, generation=1, session_id="s", seq=1, host_sent_monotonic_ns="60",
                   status="APPROVED", ankle_ctrl=0.0, phase="UNREPORTED", reason="OK", received_ns="4", decided_ns="5")
        for key, value in (("version", True), ("generation", 2), ("extra", 1), ("seq", 1.0), ("ankle_ctrl", True),
                           ("ankle_ctrl", float("nan")), ("phase", []), ("status", "DEGRADED_APPROVED"),
                           ("status", "STOP"), ("received_ns", "6"), ("decided_ns", str(2**64)),
                           ("host_sent_monotonic_ns", "01")):
            with self.subTest(key=key, value=value), self.assertRaises(GateStopped):
                _decision(json.dumps({**obj, key: value}).encode())
        for bad in (b"\xff", b"{}", b'{"type":1,"type":2}', b"[" * 1300 + b"]" * 1300):
            with self.assertRaises(GateStopped):
                _decision(bad)

    def test_driver_progresses_across_approved_intervals(self):
        from unittest.mock import patch
        from experiments import authority
        from experiments.native_authority import one_interval
        from experiments.transfer import TransferWalker, smooth_fraction

        cfg = {**json.loads(authority.CONFIG.read_bytes()), **json.loads(authority.FREE_PITCH_CONFIG.read_bytes())}
        plant = TransferWalker(free_pitch=True)
        with connect("normal", "passive") as peer, patch.object(plant, "transfer_step", wraps=plant.transfer_step) as move:
            for seq in (1, 2):
                sample = one_interval(plant, cfg, peer, GOLDEN["session_id"], seq)
                self.assertEqual(sample["status"], "APPROVED")
        fractions = [call.args[0] for call in move.call_args_list]
        self.assertEqual(fractions, [smooth_fraction(step, cfg["transfer_steps"]) for step in range(1, 9)])

    def test_host_only_peer_drives_matched_one_interval_probe(self):
        import mujoco
        from experiments import authority
        from experiments.native_authority import one_interval
        from experiments.transfer import TransferWalker

        config = {**json.loads(authority.CONFIG.read_bytes()), **json.loads(authority.FREE_PITCH_CONFIG.read_bytes())}
        state, failed = authority.condition(config, 0.0)
        self.assertIsNone(failed)
        trials = []
        for arm in ("A", "passive"):
            plant = TransferWalker(free_pitch=True)
            mujoco.mj_setState(plant.model, plant.data, state, mujoco.mjtState.mjSTATE_INTEGRATION)
            mujoco.mj_forward(plant.model, plant.data)
            with connect("normal", arm) as peer:
                trials.append(one_interval(plant, config, peer, GOLDEN["session_id"]))
        a, b = trials
        self.assertEqual(a["initial_state_sha256"], b["initial_state_sha256"])
        self.assertEqual([r["physics_steps"] for r in trials], [4, 4])
        self.assertEqual([r["decision"]["command"] for r in trials], [0.01, 0.0])
        self.assertGreater(abs(a["after"]["left"]["velocity_rad_s"] - b["after"]["left"]["velocity_rad_s"]), 1e-6)
