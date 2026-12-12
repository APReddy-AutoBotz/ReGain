# Verification plan, acceptance and honest comparison

The procedures below define the v0.2 acceptance criteria. The [gate ledger](13-decisions-and-status.md) records executions, failures and outstanding native tests.

## Tests
| Test | Requirements | Procedure and pass condition |
|---|---|---|
| T01 | R-01 | Native QNX compile, deploy, uname, native process and IPC roundtrip including bounded timeout and host replay fixture exchange; record target and exit codes. Verify actual policy and supervisor native execution in G2 via T16/T03. |
| T02 | R-02/R-03 | Static contact sanity check incl. declared support forces and signs; tolerance selected from solver settings before trial; force responds to pose change; no scripted trace. |
| T03 | R-02/R-06 | Paired identical initial state, different valid virtual commands; next physics state differs at controlled DOF; no host policy override. |
| T04 | R-03/R-04 | Known synthetic contact sequence, both initial sides, noisy contact, unknown/invalid; estimator outputs expected states and debounce behavior. |
| T05 | R-05/R-06 | Healthy/restricted profiles, identical observations except relevant constraint or opposite-limb evidence; policy responds appropriately or declares infeasible. |
| T06 | R-07/R-10 | Run matched A/B/C policies from equal states, seed, duration, plant, actuator/supervisor bounds and biological driver; raw run matrix complete. |
| T07 | R-08 | Reject wrong version/session/seq, malformed, oversized, invalid/NaN, candidate beyond model bounds; zero unapproved physics steps; reset required. |
| T08 | R-08 | With optional degraded mode disabled, kill/hang supervisor or policy, disconnect guest, stale/late response; host pauses/terminates with reason, no continued actuation; explicit reset works. Optional degraded mode tested separately by T18. |
| T09 | R-09 | Separate paced trials with CPU load and without; guest per-stage and service latency, host RTT, missed deadlines, timeout counts, priority/privilege evidence. |
| T10 | R-10 | Same pinned environment, configuration and seed yields repeatable lockstep metrics within documented numeric tolerance; disclose nondeterminism. |
| T11 | R-11 | UI shows live run source, actual forces/commands/phase, explicit simulation badge, fault, invalid data, units, keyboard operation, export; no invented values. |
| T12 | R-12 | Clean clone reproducibility checklist, license review, target evidence and real demo footage; all instructions tested or marked untested. |
| T13 | R-13/R-14 | Optional multi-step and perturbation scenarios; record terminated runs, support use, simulated stability metrics. |
| T14 | R-15 | Optional QNX trace demonstrates scheduling/IPC behavior with actual target trace and tool/version. |
| T15 | R-17 | Predeclared bounded virtual ankle assistance sweep, matched driver/plant/support, solver-derived opposite-limb force sensitivity above declared tolerance/threshold; interpretable transfer, no misleading support/fall tradeoff. Mandatory G1 before C tuning. |
| T16 | R-18/NFR-01 | Native event-driven supervisor during policy hang/crash, cancel, disconnect/unblock, stale timer/late proposal; one logical terminal outcome, no policy wait, no unapproved step. Verify effective priorities, progress, bounded timeout and stress. |
| T17 | R-19 | Passive characterization and paired C-ablation; same C tuning except selected bilateral data, matched plant/driver/supervision; report all results. |
| T18 | R-20 | Optional degraded virtual damping mode: fresh valid observation and supervisor-approved model command only; measure outcomes/support/termination; stop on unreliable input or supervisor/guest loss; no automatic resume. Leave disabled unless validated. |
| T19 | R-21 | Optional bounded read-only resource manager; permissions, no control bypass/policy changes. |
| T20 | R-22 | One tested launch command after separately installed licensed prerequisites; healthy start, clear errors, clean stop, actual reproduction. |
| T21 | R-23 | Optional tutorial authored during competition, independently runnable, tested commands and permitted assets. |
| T22 | R-07/NFR-03 | Require all 35,200 approved command bit patterns from ten conditioning sessions and 120 scored transfers to match G3. Independently reintegrate every candidate observation and substep. Run the host regression suite. |
| T23 | R-08/NFR-01 | Reject invalid authentication, a second connection, an occupied port, oversize frames and incomplete frames. Verify the host applies zero unapproved steps. |
| T24 | R-04/R-11 | Compare every native phase against the portable policy on a restricted C session. Verify the live workbench displays the phase and its policy source. |
| T25 | R-09/R-18 | On TCP, pool three qualified 260-release sessions per condition. Priority-7 load passes if guest service p99 is at most 1 ms and at most three times the idle p99. Report equal-priority load and NFR-02 separately. [Frozen protocol](../experiments/paced-v3-protocol.md) |
| T26 | NFR-03/R-06 | After each preview stage, reproduce all 35,200 one-ankle G3 commands bit for bit on SSH and TCP, independently reintegrate all solver steps and run the full host regression. |
| T27 | R-17/R-19 | Two-ankle host-only authority sweep in both directions. Require reference completion and ten same-sign qualifying opposite-foot contrasts for each ankle in at least one movement. [Frozen rules](../experiments/authority-v2-protocol.md) |
| T28 | R-08/R-18 | On QNX, send a wrong-joint proposal, a duplicate, and a missing second proposal with degradation disabled. The pending pair must stop before either ankle advances. |
| T29 | R-08/R-18 | With degradation enabled, kill or hang each policy separately and both together. Verify a fresh latched ramp to zero within 25 cycles, continued approval for the healthy leg, global STOP on invalid observations, and denied reactivation. Compare physical outcomes with the unfaulted X2 transfer. [Matched and fault protocol](../experiments/v2-matched-protocol.md) |

