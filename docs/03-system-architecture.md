# System design (SDD) v0.2

Planning design; no implemented evidence. Native QNX control and independent approval must causally affect virtual physics. No physical device interfaces.

```mermaid
flowchart TD
  UI[Research Studio] --> O[Host runner and watchdog]
  O --> P[MuJoCo plant and fixed biological driver]
  P --> S[Virtual sensors]
  S --> B[QNX ingress and transport]
  subgraph Q[QNX 8.0 virtual target]
    B -->|Independent observation and registration| V[Event-driven supervisor server]
    B -->|Separate bounded dispatch| W[Dispatch worker]
    W --> C[Policy process]
    C -->|Candidate with session and sequence| V
    T[Independent timer and pulses] --> V
    V -->|Approved response or stop| B
    V -.-> D[Bounded diagnostics and trace]
    C -.-> D
  end
  B --> O
  O --> E[Actual run evidence]
  D --> E
  E --> UI
```

## Ownership and concurrency
Host is authoritative for virtual state. It independently validates supervisor-approved response, pauses on absent/invalid/stale/late/rejected response; no UI, logger or host mock can bypass approval in QNX mode. Only pre-run configuration.
Ingress validates observation and registers pending request at supervisor independently of policy. Separate bounded dispatch worker delivers observation to policy; registration must precede dispatch, with explicit acknowledgment or tested handoff. Do not use same blocked request thread to dispatch after registering.
Supervisor owns pending receive ID, immutable observation/profile/model, generation and deadline. Event-driven receiving server may retain bridge reply ID while processing proposals/pulses. Never synchronously call policy, wait for policy locks or do synchronous disk/UI work. Policy sends separate proposal. Validate authorized sender, matching session/sequence/generation, freshness, model bounds, state and deadline. Exactly one logical terminal outcome, not guaranteed delivery; handle failed reply, canceled sender, disconnect/unblock, receive ID lifetime, duplicate/late proposal, stale timer and reset. Bounded pending state; one in-flight host request.
Independent timer/pulse deadline path; recheck monotonic time even if pulse delayed or enqueue fails. Use QNX MsgSend/MsgReceive/MsgReply, documented TimerTimeout blocking states and timer events; no guarantee of arbitrary computation termination. Host watchdog stops even if target dies.
Explicit relative priorities: supervisor/watchdog critical, ingress/dispatch/policy appropriately bounded, diagnostics low. Verify actual SCHED_FIFO permissions, effective priorities and IPC inheritance/server boosting. Evaluate _NTO_CHF_FIXED_PRIORITY where justified; test starvation, inversion, bounded progress and stress. No sub-ms or hard-real-time guarantees in VM.
Optional DEGRADED only for eligible policy fault with fresh observations and separate validated bounded virtual damping mode. Supervisor approves every new virtual command; latched until reset. Invalid input, supervisor/guest failure or missing approval => STOP; no claim of physical safe recovery.

## Interfaces and timing
Shared v1 fixtures before parallel work. Bounded typed native IPC (size/version, validation, no pointers); length-prefixed bounded host JSON, change only if measured bottleneck. Separate lockstep physics and paced timing, initial 100 Hz/10ms experimental budget confirmed after profiling. Guest monotonic times for target processing and fault detection; host clock for RTT/pause; never subtract across domains. Report observed p50/p95/p99/max, misses, sample count and limitations, not WCET. Bounded asynchronous telemetry and drop counters. G0 trace feasibility, G3 capture if supported; permissions/overhead. Read-only /dev/regain optional P1, no policy change/approval bypass. Boot customization P2, tested startup P0.

## Layout
controller/core/ portable C++17 policies/guards; controller/qnx/ native bridge, dispatch, policy, supervisor and build; controller/tests/ unit/property tests; protocol/ schema and fixtures; sim/ Python/MuJoCo plant/sensors/driver and license provenance; experiments/ authority sweep and paired runs; studio/ local workbench; scripts/ launch/build/deploy; tests/integration/ actual target and causal loop. Separate host builds from target, verified CMake/toolchain, pinned Python/MuJoCo; minimal UI after core. No database/auth/cloud/RL or paid tools.
Existing planar walker preferred; supported transfer P0, single step P1, continuous walking stretch. Portable core/plant boundary aids future research but new dynamics or ARM require adaptation/revalidation. No physical/clinical development in scope.
