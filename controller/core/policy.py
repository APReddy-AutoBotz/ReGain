"""HOST-ONLY ctypes adapter. Each Policy owns state for a single simulation run."""

from ctypes import CDLL, POINTER, Structure, byref, c_double, c_int
from dataclasses import dataclass
from functools import lru_cache
import math
from types import MappingProxyType

from protocol.observation import validate_observation
from .build_policy import library_path


ARMS = ("A", "B", "C", "C-ablation", "phase", "passive")
PROFILES = MappingProxyType({"nominal": 1.0, "restricted": 0.8})
PHASES = ("unknown", "right-support", "double-support", "left-support")
REASONS = ("local-impedance", "mirrored-motion", "bilateral-load", "posture",
           "fixed-phase-bias", "zero-input", "uncertain-contact")


class _Sensors(Structure):
    _fields_ = [(k, c_double) for k in (
        "left_normal_n", "right_normal_n", "right_resultant_n", "left_angle_rad",
        "right_angle_rad", "left_velocity_rad_s", "right_velocity_rad_s",
        "pitch_rad", "pitch_rate_rad_s", "com_vx_m_s",
    )] + [("left_contact", c_int), ("right_contact", c_int)]


class _PhaseState(Structure):
    _fields_ = [(k, c_int) for k in ("phase", "pending", "consecutive", "left_loaded", "right_loaded")]


class _State(Structure):
    _fields_ = [("contact", _PhaseState), ("last_command", c_double),
                ("excess_integral_bw_s", c_double), ("violation_dwell_s", c_double)]


class _Result(Structure):
    _fields_ = [("command", c_double), ("phase", c_int), ("reason", c_int)]


@lru_cache(maxsize=1)
def _library():
    path = library_path()
    if not path.exists():
        raise RuntimeError("Build the host library with python -m controller.core.build_policy policy")
    lib = CDLL(str(path))
    lib.regain_propose.argtypes = [POINTER(_State), POINTER(_Sensors), c_int, c_double,
                                   c_double, c_double, POINTER(_Result)]
    lib.regain_propose.restype = c_int
    lib.regain_propose_side.argtypes = [POINTER(_State), POINTER(_Sensors), c_int, c_double, c_int,
                                        c_double, c_double, c_double, POINTER(_Result)]
    lib.regain_propose_side.restype = c_int
    lib.regain_update_phase.argtypes = [POINTER(_PhaseState), POINTER(_Sensors), c_double]
    lib.regain_update_phase.restype = c_int
    return lib


def _sensors(observation):
    validate_observation(observation)
    left, right = observation["left"], observation["right"]
    resultant = right["resultant_force_n"]
    return _Sensors(left["normal_force_n"], right["normal_force_n"],
                    right["normal_force_n"] if resultant is None else resultant,
                    left["position_rad"], right["position_rad"], left["velocity_rad_s"],
                    right["velocity_rad_s"], observation["torso_pitch_rad"],
                    observation["pitch_rate_rad_s"], observation["com_velocity_xz_m_s"][0],
                    left["contact"], right["contact"])


@dataclass(frozen=True)
class Proposal:
    command: float
    phase: str
    reason: str


@dataclass(frozen=True, init=False)
class Policy:
    arm: str
    side: str
    weight_n: float
    envelope_fraction: float
    period_s: float

    def __init__(self, arm, *, weight_n, envelope_fraction, period_s=0.01, side="left"):
        if side not in ("left", "right"):
            raise ValueError("unknown commanded ankle")
        object.__setattr__(self, "side", side)
        if arm not in ARMS:
            raise ValueError("unknown policy arm")
        for name, value in (("weight_n", weight_n), ("envelope_fraction", envelope_fraction),
                            ("period_s", period_s)):
            if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"invalid {name}")
        if envelope_fraction > 2 or period_s > 0.05:
            raise ValueError("envelope or period exceeds model range")
        object.__setattr__(self, "arm", arm)
        object.__setattr__(self, "weight_n", weight_n)
        object.__setattr__(self, "envelope_fraction", envelope_fraction)
        object.__setattr__(self, "period_s", period_s)
        object.__setattr__(self, "_state", _State())

    def propose(self, observation):
        sensors = _sensors(observation)
        result = _Result()
        left = observation["left"]
        opposite_resultant = left["resultant_force_n"] if left["resultant_force_n"] is not None else left["normal_force_n"]
        ok = _library().regain_propose_side(byref(self._state), byref(sensors), int(self.side == "right"),
                                            opposite_resultant, ARMS.index(self.arm), self.weight_n,
                                            self.envelope_fraction, self.period_s, byref(result))
        if not ok:
            raise ValueError("portable worker rejected input")
        return Proposal(result.command, PHASES[result.phase], REASONS[result.reason])


class PhaseEstimator:
    """Standalone T04 estimator; an invalid observation resets history to unknown."""

    def __init__(self, weight_n):
        if not math.isfinite(weight_n) or weight_n <= 0:
            raise ValueError("invalid weight_n")
        self.weight_n = weight_n
        self._state = _PhaseState()

    def update(self, observation):
        try:
            sensors = _sensors(observation)
        except ValueError:
            sensors = None
        phase = _library().regain_update_phase(byref(self._state), byref(sensors) if sensors is not None else None,
                                               self.weight_n)
        return PHASES[phase]
