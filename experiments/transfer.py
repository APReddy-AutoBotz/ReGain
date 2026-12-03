"""HOST-ONLY reference movement for the supported sagittal Walker experiment."""

import math

from sim.walker import Walker
from protocol.roles import LimbRoles


class TransferWalker(Walker):
    """Moves leg posture references. All generalized coordinates remain dynamic."""

    def __init__(self, free_pitch=False, *, roles=LimbRoles.ONE):
        super().__init__(roles=roles)
        self.free_pitch = free_pitch

    def drive(self, ankle_ctrl, posture=None):
        super().drive(ankle_ctrl, posture)
        if self.free_pitch:
            self.data.joint("rooty").qfrc_applied[0] = 0.0

    def transfer_step(self, fraction, flexion, command):
        left = (1 - fraction) * flexion
        right = fraction * flexion
        self.step(command, {
            "left_hip": left / 2, "left_knee": -left,
            "right_hip": right / 2, "right_knee": -right, "right_ankle": right / 2,
        })


def smooth_fraction(step, count):
    t = min(1, max(0, step / count))
    return t * t * (3 - 2 * t)


def command_pulse(step, count, amplitude):
    if step <= 0 or step >= count:
        return 0.0
    return amplitude * math.sin(math.pi * step / count) ** 2
