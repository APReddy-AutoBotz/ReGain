"""Host-only framing and all-joint gate tests, using the shared observation and decision fixtures."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import unittest

from experiments.transfer import TransferWalker
from protocol.host_gate import GateStopped, HostStepGate
from protocol.native_loop import _decision, encode_joint_decision
from protocol.roles import LimbRoles


FIXTURES = Path(__file__).with_name("fixtures")
OBS = json.loads((FIXTURES / "observation-v1.json").read_bytes())
FRAME = (FIXTURES / "decision-v2.json").read_bytes()


class RoleTests(unittest.TestCase):
    def opened(self, allow_degraded=False):
        authority = object()
        gate = HostStepGate(OBS["session_id"], authority, roles=LimbRoles.TWO, clock=lambda:10,
                            allow_degraded=allow_degraded)
        gate.begin(OBS)
        return gate, authority

    def test_pair_applies_atomically_in_joint_order(self):
        gate, source = self.opened()
        steps = []
        reply = _decision(FRAME, roles=LimbRoles.TWO)
        wire = encode_joint_decision(reply)
        self.assertEqual(int.from_bytes(wire[:4], "big"), len(wire)-4)
        self.assertEqual(_decision(wire[4:], roles=LimbRoles.TWO), reply)
        gate.accept(reply, source=source, advance=steps.append)
        self.assertEqual(steps, [(-0.02, 0.02)])

    def test_invalid_right_control_never_applies_left(self):
        reply = _decision(FRAME, roles=LimbRoles.TWO)
        for change in ({"command":0.03},{"command":0.51},{"command":float("nan")},
                       {"status":"STOP","command":None},{"status":"DEGRADED_APPROVED","command":0.0}):
            gate, source = self.opened()
            bad = replace(reply, joints=(reply.joints[0],replace(reply.joints[1],**change)))
            with self.assertRaises(GateStopped):
                gate.accept(bad, source=source, advance=self.fail)
            self.assertIsNotNone(gate.stopped_reason)
        gate, source = self.opened()
        with self.assertRaises(GateStopped):
            gate.accept(replace(reply,session_id="other"),source=source,advance=self.fail)

    def test_exact_joint_set_and_version(self):
        base = json.loads(FRAME)
        for key in ("missing","extra","wrong-version","duplicate"):
            obj=deepcopy(base)
            if key=="missing": del obj["joints"]["right_ankle"]
            if key=="extra": obj["joints"]["other"] = obj["joints"]["left_ankle"]
            if key=="wrong-version": obj["version"]=1
            data=json.dumps(obj).encode()
            if key=="duplicate": data=data.replace(b'"joints":',b'"joints": {}, "joints":')
            with self.assertRaises(GateStopped):
                _decision(data,roles=LimbRoles.TWO)
        with self.assertRaises(GateStopped):
            _decision(FRAME,roles=LimbRoles.ONE)

    def test_per_joint_degradation_latches_without_partial_step(self):
        gate,source = self.opened(True)
        reply=_decision(FRAME,roles=LimbRoles.TWO)
        left=replace(reply.joints[0],status="DEGRADED_APPROVED",command=0.0)
        gate.accept(replace(reply,joints=(left,reply.joints[1])),source=source,advance=lambda _:None)
        obs={**OBS,"seq":2,"sim_time_s":0.01,"host_sent_monotonic_ns":"12"}
        gate.begin(obs)
        with self.assertRaises(GateStopped):
            gate.accept(replace(reply,seq=2,host_token="12"),source=source,advance=self.fail)

    def test_plant_roles_are_immutable_and_both_inputs_are_required(self):
        plant=TransferWalker(free_pitch=True,roles="two-prosthesis")
        with self.assertRaises(AttributeError):
            plant.roles=LimbRoles.ONE
        with self.assertRaises(ValueError):
            plant.step(0.1)
        plant.transfer_step(0.0,0.6,(-0.1,0.2))
        self.assertEqual(tuple(plant.data.actuator(j).ctrl[0] for j in plant.roles.joints),(-0.1,0.2))
        before=plant.data.ctrl.copy()
        with self.assertRaises(ValueError):
            plant.step((0.5,float("nan")))
        self.assertTrue((before==plant.data.ctrl).all())
