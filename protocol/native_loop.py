"""Host step gate for one binary-framed, pinned-SSH native supervisor session."""

import json
import math
import queue
import re
import subprocess
import secrets
import socket
import threading
import time

from .host_gate import Decision, GateStopped, HostStepGate, JointDecision, JointFrame
from .roles import LimbRoles
from .observation import body_length
from .replay import ssh_command


ARMS = ("A", "B", "C", "C-ablation", "phase", "passive")
MAX_RESPONSE = 2048
_LABEL = re.compile(r"[A-Za-z0-9_-]{1,64}")
_DECISION_FIELDS = {"version", "type", "generation", "session_id", "seq", "host_sent_monotonic_ns",
                    "status", "ankle_ctrl", "phase", "reason", "received_ns", "decided_ns"}


def _label(value):
    return isinstance(value, str) and _LABEL.fullmatch(value)


def _uint64(value):
    if not isinstance(value, str) or not re.fullmatch(r"0|[1-9][0-9]{0,19}", value) or int(value) >= 2**64:
        raise GateStopped("invalid clock field")
    return int(value)


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise GateStopped("duplicate guest response field")
    return obj


def _object(body):
    try:
        obj = json.loads(body.decode("utf-8"), object_pairs_hook=_unique)
    except (ValueError, RecursionError) as error:
        raise GateStopped("invalid UTF-8 guest response") from error
    if type(obj) is not dict:
        raise GateStopped("guest response must be an object")
    return obj


def _validate_control(status, ctrl, allow_degraded):
    if status == "APPROVED" or (allow_degraded and status == "DEGRADED_APPROVED"):
        if type(ctrl) not in (int, float) or not -0.5 <= ctrl <= 0.5:
            raise GateStopped("invalid approved virtual command")
    elif status not in ("STOP", "REJECTED") or ctrl is not None:
        raise GateStopped("invalid terminal decision")


def _decision(body, *, allow_degraded=False, roles=LimbRoles.ONE):
    roles = LimbRoles(roles)
    obj = _object(body)
    if (obj.get("type") != "DECISION" or type(obj.get("version")) is not int
            or obj["version"] != roles.decision_version or type(obj.get("generation")) is not int
            or obj["generation"] != 1 or type(obj.get("seq")) is not int or not 1 <= obj["seq"] < 2**31
            or not _label(obj.get("session_id"))):
        raise GateStopped("invalid decision schema")
    _uint64(obj.get("host_sent_monotonic_ns"))
    received, decided = _uint64(obj.get("received_ns")), _uint64(obj.get("decided_ns"))
    if received > decided:
        raise GateStopped("guest clock reversed")
    identity = (obj["version"], 1, obj["session_id"], obj["seq"], obj["host_sent_monotonic_ns"])
    if roles is LimbRoles.TWO:
        keys = (_DECISION_FIELDS - {"status", "ankle_ctrl", "phase", "reason"}) | {"joints"}
        joints = obj.get("joints")
        if obj.keys() != keys or type(joints) is not dict or set(joints) != set(roles.joints):
            raise GateStopped("invalid joint decision schema")
        controls = []
        for joint in roles.joints:
            d = joints[joint]
            if type(d) is not dict or d.keys() != {"status", "command", "reason"} or not _label(d["reason"]):
                raise GateStopped("invalid per-joint decision")
            _validate_control(d["status"], d["command"], allow_degraded)
            controls.append(JointDecision(joint, d["status"], d["command"], d["reason"]))
        return JointFrame(*identity, tuple(controls), received, decided)
    if "phase_source" in obj and (obj["phase_source"] not in ("policy", "none") or
                                  obj.get("phase") not in ("unknown", "right-support", "double-support", "left-support")):
        raise GateStopped("invalid phase telemetry")
    if (obj.keys() not in (_DECISION_FIELDS, _DECISION_FIELDS | {"phase_source"})
            or not all(_label(obj[k]) for k in ("phase","reason"))):
        raise GateStopped("invalid decision schema")
    _validate_control(obj["status"], obj["ankle_ctrl"], allow_degraded)
    return Decision(*identity, obj["status"], obj["ankle_ctrl"], obj["phase"], obj["reason"], received, decided)


def encode_joint_decision(frame):
    """Serialize a per-joint supervisor result with the normal bounded length prefix."""
    if type(frame) is not JointFrame or tuple(j.joint for j in frame.joints) != LimbRoles.TWO.joints:
        raise ValueError("expected one ordered decision for each commanded ankle")
    packet = {"type":"DECISION", "version":frame.version, "generation":frame.generation,
              "session_id":frame.session_id, "seq":frame.seq, "host_sent_monotonic_ns":frame.host_token,
              "received_ns":str(frame.received_ns), "decided_ns":str(frame.decided_ns),
              "joints":{j.joint:{"status":j.status,"command":j.command,"reason":j.reason} for j in frame.joints}}
    body = json.dumps(packet, separators=(",", ":"), allow_nan=False).encode("utf-8")
    if len(body) > MAX_RESPONSE:
        raise ValueError("joint decision exceeds the native response bound")
    _decision(body, allow_degraded=True, roles=LimbRoles.TWO)
    return len(body).to_bytes(4, "big") + body


def native_ssh_command(address, port, user, pin_file, session, arm, weight_n, envelope_fraction, identity_file=None):
    if not _label(session) or arm not in ARMS:
        raise ValueError("invalid session or policy arm")
    if not math.isfinite(weight_n) or weight_n <= 0 or not 0 < envelope_fraction <= 2:
        raise ValueError("invalid model weight or profile")
    # Reuse the G0 pinned target and noninteractive private SSH options.
    args = ssh_command(address, port, user, pin_file, identity_file)[:-1]
    return [*args, "./regain-loop", session, arm, format(weight_n, ".17g"), format(envelope_fraction, ".17g")]


