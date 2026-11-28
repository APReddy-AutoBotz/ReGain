# System design (SDD)

## System context

```mermaid
flowchart TD
  U[Researcher / judge] --> UI[Local engineering studio]
  UI --> O[Host experiment runner]
  O --> P[MuJoCo physics and virtual human]
  P --> S[Host virtual sensor adapter]
  S -->|Versioned observation / session / sequence| B[QNX ingress / bridge]
  subgraph Q[QNX 8.0 x86_64 QEMU]
    B -->|Native IPC| C[Policy and gait state process]
    C -->|Candidate command + provenance| V[Independent supervisor process]
    V -->|Approved or rejected response| B
    V --> W[Bounded telemetry / trace]
    C --> W
  end
  B -->|Approved virtual command only| O
  O -->|Apply to prosthetic DOFs and step| P
  O --> E[Run evidence / metrics]
  W --> E
  E --> UI
```

The host physics loop is authoritative for virtual state, not candidate control. The QNX guest owns estimation, candidate policy and approval. A host watchdog independently pauses simulation on missing, stale or invalid replies. Never allow UI, logger, host comparison mode or cloud service to bypass the supervisor in QNX mode.

## Proposed repo tree (create code only as milestones demand)
- controller/core/ — C++17 portable pure state/constraints/metrics helpers and policies; no OS dependencies.
- controller/qnx/ — native process entrypoints, IPC contracts, scheduling, bounded timeout, tracing, target build.
- controller/tests/ — pure unit/property tests and fault cases.
- sim/ — MJCF/model provenance, Python physics runner, virtual sensors, biological driver.
- protocol/ — versioned wire contract and shared fixtures; no raw C struct over network.
- experiments/ — profile/scenario configs, paired run orchestration, seeds.
- studio/ — small local read-only telemetry UI; only experiment start/pause/reset.
- scripts/ — explicit build/deploy/launch, local sync and evidence generation.
- tests/integration/ — protocol, end-to-end, QNX native smoke and supervisor tests.
- evidence/ — templates and reviewed results, never SDK images or private data.

## QNX process design
Ingress/bridge receives bounded packets, validates envelope and communicates with policy via native message passing. Policy process tracks state and generates proposal only. Independent supervisor receives candidate plus necessary validated observation, validates ownership, sequence, freshness, state and bounds, and is the sole approval authority. Bridge returns only supervisor-approved result (or stop reason), never raw proposals. Use QNX MsgSend/MsgReceive/MsgReply with bounded timeouts (TimerTimeout immediately before the relevant blocking call; check installed documentation and flags). Verify permissions and effective thread priorities; no unbounded synchronous disk I/O or logging on time-sensitive paths. Use bounded queue with drop counters for diagnostics.

Experiment pacing: lockstep mode for reproducibility; separate paced wall-clock mode for real timing. Target initial budget 10 ms per control cycle, with physics substeps chosen and pinned after profiling. Measure target ingress-to-approved response and per-stage timings with guest monotonic clock; host round trip separately. Do not subtract host clock from guest clock. Record measured timer/scheduling settings and VM overhead. Kernel trace optional after target integration succeeds. Privilege denial is recorded, not silently bypassed.

## Architectural constraints
One QNX VM, one host runner, one local UI. No cloud infrastructure, database, authentication, remote device API or GPU dependency. Use Python and MuJoCo for modeling; C++17 native controller; CMake with explicit target toolchain; React/TypeScript only if useful after core gate. Pin exact dependencies, toolchain and environment in evidence manifest after successful setup. Prefer simple headless rendering and file/loopback telemetry if a web UI introduces instability.

## Alternatives
- Full OpenSim/musculoskeletal model: deferred due to calibration and deadline; revisit for research after submission.
- Native physics engine on QNX: unnecessary initial porting risk; host physics is allowed with actual target control.
- RL or generative AI for live control: excluded; explainable bounded policies are easier to validate.
- Host-only policy: permitted for tests, never as submission substitute.
- Assisted planar transfer: MVP; lateral constraints/support explicitly shown. Unassisted 3D gait requires substantially more validation.

## Build interfaces
Use documented QNX SDP environment and compiler configuration discovered in G0, not guessed target flags. Provide host build/test target and QNX build/deploy target as separate commands. A host CI build is not QNX compilation evidence. Do not package or distribute the proprietary toolchain or target image.
