"""Select the immutable ankle configuration before launch on the existing workbench."""
import json
import threading
import time
import uuid

import mujoco
import numpy as np

from controller.supervision.two_portable import ARMS, DIRECTIONS
from experiments import authority_v2, two_matched
from protocol.host_gate import GateStopped
from protocol.two_guest import open_pair, verify_freeze
from studio.live import LiveRuns, DISPLAY_PERIOD_S, INTERVALS, MATRIX, ROOT, _blank, _sample, _utc
from studio.scene_pose import model_scale, scene_contacts, scene_frame


MATCHED = ROOT/"evidence/v2/20261201-stage-c/matched"


def starting_state(direction, offset):
    if direction not in DIRECTIONS or offset not in MATRIX["root_x_velocity_offsets_m_s"]:
        raise ValueError("Select a measured two-prosthesis starting condition")
    index = MATRIX["root_x_velocity_offsets_m_s"].index(offset)
    state = np.load(MATCHED/"states"/f"{direction}-{index}-1.npy", allow_pickle=False)
    record = next(t for t in json.loads((MATCHED/"results.json").read_bytes())["trials"] if
                  t["direction"]==direction and t["offset_m_s"]==offset and t["repeat"]==1 and t["arm"]=="L2")
    if two_matched.digest(state) != record["initial_state_sha256"]:
        raise ValueError("Preview conditioning snapshot differs from the matched study")
    return state


def preview(direction, offset):
    state=starting_state(direction, offset)
    plant=authority_v2.plant()
    mujoco.mj_setState(plant.model,plant.data,state,mujoco.mjtState.mjSTATE_INTEGRATION)
    mujoco.mj_forward(plant.model,plant.data)
    return {**scene_frame(plant),"model":model_scale(plant),"source":"Recorded two-prosthesis host-only conditioning",
            "state_sha256":two_matched.digest(state)}


class DisplayPeer:
    """Hold the host STOP lock while applying any freshly approved pair."""
    def __init__(self, peer, live):
        self.peer, self.live = peer,live
        self.start_ns = self.approved_ns = None

    @property
    def last_reply(self):
        return self.peer.last_reply

    @last_reply.setter
    def last_reply(self, value):
        self.peer.last_reply=value

    def cycle(self, obs, advance):
        self.start_ns=time.perf_counter_ns()
        self.approved_ns=None
        def apply(pair):
            with self.live._lock:
                if self.live._state["status"]!="running":
                    raise GateStopped("Host stop requested")
                self.approved_ns=time.perf_counter_ns()
                advance(pair)
        return self.peer.cycle(obs,apply)

    def close(self):
        self.peer.close()


class _ContactSamples(list):
    """Observe the plant at the frozen one-limb loop's post-command display callback (append)."""
    def __init__(self, plant):
        super().__init__()
        self.plant = plant

    def append(self, sample):
        super().append({**sample, "contacts": scene_contacts(self.plant)})