## P1 verification results

The final freeze passed T22 over both SSH stdio and authenticated TCP. Each run reproduced all 35,200 approved command bit patterns and independently reintegrated 140,800 solver steps. All 71 host tests passed in the clean clone. Earlier failed and interrupted attempts are retained with their original receipts. [Clean-clone results](../evidence/p1/20261201-closeout/report.md)

T23 passed all six connection and framing cases. T09 accounted for all 1,560 scheduled TCP slots. NFR-02 failed because 26 idle releases and 253 loaded releases missed the 10 ms criterion. [TCP results and original timing comparison](../evidence/p1/20261201-tcp/report.md)

T24 matched all 260 phase values. T18 passed the seven policy-fault trials. T19 matched the restricted C cell after loss of the diagnostic manager. T14 captured the normal cycle, policy-disconnect transition and later deadline pulse on the guest. [Phase](../evidence/p1/20261201-phase/report.md) · [Degraded operation](../evidence/p1/20261201-degraded/report.md) · [Diagnostics](../evidence/p1/20261201-diagnostics/report.md) · [Kernel trace](../evidence/p1/20261201-trace/report.md)

## P1.1 verification results

T22 passed on TCP and SSH stdio. Each transport reproduced all 35,200 G3 command bit patterns and 130 final states. The host regression passed 71 tests. [T22 receipts](../evidence/p1-1/20261201-t22/report.md)

T25 passed in nine qualified sessions. With the burner below policy priority, guest-service p99 was 0.867 ms, 2.31 times the idle p99. With equal-priority load it was 4.660 ms. The 10 ms NFR-02 deadline failed for idle (779/780 on time), below-priority (774/780) and equal-priority (742/780) conditions. [Timing distributions](../evidence/p1-1/20261201-preemption/paced-01/report.md) · [Independent slot readback](../evidence/p1-1/20261201-preemption/readback.json)

The preregistered workbench soak completed 50 ordinary TCP, 50 ordinary SSH and 20 degraded TCP sessions. The latter acknowledged policy loss before cycle 41 and applied 220 fresh degraded approvals each. Sign-in recovery was exercised separately. [Soak receipts](../evidence/p1-1/20261201-soak/report.md)

## Scenario matrix (synthetic; no patient)
S01 normal capacity single transfer, start right. S02 restricted biological-side load envelope, start right. S03 reverse initial support. S04 biological capacity shift between runs (not live modification). S05 invalid/stale sensor input. S06 target IPC timeout/supervisor death. S07 CPU/logging stress. S08 optional bounded disturbance. S09 optional speed change. Use at least 5 declared seeds per P0 comparison scenario where meaningful; if fully deterministic, repeat runs for reproducibility and use declared initial-condition/perturbation variation, not artificial noise. Freeze trial count and parameter grid before comparative evaluation.

## Metrics and interpretation
- Primary candidate: peak opposite-limb resultant GRF in declared transfer window, normal GRF if vector extraction not valid. Freeze after G1 and before final comparison, both forces if valid; predeclare threshold/window/sample plan/tolerance/material degradation. Do not interpret reduced force from falling, incomplete trial or increased external support as success. See docs/experiment-protocol.md.
- Fault timings: define guest detection from guest-observed fault, host pause from host-observed fault; no cross-clock subtraction. Report observed p50/p95/p99/max, misses/sample count, trace overhead, not mathematical WCET or sub-ms guarantee. Trace probe G0-A, capture G3 if supported.
- Load envelope violation: duration and integral of positive excess of simulated biological-side external normal force above synthetic envelope; peak excess in N. Specify sampling and denominator; not internal bone loading.
- Transfer completion: reaches a declared target phase and stable model state within experiment horizon. Count success/abort/failure separately, report all trials including early termination; no survivorship bias.
- Stability proxy: torso pitch/rate excursion, COM/support-region proxy when applicable, documented support forces, virtual fall/termination condition. Not clinical balance, lateral stability or fall risk.
- Gait coordination: transition timing error relative to declared reference, valid contacts, time in transfer; no 50/50 force objective.
- Virtual control: saturation, rejected candidates, applied-control changes, any constraint infeasibility.
- Timing: guest compute/service p50/p95/p99/max, host RTT separately; cycle deadline misses divided by attempted cycles; log timeouts and dropped telemetry. If few samples, report sample count and raw maxima. Initial experimental period 10 ms; adjust only with decision log and retest, never after seeing results to make numbers look better.

