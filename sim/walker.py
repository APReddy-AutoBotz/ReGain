"""Headless, simulation-only Walker plant. G0 direct controls are HOST-ONLY."""

from pathlib import Path

import mujoco
import numpy as np

from protocol.roles import LimbRoles


MODEL_XML = Path(__file__).parent / "third_party" / "dm_control" / "walker.xml"
DRIVEN_JOINTS = ("right_hip", "right_knee", "right_ankle", "left_hip", "left_knee")


def _bounded(value, limit):
    if value < -limit:
        return -limit
    if value > limit:
        return limit
    return value


class Walker:
    @property
    def roles(self):
        return self._roles

    def __init__(self, *, roles=LimbRoles.ONE):
        self._roles = LimbRoles(roles)
        self.model = mujoco.MjModel.from_xml_path(str(MODEL_XML))
        self.data = mujoco.MjData(self.model)
        mujoco.mj_forward(self.model, self.data)
        self.floor = self.model.geom("floor").id
        self.feet = {self.model.geom(side + "_foot").id: side for side in ("left", "right")}
        self.weight_n = mujoco.mj_getTotalmass(self.model) * -self.model.opt.gravity[2]
        # These arrays are live views into this plant's model and data.
        self._posture_axes = []
        for name in DRIVEN_JOINTS:
            if name in self.roles.joints:
                continue
            joint = self.data.joint(name)
            self._posture_axes.append((name, joint.qpos, joint.qvel, self.model.actuator(name).gear,
                                       self.data.actuator(name).ctrl))
        self._ankle_inputs = tuple(self.data.actuator(j).ctrl for j in self.roles.joints)
        self._supports = [(self.data.joint("rootx"), 350, 65, 45), (self.data.joint("rooty"), 180, 30, 30)]

    def drive(self, ankle_ctrl, posture=None):
        """Apply the fixed virtual posture driver and the separate left ankle input."""
        commands = (ankle_ctrl,) if self.roles is LimbRoles.ONE else ankle_ctrl
        if (not isinstance(commands, tuple) or len(commands) != len(self._ankle_inputs) or
                any(isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, float, np.floating, np.integer))
                    or not -1 <= v <= 1 for v in commands)):
            raise ValueError("expected a finite control in [-1, 1] for each commanded ankle")
        for name, qpos, qvel, gear, ctrl in self._posture_axes:
            reference = 0.0 if posture is None else posture[name]
            torque = 220 * (reference - qpos[0]) - 12 * qvel[0]
            ctrl[0] = _bounded(torque / gear[0], 1)
        for target, value in zip(self._ankle_inputs, commands):
            target[0] = value

        # Generalized horizontal force and pitch moment; the root Z DOF is free.
        for joint, stiffness, damping, bound in self._supports:
            force = -stiffness * joint.qpos[0] - damping * joint.qvel[0]
            joint.qfrc_applied[0] = _bounded(force, bound)

    def step(self, ankle_ctrl, posture=None):
        self.drive(ankle_ctrl, posture)
        mujoco.mj_step(self.model, self.data)
        # mj_step integrates qpos/qvel after computing contacts. Re-evaluate
        # derived quantities so pose, forces and time refer to the same sample.
        mujoco.mj_forward(self.model, self.data)

    def ground_forces(self):
        forces = {"left": np.zeros(3), "right": np.zeros(3)}
        counts = {"left": 0, "right": 0}
        other_ground_contacts = 0
        wrench = np.zeros(6)
        for index in range(self.data.ncon):
            contact = self.data.contact[index]
            a, b = contact.geom
            if contact.efc_address < 0 or self.floor not in (a, b):
                continue
            side = self.feet.get(b if a == self.floor else a)
            if side is None:
                other_ground_contacts += 1
                continue
            mujoco.mj_contactForce(self.model, self.data, index, wrench)
            # Basis vectors are rows. Positive normal points from geom[0] to geom[1].
            on_geom_b = contact.frame.reshape(3, 3).T @ wrench[:3]
            forces[side] += on_geom_b if a == self.floor else -on_geom_b
            counts[side] += 1
        return forces, counts, other_ground_contacts

    def observation(self, session_id, seq, host_sent_monotonic_ns):
        forces, counts, _ = self.ground_forces()
        torso = self.data.joint("rooty")
        sample = {
            "type": "OBSERVATION",
            "version": 1,
            "session_id": session_id,
            "seq": seq,
            "sim_time_s": float(self.data.time),
            "host_sent_monotonic_ns": str(host_sent_monotonic_ns),
            "valid": not bool(self.data.warning.number.any()),
            "torso_pitch_rad": float(torso.qpos[0]),
            "pitch_rate_rad_s": float(torso.qvel[0]),
            "com_xz_m": self.data.body("torso").subtree_com[[0, 2]].tolist(),
            "com_velocity_xz_m_s": self.data.sensor("torso_subtreelinvel").data[[0, 2]].tolist(),
        }
        for side, vector in forces.items():
            joint = self.data.joint(side + "_ankle")
            sample[side] = {
                "normal_force_n": float(vector[2]),
                "resultant_force_n": float(np.linalg.norm(vector)),
                "ground_force_vector_n": vector.tolist(),
                "contact": counts[side] > 0,
                "position_rad": float(joint.qpos[0]),
                "velocity_rad_s": float(joint.qvel[0]),
            }
        return sample
