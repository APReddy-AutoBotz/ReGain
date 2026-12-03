"""Run-bound command roles shared by the simulated plant and host protocol."""
from enum import Enum


class LimbRoles(Enum):
    ONE = "one-prosthesis"
    TWO = "two-prosthesis"

    @property
    def joints(self):
        return ("left_ankle",) if self is LimbRoles.ONE else ("left_ankle", "right_ankle")

    @property
    def decision_version(self):
        return 1 if self is LimbRoles.ONE else 2
