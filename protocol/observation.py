"""G0 host wire codec. Decoding identifies an observation, never an approval."""

import json
import math
import re
import struct


MAX_BODY_BYTES = 16 * 1024
_HEADER = struct.Struct("!I")
_MAX_UINT64 = "18446744073709551615"
_LIMB_FIELDS = {
    "normal_force_n", "resultant_force_n", "ground_force_vector_n", "contact",
    "position_rad", "velocity_rad_s",
}
_OBS_FIELDS = {
    "type", "version", "session_id", "seq", "sim_time_s", "host_sent_monotonic_ns",
    "valid", "left", "right", "torso_pitch_rad", "pitch_rate_rad_s",
    "com_xz_m", "com_velocity_xz_m_s",
}


class ObservationError(ValueError):
    """The observation cannot enter a simulation cycle."""


def _fields(value, required, name):
    if not isinstance(value, dict) or value.keys() != required:
        raise ObservationError(f"invalid {name} fields")


def _number(value, name, minimum=None):
    if type(value) not in (int, float):
        raise ObservationError(f"{name} must be a number")
    try:
        finite = math.isfinite(value)
    except OverflowError:
        finite = False
    if not finite or (minimum is not None and value < minimum):
        raise ObservationError(f"{name} outside numeric range")


def _vector(value, length, name):
    if not isinstance(value, list) or len(value) != length:
        raise ObservationError(f"{name} must have {length} components")
    for component in value:
        _number(component, name)


def validate_observation(sample):
    _fields(sample, _OBS_FIELDS, "observation")
    if type(sample["version"]) is not int or sample["version"] != 1 or sample["type"] != "OBSERVATION":
        raise ObservationError("unsupported observation type or version")
    if sample["valid"] is not True:
        raise ObservationError("observation invalid")
    session = sample["session_id"]
    if not isinstance(session, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", session):
        raise ObservationError("invalid session_id")
    if type(sample["seq"]) is not int or not 1 <= sample["seq"] <= 2147483647:
        raise ObservationError("invalid sequence")
    token = sample["host_sent_monotonic_ns"]
    if (not isinstance(token, str) or not re.fullmatch(r"0|[1-9][0-9]{0,19}", token)
            or (len(token) == 20 and token > _MAX_UINT64)):
        raise ObservationError("invalid host clock token")
    _number(sample["sim_time_s"], "sim_time_s", minimum=0)
    _number(sample["torso_pitch_rad"], "torso_pitch_rad")
    _number(sample["pitch_rate_rad_s"], "pitch_rate_rad_s")
    _vector(sample["com_xz_m"], 2, "com_xz_m")
    _vector(sample["com_velocity_xz_m_s"], 2, "com_velocity_xz_m_s")
    for side in ("left", "right"):
        limb = sample[side]
        _fields(limb, _LIMB_FIELDS, side)
        if type(limb["contact"]) is not bool:
            raise ObservationError("invalid contact flag")
        _number(limb["position_rad"], "position_rad")
        _number(limb["velocity_rad_s"], "velocity_rad_s")
        _number(limb["normal_force_n"], "normal_force_n", minimum=0)
        if limb["resultant_force_n"] is not None:
            _number(limb["resultant_force_n"], "resultant_force_n", minimum=0)
        if limb["ground_force_vector_n"] is not None:
            _vector(limb["ground_force_vector_n"], 3, "ground_force_vector_n")


def body_length(header):
    """Call before allocating or reading a body from a stream."""
    if len(header) != _HEADER.size:
        raise ObservationError("incomplete length prefix")
    length, = _HEADER.unpack(header)
    if not 1 <= length <= MAX_BODY_BYTES:
        raise ObservationError("frame length outside bounds")
    return length


def encode_observation(sample):
    validate_observation(sample)
    body = json.dumps(sample, allow_nan=False, separators=(",", ":")).encode("utf-8")
    if len(body) > MAX_BODY_BYTES:
        raise ObservationError("frame length outside bounds")
    return _HEADER.pack(len(body)) + body


def _unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ObservationError("duplicate JSON field")
        result[key] = value
    return result


def decode_observation(frame, *, session_id, expected_seq):
    """Validate one complete frame against the receiver's pending identity."""
    length = body_length(frame[:_HEADER.size])
    if len(frame) != _HEADER.size + length:
        raise ObservationError("body length mismatch")
    try:
        sample = json.loads(frame[_HEADER.size:].decode("utf-8"), object_pairs_hook=_unique_fields)
    except (ValueError, RecursionError) as error:
        raise ObservationError("invalid UTF-8 JSON body") from error
    validate_observation(sample)
    if sample["session_id"] != session_id or sample["seq"] != expected_seq:
        raise ObservationError("unexpected session or sequence")
    return sample