## Acceptance policy
P0 functional success: all mandatory guard and causality tests pass; genuine QNX closed loop; reproducible experiments, no silent fallback. Research success: credible matched comparisons including C-ablation improve the frozen primary proxy (normally transition-window opposite-limb GRF, supplemented by load-envelope and transfer outcomes) without material degradation on other reported metrics under the declared protocol. Establish what constitutes material degradation before evaluation after G1, using baseline variability; if no improvement, report it, do not invent targets. Publish actual confidence/variability or ranges and individual runs; no patient generalization.

## Evidence structure
Each run: run manifest (git SHA, model/profile hash, mode, seed, hardware/OS/tool versions, scenario, controller, timing budget, support/constraints), raw telemetry, stdout/stderr, result JSON, metrics summary, test ID and reviewer. Publish only reviewed, synthetic artifacts. Preserve both successful and failed evidence. Use evidence/README.md templates. Record host-only tests clearly. Test status PASS/FAIL/BLOCKED/NOT RUN; all start NOT RUN.

The two-prosthesis preview completed T26 on both transports after every stage. Its clean checkout passed 79 host tests and three browser-driven native transfers. T27 reached GO. T28 and T29 passed. All 40 host and native X2 comparisons failed their combined mechanical criterion. [Clean-clone results](../evidence/v2/20261201-stage-e/report.md) · [Native fault results](../evidence/v2/20261201-stage-d/report.md)

## Submission replay verification

| Test | Acceptance condition | Result |
| --- | --- | --- |
| T30 | Compare the four presets with native frame and physics files at each cycle. Check initial states, full-window peaks, fault cycles, and the observed portion of an early STOP. | PASS |
| T31 | Apply the same checks to the embedded dataset. Open the standalone page offline, operate the scrubber with the keyboard, inspect the mobile and print layouts, and compare independent builds byte for byte. | PASS |

[Replay results and reproduction](../evidence/sprint/20261203-replay/report.md) · [Host-only interrupted-transfer decision](../evidence/sprint/20261203-interrupt/report.md)

## Final sprint acceptance

| Test | Procedure and acceptance | Sprint result |
| --- | --- | --- |
| T26 | On each transport, repeat the original native one-ankle commands and independently reintegrate the observations, solver steps and final states. | PASS on [SSH](../evidence/final/20261204-diagnostics/t26-stdio/equivalence.json) and [TCP](../evidence/final/20261204-diagnostics/t26-tcp/equivalence.json). |
| T30–T31 | Compare original native metrics and cycle data with the generated and embedded page, reproduce the page on two hosts and use it offline. | PASS. [Build and host tests](../evidence/final/20261204-regression/report.md) · [Offline browser receipt](../evidence/final/20261204-replay/offline-results.json) |
| T32 | For 50 frames per preset, compare rendered segment endpoints in the sagittal plane against MuJoCo body geometry within 1 mm. Read back each rendered arrow’s origin and world force vector. | PASS across all four presets. [Geometry and screenshots](../evidence/final/20261204-visual/report.md) |
| T33 | Restore the retained initial integration state in MuJoCo 3.3.7 and apply each native-approved pair. Require exact agreement for every observation before accepting the pose sequence. | PASS across five distinct trajectories. [Reconstruction receipt](../evidence/final/20261204-poses/report.md) |
| T34 | Read a fresh snapshot on QNX, kill its supervisor and read the same device after 500 ms. Require `STALE` with the measured guest age. | PASS on the paired reader. Both ankles were ACTIVE at cycle 8. After supervisor loss the device reported STALE and an age of 1,614,849,578 ns for each ankle. [Guest readback](../evidence/final/20261204-diagnostics/t34-pair/results.json) |

The public browser gate covers deep links, keyboard use, the 390 px layout, replay with WebGL disabled and a 1280 × 720 playback check with a floor of 30 fps. The visual review uses the live workbench and images of the recorded fault in both camera presets. [Front door](../evidence/final/20261204-front-door/report.md) · [Visual measurements](../evidence/final/20261204-visual/report.md)

## Visual polish acceptance