def _read_exact(stream, size):
    data = bytearray()
    while len(data) < size:
        part = stream.read(size - len(data))
        if not part:
            raise EOFError("guest stream disconnected")
        data.extend(part)
    return bytes(data)


def _read_body(stream):
    size = body_length(_read_exact(stream, 4))
    if size > MAX_RESPONSE:
        raise GateStopped("guest response exceeds 2048 bytes")
    return _read_exact(stream, size)


class NativeSession:
    """One pending request on one private session. Every error latches STOP."""

    def __init__(self, command, session, arm, *, startup_timeout_s=15, timeout_ns=1_000_000_000,
                 stderr=None, transport="stdio", allow_degraded=False, roles=LimbRoles.ONE):
        if not _label(session) or arm not in ARMS or not 0 < startup_timeout_s <= 60:
            raise ValueError("invalid native session configuration")
        self._authority = object()
        self.host = HostStepGate(session, self._authority, control_period_s=0.01, timeout_ns=timeout_ns,
                                 allow_degraded=allow_degraded, roles=roles)
        self._requests = queue.Queue(maxsize=1)
        self._replies = queue.Queue(maxsize=1)
        self._closed = False
        if transport not in ("stdio", "tcp"):
            raise ValueError("invalid native transport")
        self._tcp = transport == "tcp"
        self._socket = None
        start = time.monotonic()
        self._proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr, bufsize=0)
        self._worker = threading.Thread(target=self._io, daemon=True, name="regain-native-stdio")
        self._worker.start()
        try:
            obj = _object(self._receive(start + startup_timeout_s - time.monotonic()))
            expected = {"type": "READY", "version": 1, "generation": 1, "session_id": session, "arm": arm}
            if self.host.roles is LimbRoles.TWO:
                expected.update(version=2, roles=self.host.roles.value)
            if obj != expected or any(type(obj[k]) is not type(v) for k, v in expected.items()):
                raise GateStopped("wrong guest startup identity")
            if time.monotonic() >= start + startup_timeout_s:
                raise GateStopped("guest startup deadline")
        except BaseException:
            self._abort("guest startup failed")
            raise

    def _io(self):
        # Pipe I/O on Windows can block even when the guest is unresponsive.
        # Only this worker touches the pipes; the simulation times its own wait.
        reader, writer = self._proc.stdout, self._proc.stdin
        try:
            if self._tcp:
                token = secrets.token_bytes(32)
                if writer.write(token) != len(token) or _read_exact(reader, 7) != b"LISTEN\n":
                    raise GateStopped("guest TCP listener unavailable")
                self._socket = socket.create_connection(("127.0.0.1", 45223), timeout=5)
                self._socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                self._socket.sendall(len(token).to_bytes(4, "big") + token)
                reader = self._socket.makefile("rb", buffering=0)
                writer = self._socket.makefile("wb", buffering=0)
            self._replies.put_nowait(_read_body(reader))
            while True:
                frame = self._requests.get()
                if frame is None:
                    return
                view = memoryview(frame)
                while view:
                    written = writer.write(view)
                    if not written:
                        raise EOFError("guest input disconnected")
                    view = view[written:]
                self._replies.put_nowait(_read_body(reader))
        except (EOFError, OSError, ValueError, GateStopped) as error:
            self._replies.put_nowait(GateStopped(str(error)))
        finally:
            if self._socket is not None:
                reader.close()
                writer.close()
                self._socket.close()
            self._proc.stdin.close()
            self._proc.stdout.close()

    def _receive(self, seconds):
        if seconds <= 0:
            raise GateStopped("host deadline")
        try:
            payload = self._replies.get(timeout=seconds)
        except queue.Empty as error:
            raise GateStopped("host deadline") from error
        if isinstance(payload, GateStopped):
            raise payload
        if self._proc.poll() is not None:
            raise GateStopped("guest session exited")
        return payload

    def fault_policy(self, action):
        if action not in ("kill", "hang", "restart") or self.host.stopped_reason or self.host.pending:
            raise GateStopped("fault injection requires an active interval boundary")
        try:
            body = json.dumps({"type": "FAULT", "action": action}, separators=(",", ":")).encode("ascii")
            self._requests.put_nowait(len(body).to_bytes(4, "big") + body)
            ack = _object(self._receive(self.host.timeout_ns / 1e9))
            if ack != {"type": "FAULT_ACK", "action": action, "session_id": self.host.session_id}:
                raise GateStopped("missing native fault acknowledgement")
        except BaseException:
            self._abort("policy fault control disconnected")
            raise

    def cycle(self, observation, advance):
        try:
            frame = self.host.begin(observation)
            self._requests.put_nowait(frame)
            reply = _decision(self._receive(self.host.remaining_ns() / 1e9), allow_degraded=self.host.allow_degraded,
                              roles=self.host.roles)
            return self.host.accept(reply, source=self._authority, advance=advance)
        except BaseException as error:
            self._abort(str(error) if isinstance(error, GateStopped) else "native control interval failed")
            raise

    def _abort(self, reason):
        self.host.stop(reason)
        if not self._closed:
            if self._socket is not None:
                try:
                    self._socket.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
            self._proc.kill()
            self.close()

    def close(self):
        if self._closed:
            return
        self._closed = True
        self.host.stop("session closed")
        try:
            self._requests.put_nowait(None)
        except queue.Full:
            self._proc.kill()
        try:
            self._proc.wait(timeout=1)
        except subprocess.TimeoutExpired:
            self._proc.kill()
            self._proc.wait(timeout=1)
        self._worker.join(timeout=1)

    @property
    def returncode(self):
        """SSH channel process exit, available after closing this session."""
        return self._proc.poll()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
