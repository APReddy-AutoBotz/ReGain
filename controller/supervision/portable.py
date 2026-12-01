"""Typed adapter to the portable C++17 supervisor for host experiments."""

import ctypes as ct
from enum import IntEnum
from functools import lru_cache

from controller.core.build_policy import library_path


class Kind(IntEnum):
    REGISTER = 1
    PROPOSE = 2
    TIMER = 3
    CANCEL = 4
    DISCONNECT = 5


class Status(IntEnum):
    IGNORED = 0
    REGISTERED = 1
    APPROVED = 2
    REJECTED = 3
    STOP = 4
    DEGRADED_APPROVED = 5


class Reason(IntEnum):
    OK = 0
    TIMEOUT = 1
    IDENTITY = 2
    INVALID_OBS = 3
    BOUNDS = 4
    SLEW = 5
    UNAUTHORIZED = 6
    CANCELED = 7
    DISCONNECTED = 8
    OVERLAP = 9
    CLOCK = 10
    POLICY_BUDGET = 11


class Event(ct.Structure):
    _fields_ = [("generation", ct.c_uint64), ("now_ns", ct.c_uint64), ("peer", ct.c_uint64),
                ("seq", ct.c_uint32), ("kind", ct.c_uint32),
                ("sim_time_s", ct.c_double), ("pitch_rad", ct.c_double),
                ("com_z_m", ct.c_double), ("command", ct.c_double), ("valid", ct.c_uint32)]


class Outcome(ct.Structure):
    _fields_ = [("generation", ct.c_uint64), ("received_ns", ct.c_uint64), ("decided_ns", ct.c_uint64),
                ("seq", ct.c_uint32), ("status", ct.c_uint32), ("reason", ct.c_uint32),
                ("command", ct.c_double)]


@lru_cache(maxsize=1)
def _library():
    lib = ct.CDLL(str(library_path("guard")))
    lib.rg_guard_size.argtypes = []
    lib.rg_guard_size.restype = ct.c_uint32
    lib.rg_guard_reset.argtypes = [ct.c_void_p, ct.c_uint64, ct.c_uint64, ct.c_uint64, ct.c_uint64, ct.c_double]
    lib.rg_guard_reset.restype = ct.c_int
    lib.rg_guard_set_policy_budget.argtypes = [ct.c_void_p, ct.c_uint64]
    lib.rg_guard_set_policy_budget.restype = ct.c_int
    lib.rg_guard_dispatch.argtypes = [ct.c_void_p, ct.POINTER(Event), ct.POINTER(Outcome)]
    lib.rg_guard_dispatch.restype = None
    lib.rg_guard_stopped.argtypes = [ct.c_void_p]
    lib.rg_guard_stopped.restype = ct.c_int
    return lib


class PortableSupervisor:
    """Single event consumer. The adapter authenticates roles before dispatch."""

    def __init__(self):
        self.lib = _library()
        words = (self.lib.rg_guard_size() + 7) // 8
        self._state = (ct.c_uint64 * words)()

    def reset(self, generation, timeout_ns, ingress_peer, policy_peer, max_step, *, policy_budget_ns=None):
        if not self.lib.rg_guard_reset(self._state, generation, timeout_ns, ingress_peer, policy_peer, max_step):
            raise ValueError("supervisor reset denied")
        if policy_budget_ns is not None and not self.lib.rg_guard_set_policy_budget(self._state, policy_budget_ns):
            raise ValueError("invalid pre-run policy budget")

    @property
    def stopped(self):
        return bool(self.lib.rg_guard_stopped(self._state))

    def dispatch(self, event):
        outcome = Outcome()
        self.lib.rg_guard_dispatch(self._state, ct.byref(event), ct.byref(outcome))
        return outcome