T35 checks all four recorded comparisons at cycles 1, 41 and 260 from the fixed Three-quarter and Feet close-up cameras. Each camera ray must reach the displayed arrow or ankle ring in its actual rendering pass. Each foot tag must be within the viewport and clear of the other labels. Separate scene rays check the rail and frame geometry along both thighs, shins and feet. The acceptance set includes a screenshot of every combination. [24 camera observations](../evidence/final/20261204-polish/visual/t35-visibility.json) · [Owner screenshot index](../evidence/final/20261204-polish/report.md)

T26 passed on SSH and TCP. T30–T33 passed against the existing native data. T34's original guest receipt and log passed the source-integrity check. T35 passed on all 24 views, and both tested interactive runs reproduced the browser worker's forces and joint status. [Native receipts](../evidence/final/20261204-polish/native/report.md) · [Replay and interactive verification](../evidence/final/20261204-polish/regression/report.md)

## Last presentation pass

The extended T35 gate checks all four recordings at cycles 1, 41 and 260 in the default 45° Three-quarter, Feet close-up and transverse Side cameras. For each ankle, the test compares the rendered ring material, tag bar and state word against the recorded decision. It also checks the common arrow fill and outline, the full marker contours and the rails along the legs and feet. The four comparisons contain approval and degradation. A separately retained cycle 41 STOP decision checks the red cue and “Stopped” on both ankles, with matching contact vectors. [36 camera cases](../evidence/final/20261204-last-polish/visual/t35-visibility.json) · [STOP readback and pose fidelity](../evidence/final/20261204-last-polish/visual/browser-results.json)

For the WebGL-disabled path, the checker opens the landing page, comparison and disconnected replay file, verifies the cycle 41 poster, plays the labeled VP9 clip and scrubs the planar ankle view. The build checks source and media hashes. Two clean headless renders are decoded by FFmpeg and compared frame by frame. [Media acceptance](../evidence/final/20261204-last-polish/media/README.md) · [Browser receipt](../evidence/final/20261204-last-polish/media/browser.json)

## Least-privilege trial (not adopted)

In the one-ankle child and both paired policy children, QNX reported all 86 named abilities and the default for unnamed abilities denied and locked in both the root and non-root domains. Each child retained UID 1000. In T36, fork, pathname attachment, physical-memory mapping and a FIFO raise from 8 to 64 each returned `−1 / EPERM`. Opening `/dev/regain/status` for writing returned `−1 / EROFS` from the read-only device. All three children raised themselves from 8 to 9 successfully. T36 failed as written. [Draft PR #28](https://github.com/APReddy-AutoBotz/ReGain/pull/28) · [NOT-ADOPTED.md at ed08517](https://github.com/APReddy-AutoBotz/ReGain/blob/ed08517918606376ee547ddbde7d4814cfe99190/evidence/least-privilege/20261205-t36/NOT-ADOPTED.md)

T36 incorrectly treated every priority increase as privileged. QNX permits a thread to select priorities 1–63 by default. Denying `PROCMGR_AID_PRIORITY` blocks an explicit raise into the privileged range. We found no documented child-only ceiling at 8. The `procnto -P` threshold is system-wide, and QNX clamps values below 10 to 10, leaving 9 unprivileged even at the lowest threshold. [QNX priority range](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.prog/topic/overview_Priority_range.html) · [Abilities reference](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.security.system/topic/manual/abilities_reference.html) · [Kernel option](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/p/procnto.html) · [Process resource limits](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/s/setrlimit.html)

**Conclusion (b).** During a normal frozen paired run, the supervisor ran at FIFO 10, ingress at 9 and each ankle policy at 8. All four runmasks were `0x0000000f` (CPUs 0–3). Either policy can request the same or a higher priority than either trusted process. [Frozen workbench readback](../evidence/least-privilege/20261205-priority-readback/report.md)

In the December 5 priority-fix trial, the frozen supervisor, ingress and all three policy processes ran with real and effective UID 1000. Each had `PROCMGR_AID_PRIORITY` denied in its non-root domain. The paired candidate supervisor requested FIFO 65 at startup and received `EPERM`. The workbench never reached READY, and the fix was not adopted. [PR #30](https://github.com/APReddy-AutoBotz/ReGain/pull/30) · [NOT-ADOPTED.md at 0d8a10a](https://github.com/APReddy-AutoBotz/ReGain/blob/0d8a10a6cdd6e3ab49fc75eb538bf9455a5c1d5a/evidence/priority-fix/20261205/NOT-ADOPTED.md)

The planned fix is to run the supervisor and ingress in the privileged range by granting `PROCMGR_AID_PRIORITY` to those processes alone. Use a QNX security policy or a root launcher that grants the ability and then drops to UID 1000. Then run the revised T36 and T37 and the full adoption suite, including T26 on SSH and TCP, the paired SSH workbench block and paced timing with descendant pinning.
