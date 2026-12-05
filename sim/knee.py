"""Above-knee preview v1.0, host simulation only."""
import math

from experiments.transfer import TransferWalker


class StanceBrake:
    stiffness = 1500.0

    def __init__(self, capacity_nm, angle_rad):
        self.capacity = capacity_nm
        self.anchor = angle_rad
        self.torque = 0.0
        self.slip_rad = 0.0

    def move(self, angle):
        trial_deflection = self.anchor - angle
        yield_deflection = self.capacity / self.stiffness
        self.slip_rad = max(0.0, trial_deflection - yield_deflection)
        self.torque = self.stiffness * min(yield_deflection, max(0.0, trial_deflection))
        if trial_deflection < 0:
            self.anchor = angle
        elif self.slip_rad > 0:
            self.anchor = angle + yield_deflection


class KneeWalker(TransferWalker):
    def __init__(self):
        super().__init__(free_pitch=True)
        self._posture_axes = [axis for axis in self._posture_axes if axis[0] != "left_knee"]
        self.knee = self.data.joint("left_knee")
        self.motor_input = self.data.actuator("left_knee").ctrl
        self.gear = self.model.actuator("left_knee").gear[0]
        self.motor_nm = 0.0
        self.bearing_nm = 0.0
        self.brake_nm = 0.0
        self.motor_lost = False
        self.brake = None

    def disconnect(self):
        self.motor_lost = True
        self.motor_nm = 0.0
        self.motor_input[0] = 0.0

    def engage(self, capacity_nm):
        if not self.motor_lost or self.brake is not None or capacity_nm <= 0:
            raise ValueError("invalid stance-brake engagement")
        self.brake = StanceBrake(capacity_nm, float(self.knee.qpos[0]))

    def drive(self, ankle_ctrl, posture=None):
        super().drive(ankle_ctrl, posture)
        q, v = self.knee.qpos[0], self.knee.qvel[0]
        if not self.motor_lost:
            ref = posture["left_knee"] if posture is not None else 0.0
            target = max(-40.0, min(40.0, 140.0 * (ref - q) - 8.0 * v))
            gain = -math.expm1(-self.model.opt.timestep / 0.010)
            self.motor_nm += gain * (target - self.motor_nm)
        self.motor_input[0] = self.motor_nm / self.gear
        self.bearing_nm = -0.15 * math.tanh(v / 0.02)
        self.brake_nm = self.brake.torque if self.brake else 0.0
        self.knee.qfrc_applied[0] = self.bearing_nm + self.brake_nm

    def step(self, ankle_ctrl, posture=None):
        super().step(ankle_ctrl, posture)
        if self.brake:
            self.brake.move(float(self.knee.qpos[0]))
