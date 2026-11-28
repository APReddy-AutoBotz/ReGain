# Safety boundaries and risk register

ReGain is software-only experimental simulation. It is not a medical device, not suitable for real prosthetic control, diagnosis, treatment, walking instructions, clinical decisions or human tests. Do not put it on a person. Neither QNX use nor a supervisor proves medical safety or regulatory compliance. Never claim the system prevents falls. No actual clinical limits or real actuator parameters are supplied.

## Safety design
- Separate candidate policy and independent target supervisor; supervisor evaluates its own validated input and model bounds.
- Fail closed at host simulator: pause/stop experiment on missing, late, invalid or rejected result, process death or lost connection. Never extrapolate unapproved commands. Simulation STOP is not a real-world emergency stop.
- Explicit reset; reject stale session/seq, nonfinite values, malformed frames, unsupported state, and invalid profile/config.
- Never control the biological side, connect real actuators or acquire clinical data. Guard code and UI have no such option.
- Treat synthetic loads as engineering observations, not joint/tissue stress or medically safe levels.
- Local only; restrict listener to private QEMU/loopback path, no internet exposure. Do not commit licenses, credentials, proprietary images or personal information.
- Log every rejected command with reasons; test independent host pause even when guest supervisor crashes. A fallback mode is a simulation outcome, not an assurance of safe physical gait.

## Risk register
| ID | Risk | Severity | Mitigation / trigger | Owner |
|---|---|---|---|---|
| H01 | Unsafe use on physical prosthesis | Critical | No physical integration; prominent disclaimers; reject hardware feature requests | Owner + engineer |
| H02 | Misleading fall or clinical claims | High | Proxy metrics, no efficacy assertions, publish limitations and failure cases | Owner |
| H03 | Equal pressure or force treated as safety | High | Phase-aware model constraints; force != pressure; review wording | Engineer |
| H04 | Invalid model or hidden support | High | G1 contact/command causality tests; disclose harness and limits; no fabricated gait | Engineer |
| H05 | Missing/stale input, invalid candidate | High | Independent gate; malformed/fault tests; explicit stop and reset | Engineer |
| H06 | Blocking IPC or missed deadline | High | Bounded timeouts; guest/host clock separation; paced stress test | Engineer |
| H07 | QNX VM/host setup fails | High | G0 within first two days; supported Ubuntu, actual boot evidence; escalate | Owner + engineer |
| H08 | Inadequate baseline or cherry-picked trial | High | Matched seeds/model, freeze configs, report every run and abort | Engineer |
| H09 | Deadline slip due to 3D walking/UI | High | Single transfer P0; freeze scope; stretch features deferred | Owner |
| H10 | Restricted SDK/asset redistribution | High | License inventory; ignore media; obtain SDK separately | Owner + engineer |
| H11 | Personal medical data disclosure | High | Synthetic profiles only; no founder medical history in repo or video without separate informed choice | Owner |
| H12 | Trademark or patent conflict | Medium | ReGain is working name; search before marketing; no novelty/legal claims | Owner |
| H13 | VM timing presented as hard real-time certification | High | Report actual guest/host latency, environment, misses, limits | Engineer |

Severity is a planning classification, not a quantified medical hazard assessment. All risks OPEN until evidence is reviewed.

## Future real hardware boundary
Before any physical work, obtain a qualified biomedical/robotics team, prosthetist and clinician input; define intended use, jurisdiction and regulatory strategy; perform formal risk management, hardware safety design, bench verification, electrical/mechanical/software assessments and ethics-approved clinical evaluation where applicable. Do not infer a regulatory pathway or certification from this repository. Physical development requires a separate project, permissions and safety review.