class WorkbenchRuns(LiveRuns):
    def _transfer(self, plant, peer, session):
        # The legacy loop holds its lock while publishing each display sample.
        # Collect its extra display fields while that sample still owns the plant.
        with self._lock:
            self._state["samples"] = _ContactSamples(plant)
            self._state["model"] = model_scale(plant)
        try:
            super()._transfer(plant, peer, session)
        finally:
            with self._lock:
                self._state["samples"] = list(self._state["samples"])

    def export(self):
        evidence = super().export()
        if evidence["config"].get("roles") == "two-prosthesis":
            evidence["format"] = "regain-studio-two-prosthesis-v2"
        return evidence

    def start(self, values):
        if type(values) is not dict:
            raise ValueError("Expected a run configuration object")
        values=dict(values)
        roles=values.pop("roles","one-prosthesis")
        if roles=="one-prosthesis":
            return super().start(values)
        if roles!="two-prosthesis":
            raise ValueError("Unknown limb configuration")
        selected={"roles":roles,"arm":"X2","direction":"right-to-left","offset":0.0,"profile":"restricted",
                  "degraded":False,"policy_budget_ms":50}
        if set(values)-selected.keys():
            raise ValueError("Unknown two-prosthesis configuration")
        selected.update(values)
        if (selected["arm"] not in ARMS or selected["direction"] not in DIRECTIONS or selected["profile"]!="restricted" or
                type(selected["offset"]) not in (int,float) or selected["offset"] not in MATRIX["root_x_velocity_offsets_m_s"] or
                type(selected["degraded"]) is not bool or type(selected["policy_budget_ms"]) is not int or selected["policy_budget_ms"]!=50):
            raise ValueError("Choose a preview arm, measured movement and offset, and the validated 50 ms policy budget")
        with self._lock:
            if self._closed or self._state["status"]!="idle" or (self._thread and self._thread.is_alive()):
                raise RuntimeError("Reset the current run before choosing a new configuration")
            session="studio-two-"+uuid.uuid4().hex
            self._state={**_blank(),"id":session,"status":"starting","config":selected,"started_utc":_utc(),
                         "source":"Two prostheses (preview) | live QNX 8 + MuJoCo","stopped_legs":[]}
            self._state["units"].update(command="dimensionless left ankle control",right_command="dimensionless right ankle control")
            self._requests=[]
            self._wake.clear()
            self._event("start_requested")
            self._thread=threading.Thread(target=self._run_pair,args=(session,selected),daemon=True)
            self._thread.start()
        return self.snapshot()

    def fault(self,kind="pitch"):
        with self._interval, self._lock:
            if self._state["config"].get("roles")=="two-prosthesis":
                samples = self._state["samples"]
                last = samples[-1].get("joints", {}) if samples else {}
                latched = last.get(kind+"_ankle", {}).get("status")=="DEGRADED_APPROVED"
                if kind not in ("pitch","left","right") or kind in self._state["stopped_legs"] or latched:
                    raise ValueError("Select an active ankle policy")
                if self._state["status"]!="running" or self._state["fault_pending"] or self._state["steps"]>=INTERVALS*4:
                    raise RuntimeError("A running preview interval is required")
                self._state.update(fault_pending=True, fault_kind=kind)
                self._event("invalid_pitch_requested" if kind=="pitch" else "policy_kill_requested",
                            target=kind, physics_steps=self._state["steps"])
                self._wake.set()
                return self.snapshot()
        if kind not in ("pitch","policy"):
            raise ValueError("Individual policy controls require the two-prosthesis preview")
        return super().fault(kind)

    def _run_pair(self,session,selected):
        try:
            pins=verify_freeze()
            cfg,matrix=two_matched.config()
            direction,offset=selected["direction"],selected["offset"]
            state=starting_state(direction,offset)
            model=model_scale(authority_v2.plant())
            weight=model["weight_n"]
            identity=dict(session_id=session,arm=selected["arm"],direction=direction,offset_m_s=offset,repeat=1)
            with self._lock:
                if self._state["status"]!="starting":
                    return
                self._state.update(model=model,weight_n=weight,envelope_n=0.8*weight,manifest={
                    "roles":selected["roles"],"direction":direction,"mode":"LIVE NATIVE-QNX",
                    "production_elf_sha256":pins["guest_elf_sha256"]["regain-two-loop"],"transport":"stdio",
                    "initial_state_sha256":two_matched.digest(state),"conditioning_source":"Stage C HOST-ONLY, repeat 1",
                    "steps_per_interval":4,"requested_intervals":INTERVALS,
                    "physics_timestep_s":cfg["step_s"],"host_gate_timeout_ns":1_000_000_000,
                    "guest_watchdog_ns":250_000_000,"policy_budget_ms":50 if selected["degraded"] else None})
            peer=open_pair(session,selected["arm"],direction,weight,ROOT/"runs/studio-two",faults=True,degraded=selected["degraded"],diagnostic=True)
            wrapped=DisplayPeer(peer,self)
            with self._lock:
                if self._state["status"]!="starting":
                    peer.close()
                    return
                self._state.update(ready=True,status="running")
                self._event("native_ready",roles=selected["roles"])
            origin=None
            def inject(_peer,seq,obs):
                nonlocal origin
                with self._lock:
                    if origin is None:
                        origin=obs["sim_time_s"]
                    if self._state["status"]!="running":
                        raise GateStopped("Host stop requested")
                    kind=self._state.get("fault_kind") if self._state["fault_pending"] else None
                    if kind:
                        self._wake.clear()
                        self._state["fault_pending"]=False
                if kind=="pitch":
                    with self._lock:
                        self._event("pitch_injected", before_seq=seq, measured_pitch_rad=obs["torso_pitch_rad"],
                                    sent_pitch_rad=0.75)
                    obs["torso_pitch_rad"]=0.75
                elif kind:
                    peer.fault_policy("kill-"+kind)
                    with self._lock:
                        self._state["stopped_legs"].append(kind)
                        self._event("policy_killed",joint=kind,before_seq=seq)
            def display(e,row,plant):
                applied=e["applied"]
                packet=e["decision"] or {}
                joints=packet.get("joints",{})
                confirmed_stop = (
                    applied is None and packet.get("version")==2 and packet.get("generation")==1 and
                    packet.get("session_id")==session and packet.get("seq")==e["seq"] and
                    packet.get("host_sent_monotonic_ns")==e["observation"]["host_sent_monotonic_ns"] and
                    set(joints)=={"left_ankle","right_ankle"} and
                    all(j["status"]=="STOP" and j["reason"]==e.get("stop") for j in joints.values())
                )
                if applied is None:
                    decision = "STOP" if confirmed_stop else "HOST_STOP"
                    if not confirmed_stop:
                        joints = {}
                else:
                    degraded = any(j["status"]=="DEGRADED_APPROVED" for j in joints.values())
                    decision = "DEGRADED_APPROVED" if degraded else "APPROVED"
                after=plant.observation(session,e["seq"],time.monotonic_ns())
                sample=_sample(plant,after,origin,applied[0] if applied else None,decision,None)
                sample.update(contacts=scene_contacts(plant, after), right_command=applied[1] if applied else None,joints=joints,
                              physics_steps=e["last_step"]-e["first_step"]+1,
                              host_rtt_ms=(wrapped.approved_ns-wrapped.start_ns)/1e6 if applied else None,
                              guest_service_ms=(int(packet["decided_ns"])-int(packet["received_ns"]))/1e6 if joints else None)
                with self._lock:
                    self._requests.append(e)
                    self._state["samples"].append(sample)
                    self._state["steps"]=e["last_step"]
                    if confirmed_stop:
                        self._state["native_fault_confirmed"]=True
                if applied and e["seq"]<INTERVALS:
                    self._wake.wait(DISPLAY_PERIOD_S)
            _,result=two_matched.trial(state,None,cfg,matrix,identity,wrapped,lambda _:None,inject=inject,on_cycle=display)
            with self._lock:
                self._state["manifest"].update(result=result,channel_exit=peer.returncode)
                if self._state["status"]=="running":
                    completed=result["completed"] and peer.returncode==0
                    self._state.update(status="completed" if completed else "fault",
                                       reason=None if completed else result["termination"],ended_utc=_utc())
                    self._event("completed" if completed else "stopped",physics_steps=result["steps"])
        except Exception as e:
            with self._lock:
                if self._state["status"] in ("starting","running"):
                    reason=str(e) if self._state["ready"] else "QNX startup failed before READY. "+str(e)
                    self._state.update(status="fault",reason=reason,fault_pending=False,ended_utc=_utc())
                    self._event("session_failed",reason=reason,physics_steps=self._state["steps"])
