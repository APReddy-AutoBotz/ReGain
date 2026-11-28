# Safety boundaries and risk register

ReGain is software-only experimental simulation. It is not a medical device, not suitable for real prosthetic control, diagnosis, treatment, walking instructions, clinical decisions or human tests. Do not put it on a person. Neither QNX use nor a supervisor proves medical safety or regulatory compliance. Never claim the system prevents falls. No actual clinical limits or real actuator parameters are supplied.

## Safety design
- Independent event-driven supervisor receives validated input independently and never waits on policy; valid command does not guarantee subsequent physical state or force.
- Fail closed at host simulator: pause/stop experiment on missing, late, invalid or rejected result, supervisor/guest death or lost connection; policy failure STOP by default. Never extrapolate unapproved commands. Simulation STOP is not a real-world emergency stop. STOP is default; optional validated virtual degraded mode below.
- Explicit reset; reject stale session/seq, nonfinite values, malformed frames, unsupported state, and invalid profile/config.
- Never control the biological side, connect real actuators or acquire clinical data. Guard code and UI have no such option.
- Treat synthetic loads as engineering observations, not joint/tissue stress or medically safe levels.
- Local only; restrict listener to private QEMU/loopback path, no internet exposure. Do not commit licenses, credentials, proprietary images or personal information.
- Log every rejected command with reasons; test independent host pause even when guest supervisor crashes. A fallback mode is a simulation outcome, not an assurance of safe physical gait.

## Virtual state machine
ACTIVE: fresh valid observation and timely supervisor approval. On policy hang/crash/invalid proposal, STOP by default. Optional DEGRADED only for declared eligible policy fault with trustworthy fresh state and separately validated T18 virtual passive-damping policy, enabled before run and independently approved for every command. Damping is not inherently stabilizing. Report adverse outcomes; no stale commands or automatic return to ACTIVE. STOPPED: unreliable input, absent/late approval, supervisor/guest/transport failure or invalid degraded conditions. Host independently stops advancing. Explicit reset/new session required. This is virtual fault containment, not validated physical safety.

## Risk register
| ID | Risk | Severity | Mitigation / trigger | Owner |
|---|---|---|---|---|
| H01 | Unsafe use on physical prosthesis | Critical | No physical integration; prominent disclaimers; reject hardware feature requests | Owner + engineer |
| H02 | Misleading fall or clinical claims | High | Proxy metrics, no efficacy assertions, publish limitations and failure cases | Owner |
| H03 | Equal pressure or force treated as safety | High | Phase-aware model constraints; force != pressure; review wording | Engineer |
| H04 | Invalid model or hidden support | High | G1 contact/command causality tests; disclose harness and limits; no fabricated gait | Engineer |
| H05 | Missing/stale input, invalid candidate | High | Independent gate; malformed/fault tests; explicit stop and reset | Engineer |
| H06 | Blocking IPC or missed deadline | High | Bounded timeouts; guest/host clock separation; paced stress test | Engineer |
| H07 | QNX VM/host setup fails | High | G0-A assess Nov 29, hard escalate Nov 30; supported host/VM route, actual boot evidence | Owner + engineer |
| H08 | Inadequate baseline or cherry-picked trial | High | Matched seeds/model, freeze configs, report every run and abort | Engineer |
| H09 | Deadline slip due to 3D walking/UI | High | Single transfer P0; freeze scope; stretch features deferred | Owner |
| H10 | Restricted SDK/asset redistribution | High | License inventory; ignore media; obtain SDK separately | Owner + engineer |
| H11 | Personal medical data disclosure | High | Synthetic profiles only; no founder medical history in repo or video without separate informed choice | Owner |
| H12 | Trademark or patent conflict | Medium | ReGain is working name; search before marketing; no novelty/legal claims | Owner |
| H13 | VM timing presented as hard real-time certification | High | Report actual guest/host latency, environment, misses, limits | Engineer |
| H14 | IPC priority inheritance/starvation or pulse delayed/lost | High | Effective priority, independent deadlines and host stop; native race/stress tests | Engineer |
| H15 | No meaningful virtual opposite-limb control authority | High | T15 before C tuning; timebox alternate model/DOF | Engineer |
| H16 | Lower force through fall, increased support or changed driver | High | Completion/support checks and frozen matched protocol | Engineer |
| H17 | Virtual degraded mode worsens simulated movement | High | Optional T18, STOP default, no clinical inference | Engineer |
| H18 | Parallel track divergence | High | Shared fixture, early integration and versioned changes | Engineer |

Severity is a planning classification, not a quantified medical hazard assessment. All risks OPEN until evidence is reviewed.

## Future real hardware boundary
Before any physical work, obtain a qualified biomedical/robotics team, prosthetist and clinician input; define intended use, jurisdiction and regulatory strategy; perform formal risk management, hardware safety design, bench verification, electrical/mechanical/software assessments and ethics-approved clinical evaluation where applicable. Do not infer a regulatory pathway or certification from this repository. Physical development requires a separate project, permissions and safety review.
