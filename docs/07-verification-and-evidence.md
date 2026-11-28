# Verification plan, acceptance and honest comparison

No test has run yet. P0 gates are release conditions, not assertions of actual results.

## Tests
| Test | Requirements | Procedure and pass condition |
|---|---|---|
| T01 | R-01 | Native QNX compile, deploy, uname, native process and IPC roundtrip; record target and exit codes. |
| T02 | R-02/R-03 | Static contact sanity check incl. declared support forces and signs; tolerance selected from solver settings before trial; force responds to pose change; no scripted trace. |
| T03 | R-02/R-06 | Paired identical initial state, different valid virtual commands; next physics state differs at controlled DOF; no host policy override. |
| T04 | R-03/R-04 | Known synthetic contact sequence, both initial sides, noisy contact, unknown/invalid; estimator outputs expected states and debounce behavior. |
| T05 | R-05/R-06 | Healthy/restricted profiles, identical observations except relevant constraint or opposite-limb evidence; policy responds appropriately or declares infeasible. |
| T06 | R-07/R-10 | Run matched A/B/C policies from equal states, seed, duration, plant, actuator/supervisor bounds and biological driver; raw run matrix complete. |
| T07 | R-08 | Reject wrong version/session/seq, malformed, oversized, invalid/NaN, candidate beyond model bounds; zero unapproved physics steps; reset required. |
| T08 | R-08 | Kill/hang supervisor or policy, disconnect guest, stale/late response; host pauses/terminates with reason, no continued actuation; explicit reset works. |
| T09 | R-09 | Separate paced trials with CPU load and without; guest per-stage and service latency, host RTT, missed deadlines, timeout counts, priority/privilege evidence. |
| T10 | R-10 | Same pinned environment, configuration and seed yields repeatable lockstep metrics within documented numeric tolerance; disclose nondeterminism. |
| T11 | R-11 | UI shows live run source, actual forces/commands/phase, explicit simulation badge, fault, invalid data, units, keyboard operation, export; no invented values. |
| T12 | R-12 | Clean clone reproducibility checklist, license review, target evidence and real demo footage; all instructions tested or marked untested. |
| T13 | R-13/R-14 | Optional multi-step and perturbation scenarios; record terminated runs, support use, simulated stability metrics. |
| T14 | R-15 | Optional QNX trace demonstrates scheduling/IPC behavior with actual target trace and tool/version. |

## Scenario matrix (synthetic; no patient)
S01 normal capacity single transfer, start right. S02 restricted biological-side load envelope, start right. S03 reverse initial support. S04 biological capacity shift between runs (not live modification). S05 invalid/stale sensor input. S06 target IPC timeout/supervisor death. S07 CPU/logging stress. S08 optional bounded disturbance. S09 optional speed change. Use at least 5 declared seeds per P0 comparison scenario where meaningful; if fully deterministic, repeat runs for reproducibility and use declared initial-condition/perturbation variation, not artificial noise. Freeze trial count and parameter grid before comparative evaluation.

## Metrics and interpretation
- Load envelope violation: duration and integral of positive excess of simulated biological-side external normal force above synthetic envelope; peak excess in N. Specify sampling and denominator; not internal bone loading.
- Transfer completion: reaches a declared target phase and stable model state within experiment horizon. Count success/abort/failure separately, report all trials including early termination; no survivorship bias.
- Stability proxy: torso pitch/rate excursion, COM/support-region proxy when applicable, documented support forces, virtual fall/termination condition. Not clinical balance, lateral stability or fall risk.
- Gait coordination: transition timing error relative to declared reference, valid contacts, time in transfer; no 50/50 force objective.
- Virtual control: saturation, rejected candidates, applied-control changes, any constraint infeasibility.
- Timing: guest compute/service p50/p95/p99/max, host RTT separately; cycle deadline misses divided by attempted cycles; log timeouts and dropped telemetry. If few samples, report sample count and raw maxima. Initial experimental period 10 ms; adjust only with decision log and retest, never after seeing results to make numbers look better.

## Acceptance policy
P0 functional success: all mandatory guard and causality tests pass; genuine QNX closed loop; reproducible experiments, no silent fallback. Research success: a credible matched comparison shows improvement on at least one predeclared primary proxy (load-limit violation duration/integral or transfer completion) without material degradation on other reported metrics under the declared protocol. Establish what constitutes material degradation before evaluation after G1, using baseline variability; if no improvement, report it, do not invent targets. Publish actual confidence/variability or ranges and individual runs; no patient generalization.

## Evidence structure
Each run: run manifest (git SHA, model/profile hash, mode, seed, hardware/OS/tool versions, scenario, controller, timing budget, support/constraints), raw telemetry, stdout/stderr, result JSON, metrics summary, test ID and reviewer. Publish only reviewed, synthetic artifacts. Preserve both successful and failed evidence. Use evidence/README.md templates. Record host-only tests clearly. Test status PASS/FAIL/BLOCKED/NOT RUN; all start NOT RUN.
