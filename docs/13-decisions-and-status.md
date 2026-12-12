# Decisions and execution status

Active baseline v0.2, 2026-11-28 IST. The baseline incorporates two independent reviews and the owner's adjudicated decisions. [Review disposition](15-review-disposition.md)

| Decision | Status | Rationale / revisit trigger |
|---|---|---|
| D01 ReGain working name | Retained | No legal/trademark clearance |
| D02 Robotics & Medical + QNX-specific bonus | Retained | One overall + one bonus; $13,500 cash ceiling |
| D03 Simulation only | Fixed | No human, physical or clinical use |
| D04 Native QNX controller + host MuJoCo | Retained | Genuine causal feedback required |
| D05 Prefer x86_64 QEMU, documented alternate VM | WSL2 route selected for first guest | The stock QSTI booted to login under KVM. A diskless TCG machine also ran. |
| D06 Left virtual powered ankle / planar model | Verified for the G1 maneuver | Pinned Walker with horizontal support and free root pitch passed T15. Other movements and profiles need evidence. |
| D07 Supported transfer P0; single step P1 | Revised | Authority before tuning, continuous walking stretch |
| D08 Local/mirroring/C + passive/C-ablation | Revised | Isolate contribution, freeze matched protocol |
| D09 100 Hz/10 ms experimental period | Measured on the G3 setup | The fixed 10 ms trial missed scheduled completions with and without added CPU load. [Paced results](../evidence/g3/20261129-native/paced/report.md) |
| D10 MIT original materials | Retained | Third-party terms unchanged |
| D11 Documentation main; focused engineering branches | Revised | Parallel worktrees optional, gate reviews instead of PR per minor task; main merge needs owner authorization |
| D12 Zero incremental budget | Retained | Owner approves cost/system changes |
| D13 Parallel G0-A/G0-B, early causal bridge | Adopted | Independent tasks, hard escalation Nov 30 |
| D14 Event-driven supervisor never waits on policy | Adopted | Independent observation, timer/pulses, cancellation and actual priority tests |
| D15 Virtual degraded mode | Conditional P1 | Separately validate T18, STOP default |
| D16 Trace early, diagnostics later | Adopted | G0 probe, G3 evidence, read-only resource manager optional; boot P2 |
| D17 Product-first workbench/demo | Adopted | Actual comparison, one launch, product first 15s |
| D18 Authority and frozen measures | Adopted | T15 before C tuning, resultant vs normal force |
| D19 No unsupported guarantees/clinical/novelty claims | Retained | Actual outcomes, no prize odds |

## Gate status
| Gate | Status | Evidence / blocker |
|---|---|---|
| G0-A | PASS · native QNX 8.0.0 | Guest hello, cross-process IPC, three bounded timeouts, verified host fixture and effective priorities ran on the licensed QEMU target. The normal-user trace attempt returned EPERM. [Native checkpoint](../evidence/g0-a/20261129-native/checkpoint.md) |
| G0-B | Owner accepted · PASS (HOST-ONLY) | Pinned Walker assets, solver force sign and balance, repeatable supported stance and paired one-step response. [Raw result](../evidence/g0-b/20261128-stand-01/result.json) |
| G1 | Owner accepted · PASS (HOST-ONLY, free pitch) | All 40 transfers completed. Higher left-ankle input increased peak right-foot resultant by 30.888–30.900 N across the five initial velocity variations. The original pitch-supported configuration failed its support guard. [Both protocols and results](experiment-protocol.md) |
| G2 | PASS · native QNX and MuJoCo | T03, T04, T05, T07, T08 and T16 passed. The 48-trial scheduling matrix included 24 loaded runs. Eight native race cases passed twice. Process-loss and refusal tests counted zero unapproved physics steps. [Gate report and raw results](../evidence/g2/20261129-close/report.md) |
| G3 | Native comparison and T09 measurement complete · 100 Hz target FAIL | All 120 matched transfers completed and repeated. The frozen composite criterion failed for C versus A and C-ablation in both profiles. On-time completion was 724/780 idle and 525/780 loaded. [G3 results](../evidence/g3/20261129-native/report.md) |
| G4 | PASS | [Native workbench and launch](../evidence/g4/20261129-workbench/report.md) |
| G5 | PASS for engineering reproduction | [Clean-clone launch and independent G3 readback](../evidence/g5/20261129-release/report.md) |
| P1 | Merged in PR #7 at `e5cf0f9`. Final freeze verified on both transports. NFR-02 FAIL. | [Clean-clone verification and T22](../evidence/p1/20261201-closeout/report.md), [TCP timing](../evidence/p1/20261201-tcp/report.md), [phase](../evidence/p1/20261201-phase/report.md), [degraded transfers](../evidence/p1/20261201-degraded/report.md), [diagnostics](../evidence/p1/20261201-diagnostics/report.md) and [kernel trace](../evidence/p1/20261201-trace/report.md) |
| P1.1 | Merged in PR #8 at `f254f57`. T22 and T25 PASS. NFR-02 FAIL in all three conditions. Soak 120/120. | [Full native equivalence](../evidence/p1-1/20261201-t22/report.md) · [Host profile](../evidence/p1-1/20261201-host-physics/report.md) · [Nine-session timing study](../evidence/p1-1/20261201-preemption/paced-01/report.md) · [Soak outcomes](../evidence/p1-1/20261201-soak/report.md) |
| Two-prosthesis preview | T26 PASS on both transports after every stage. T27 GO. T28 and T29 PASS. Combined mechanical criterion FAIL for all 40 contrasts. | [Clean checkout and workbench](../evidence/v2/20261201-stage-e/report.md) · [Mechanical authority](../evidence/v2/20261201-stage-b/report.md) · [Native matched and fault results](../evidence/v2/20261201-stage-d/report.md) |
| G6 | NOT RUN | Submission not made |

The G3 matrix, the original SSH and TCP timing studies, and the P1.1 priority comparison are available for review. The P1 TCP run reduced median round-trip time and reproduced all frozen G3 command bits. NFR-02 failed under both idle and loaded conditions. T14 captured the policy-loss transition, native IPC and deadline pulse. [TCP comparison](../evidence/p1/20261201-tcp/matched-02/equivalence.json) · [QNX kernel trace](../evidence/p1/20261201-trace/report.md)

## November 28 engineering checkpoint

On `codex/g0-feasibility`, the initial clean checkout at `839b891` fast-forwarded to approved baseline `f8cc82e2675de215f509c223e939e8f61b2d6bf5` with `git pull --ff-only origin main` (exit 0). Commit `9ac5411` freezes the v1 observation fields, units, 16 KiB bound and golden fixture. Seven portable test methods exercise malformed frames, numeric ranges, identity/sequence matching and exact preservation of the host clock token. Integrated T07 remains open. [Protocol](05-interface-contract.md) · [Test output](../evidence/g0-a/observation-tests.txt)

The owner approved MuJoCo 3.3.7 and its dependencies in the repository-local Windows Python 3.12.9 environment. Commit `41a0623` records the upstream Walker files and the G0-B thresholds before solver trials. Unit checks verify control ownership, force frame/sign under shear, wire encoding of measured observations, and asset digests. The paired physics probe began in identical MuJoCo integration states. [Model and reproducibility details](model-provenance.md)

Native setup is on the critical path for December 5. The owner handles QNX registration, license deployment and SDP installation. Check feasibility November 29 and escalate by November 30 if a supported target remains unavailable. [Routes and native test queue](qnx8-api-ref.md)

On `codex/g1-control-authority`, the `715049d` preregistration fixed the 0.4–1.2 s measurement window, 5.60 N minimum effect for this model, five initial velocity variations, deterministic repeats and support limits. The original T15 command exited 1. All 40 transfers completed, but the lower-load input required more external pitch support. The single alternate froze free root pitch at `ad46f26` with the same thresholds. It exited 0 and all 40 transfers completed. At zero initial velocity offset, the −0.3 input produced a 250.07 N peak right-foot resultant and the +0.5 input produced 280.97 N. Applied vertical support and pitch moment were zero throughout the alternate. R-17/T15 passes for this specific plant and maneuver. A/B/C, ablation and native supervision remain NOT RUN. [Original failure](../evidence/g1/20261128-ankle-v1/report.md) · [Alternate result](../evidence/g1/20261128-free-pitch/report.md)
### Continuation checkpoint · November 28 IST

The owner accepted G0-B and G1 for their documented host scope and confirmed license deployment. Software Center installed the SDP 8.0 baseline and the QEMU image. The SDK cross-compiled hello, IPC smoke and replay. Ubuntu QEMU and normal-user KVM access are working. Native T01 and T03 evidence remains on the November 30 critical path. The target installation and verification sequence is in the [QNX worksheet](qnx8-api-ref.md).

The host study crossed six arms, two configured normal-force envelopes, five initial velocity offsets and two repeats. The biological driver, mechanics, external support and initial state were matched. The restricted-envelope C runs improved opposite-foot peak, excess integral and duration relative to A, with greater horizontal support and command variation. A clean checkout at `4d3c2eb` reproduced all primary results and physics samples exactly. The full Windows suite ran 46 tests (exit 0). Five additional Ubuntu test suites exercised the guest observation reader (exit 0). The experimental limits and failed prespecified comparisons are in the [host study](../evidence/g2/runner/20261128-matched-v1/report.md).

PR #1 ends at `291c66a` (five commits after `f8cc82e`). PR #2 includes that history and ends at `c332522` (four further commits). Each was ready for owner review with no reported merge conflict. The independent PR1 suite ran 11 tests and PR2 ran 14 (exit 0 for each). Merge #1 preserving commit ancestry, then refresh and review #2 against main. The G2 branch descends from #2. Owner merge authorization remains pending.

### November 29 workspace move

The canonical Windows checkout and project Python environment are now on F:. The old workspace folder was in use, so 11 directory junctions and six file links point to the F: copies. A small standard Git pointer file on D: selects the F: repository. Git reports `F:/ReGain` from either Windows path and `/mnt/f/ReGain` from Ubuntu. Open `F:\ReGain` for future work. Both Git ref sets and staged entries agreed at `06a8e6c`. All 9,990 source files had F: counterparts before cleanup. MuJoCo 3.3.7, NumPy 2.5.5 and pip 24.3.1 loaded from the relocated Python environment.

The QNX SDK, QEMU and guest overlays reside in the Ubuntu virtual disk on F:. QEMU switched its active overlay and backing file while the guest remained running. Both copies of the 50,826,834,432-byte logical base disk matched the extracted image SHA-256 `12530f3117efc07701bde2b8d864b22b93bc330f418692b896c8c8dc64f06e3d`. Only the F: overlay and F: raw disk remained open in QEMU. The detached historical overlay also resolves to the verified F: image. The downloaded installer was moved to the ignored private folder and verified by SHA-256. Removing the verified D: duplicate reclaimed 5,505,687,552 bytes. Immediately afterward D: had 41.23 GiB free and F: had 734.68 GiB free.


### November 29 native feasibility and causal feedback

G0-A passed on the regular guest account. The SDK built and the guest verified the five x86_64 executables. Native request/reply produced 43. The guest measured 250.616–251.137 ms for the three 250 ms blocked-operation cases. Host replay returned the exact frozen fixture digest characteristics, sequence and clock token twice. The authenticated shell stayed available through a temporary loopback SSH connection while the serial console was recovered. The normal-user tracing attempt returned exit 255; no trace was captured. [Guest results](../evidence/g0-a/20261129-native/checkpoint.md)

T03 passed on two independent pairs. The native supervisor approved −0.02 for local active control and zero for passive. After one 10 ms simulated interval, the virtual ankle velocities differed by 0.0043901931 rad/s. The one-interval C and C-ablation comparison approved zero on both arms. In the supervisor fixture, six approval and fault cases passed twice. The original default-priority assertion failed twice. The revised probe passed both inherited and fixed-priority trials on target. [Paired physics](../evidence/g2/20261129-native-ssh-t03-qpc/result.json) · [One-interval C comparison](../evidence/g2/20261129-native-ssh-c-mask-qpc/result.json) · [Fault evidence](../evidence/g2/guard/native-20261129.md)

A sustained native C and C-ablation pair completed 120 approved cycles per arm. The commands first diverged on cycle 11, followed by a −2.262 N difference in the next sampled right-foot resultant (C minus ablation). A separate native process-loss test stopped two host requests before any physics advance. The first sustained attempt used an incorrect driver substep index and remains recorded alongside the correction. The full six-arm comparative study and loaded scheduling trials remain open for native execution. [Sustained native pair](../evidence/g2/20261129-native-ssh-feedback-02/result.json) · [Host STOP](../evidence/g2/guard/native-session-loss-20261129.json)

### November 29 G2 gate review

The licensed QNX guest passed the frozen scheduling and fault suites. Production FIFO priorities read back as 10/9/8 for supervisor, ingress and dispatch, and policy respectively. A fresh run through the default guest executable again produced a 0.0043901931 rad/s difference in next ankle velocity after four real MuJoCo steps per arm. Historical failed trials remain in the evidence. G3 still requires the matched native evaluation and paced timing. [G2 checkpoint](../evidence/g2/20261129-close/report.md)

### November 29 G3 native results

The G3 protocol froze the mechanical comparison and paced deadline rules before evaluation. The signed-in QNX guest returned all 35,200 matched-study approvals. Both the independent metric audit and offline reintegration passed. The measured 100 Hz schedule missed deadlines with and without added CPU load. The frozen hypothesis failed against local active control and the bilateral ablation in both envelopes. [Protocol](../experiments/g3-protocol.md) · [Native evidence and reproducible commands](../evidence/g3/20261129-native/report.md)

### November 29 G4 workbench

T11 and T20 passed on the prepared installation. The live workbench completed a fresh native C transfer with 260 approved commands and 1,040 solver steps. A synthetic invalid observation caused the independent supervisor to return STOP and left physics at its last authorized step. The recorded comparison reproduced the G3 measurements and timing shortfalls. The next gate is G5 clean reproduction and release review. [G4 results](../evidence/g4/20261129-workbench/report.md)

### November 29 G5 clean-clone release review

T12 passed on a fresh Windows checkout using the existing licensed SDK and guest. The production and paced QNX rebuilds matched their frozen digests. A native C transfer completed 1,040 simulation steps and a separate invalid observation stopped physics at step 24. The original G3 audit outputs reproduced byte for byte, including the failed comparisons and missed 10 ms deadlines. The clean launcher lifecycle and all 67 host regression tests passed. G6 owner review, public video and submission remain open. [G5 review and footage](../evidence/g5/20261129-release/report.md)

### December 1 two-prosthesis preview

T27 reached GO on the first free-pitch plant. Both reference movements completed. Each ankle qualified for a load adjustment in one movement, while the reverse cell failed on support. X2 used the qualified sign and zero adjustment in the failed cells. All 80 host and all 80 native transfers completed. Every X2 comparison against L2 and X2-ablation failed the combined criterion because RMS horizontal support increased. The one-prosthesis workbench remains the default. [Preview study](19-two-prosthesis-preview.md) · [Prospective authority gate](../evidence/v2/20261201-stage-b/report.md)

T28 and T29 passed with distinct QNX policy processes. The invalid, duplicate and incomplete pairs applied zero unapproved steps. Each isolated leg latched, ramped to zero and held, while a healthy leg kept its policy authority. The fault/loss replay reproduced 17,360 solver steps across 30 runs. [Native verification](../evidence/v2/20261201-stage-d/report.md)

### December 3 submission sprint

The engineering release candidate is the PR #9 merge commit `2b929910f77bd0351a27d281cc94f5b017d23eeb`. The local annotated tag is `hackathon-2026-rc1`. The owner controls tag publication and the final judged revision at code freeze. The replay, submission text and shot list live on the review branch `codex/submission-sprint` until the owner merges it.

| Gate | Outcome | Evidence |
| --- | --- | --- |
| Recorded workbench and standalone page | T30 and T31 PASS. Four presets share the same initial state, 83 host tests passed, and the replay worked offline. | [Acceptance report](../evidence/sprint/20261203-replay/report.md) |
| Paired QNX status device and trace | The owner armed the console. Independent device reads showed both policies active at cycle 35, then the left side degraded and the right side active at cycles 41 and 65. A four-second kernel capture was retrieved. | [Native console evidence](../evidence/sprint/20261203-pair-console/report.md) |
| Interrupted-transfer probe | NO-GO. Every trial completed, 40 of 60 settled, and the late cue gave zero right-foot contrast. The additional native scenario is closed. | [Prospective protocol](../experiments/interrupt-probe-protocol.md) · [Measurements](../evidence/sprint/20261203-interrupt/report.md) |
| Release materials | Devpost copy and a 2:48 recording script are ready for review. Repository settings were verified in GitHub Actions publishing mode. Deployment follows merge into main. | [Devpost draft](21-devpost-submission.md) · [Video shot list](22-video-shot-list.md) |

### December 4 final sprint

The public entry opens on the recorded left-policy loss and its matched right-foot peak-force comparison. The browser transfer and exploratory ankle-brake settings have separate entry points. The shared rehab lab displays the planar model with rigid attachments and illustrative sideways spacing. Recorded poses follow the retained native decisions. The existing measured scientific verdicts still apply.

| Gate | Sprint checkpoint | Evidence |
| --- | --- | --- |
| Public entry, labels and compatible links | PASS. Seven legacy experiment links resolve to their settings. | [Link and browser checks](../evidence/final/20261204-front-door/report.md) |
| Host release regression, T30 and T31 | PASS. 84 host tests, deterministic standalone replay and offline browser checks. | [Build and regression receipts](../evidence/final/20261204-regression/report.md) |
| T32 and T33 | PASS. Rendered geometry checked at 200 frames. All 1,300 regenerated observations match. | [Viewport](../evidence/final/20261204-visual/report.md) · [Pose reconstruction](../evidence/final/20261204-poses/report.md) |
| Native compatibility T26 | PASS on SSH and TCP. Each reproduced all 35,200 commands and 130 terminal states. | [Native receipts](../evidence/final/20261204-diagnostics/report.md) |
| Fresh diagnostic snapshots T34 | PASS on the owner-registered paired reader. Both ankles read ACTIVE at cycle 8, then STALE at a guest age of 1.615 s after supervisor loss. Both reader builds and all four deployment digests verified. | [Freshness test](../evidence/final/20261204-diagnostics/report.md) |
| Browser performance and fallback | PASS. The hosted Ubuntu browser rendered 36.4 fps at 1280 × 720. The 2.66 MB standalone replay also worked with WebGL disabled. | [CI and screenshots](../evidence/final/20261204-visual/report.md) |
| Owner visual and merge review | NOT RUN. The owner selects the video view after reviewing the live and recorded captures. | [Screenshot index](../evidence/final/20261204-visual/report.md) · [Review PR](https://github.com/APReddy-AutoBotz/ReGain/pull/20) |

### December 4 visual polish

PR #20 merged with both parents at `5f3925d`. The visual-polish branch uses the existing simulation and recordings. The headline now gives the load change as 12.5% of model weight, and the two force arrows and status labels remain visible at the feet. The live workbench, recorded comparison and interactive transfer use the shared lab view. [Measured weight and peak contrast](../evidence/final/20261204-polish/wording-metrics.json)

| Gate | Outcome | Evidence |
| --- | --- | --- |
| T26 | PASS on SSH and TCP. Each reproduced 35,200 commands and 130 final states. | [Native verification](../evidence/final/20261204-polish/native/report.md) |
| T30–T33 | PASS. Replay fidelity and offline delivery passed, including 200 rendered frames and 1,300 reconstructed native observations. | [Host and browser receipts](../evidence/final/20261204-polish/report.md#verification) |
| T34 | PASS for the original device test and this sprint's receipt-integrity check. | [Paired receipt and log hashes](../evidence/final/20261204-polish/native/t34-checksums.json) |
| T35 | PASS. All 24 views passed the annotation and rail-clearance checks. | [Ray tests](../evidence/final/20261204-polish/visual/t35-visibility.json) · [Review images](../evidence/final/20261204-polish/report.md#owner-screenshots) |
| Browser and delivery | Desktop and mobile layout, silent local console, interactive WebGL and planar fallback PASS. | [Public browser](../evidence/final/20261204-polish/browser-motion.json) · [Offline browser](../evidence/final/20261204-polish/browser-offline.json) |
| Hosted playback | PASS. At 1280 × 720 the Ubuntu runner rendered 30.55 fps. The standalone replay occupies 3,286,236 bytes. | [CI playback](../evidence/final/20261204-polish/visual/ci-playback.txt) · [Hosted run](https://github.com/APReddy-AutoBotz/ReGain/actions/runs/47346088223) |
| Owner visual review | NOT RUN. PR #21 is open for review of the cameras, labels and final footage. | [Review PR](https://github.com/APReddy-AutoBotz/ReGain/pull/21) · [Shot list](22-video-shot-list.md) |

### December 4 last presentation pass

After the owner-approved PR #21 merge at `568e7c7`, the final camera pass changed how the existing transfer is shown. Maximum recorded planar displacement from the first pose was 2.08 cm at the torso center and 1.67 cm at each hip. The Three-quarter preset shows the actual 45° oblique view, and Side shows the sagittal elevation. The two corner labels were removed. Each foot carries its measured force and the state in words. [Measured displacement](../evidence/final/20261204-last-polish/regression/displacement.json) · [Four Devpost images](devpost-images/)

| Gate | Result | Evidence |
| --- | --- | --- |
| T26 SSH and TCP | PASS. Each live transport supplied 35,200 native approvals. Each offline replay matched 140,800 substeps and 130 final states. The initial SSH attempt exited 1 before completing the matrix. | [Successful SSH repeat](../evidence/final/20261204-last-polish/native/t26-stdio-retry/equivalence.json) · [TCP](../evidence/final/20261204-last-polish/native/t26-tcp/equivalence.json) · [All native attempts](../evidence/final/20261204-last-polish/native/report.md) |
| T30, T31, T32, T33 | PASS. Recorded metrics, the offline page, 200 displayed frames and 1,300 original observations reproduced. | [Replay verification](../evidence/final/20261204-last-polish/regression/report.md) · [Renderer geometry](../evidence/final/20261204-last-polish/visual/browser-results.json) |
| T34 fresh paired guest read | PASS. Both ankles reported ACTIVE at cycle 8 and STALE after supervisor loss. Both guest ages were 2,319,438,970 ns. | [Native report and retained attempts](../evidence/final/20261204-last-polish/native/report.md) |
| Extended T35 | PASS. All 36 visibility and colour cases passed. The retained STOP fixture also produced a red ring and the word “Stopped” on both sides. | [Camera rays and state comparisons](../evidence/final/20261204-last-polish/visual/t35-visibility.json) |
| VP9 fallback | PASS. All 66 decoded frame hashes matched across two independent builds. The self-contained page and an extra copy of the 213,201-byte clip total 3,933,714 bytes. | [Media receipt](../evidence/final/20261204-last-polish/media/independent-builds.json) |
| Host regression and console | PASS. All 84 host tests passed on the isolated retry, and the normal and WebGL-disabled browser checks recorded zero console messages. | [Host suite and first attempt](../evidence/final/20261204-last-polish/regression/report.md) · [Disabled-WebGL browser](../evidence/final/20261204-last-polish/media/browser.json) |
| Hosted browser | PASS. Ubuntu rendered 40.0 fps at 1280 × 720 and reproduced the decoded clip across two fresh renders. | [Hosted run](https://github.com/APReddy-AutoBotz/ReGain/actions/runs/47352435950) · [Performance and console receipt](../evidence/final/20261204-last-polish/visual/ci-playback.txt) |
| Owner review | NOT RUN. PR #22 is open for the owner's visual review. | [Review PR](https://github.com/APReddy-AutoBotz/ReGain/pull/22) · [Screenshot index](../evidence/final/20261204-last-polish/report.md) |
| 4 Dec · Clean-host rerun | Gate A FAIL. CPU 17.85%, available memory 26.99% (30% required). T26 SSH BLOCKED, T34 and the 60-run soak NOT RUN. Zero native launches. | [Host sample, per-block counts and earlier failures](../evidence/final/20261204-clean-host/report.md) |
| 4 Dec · Second clean-host session | Gate A FAIL. Memory passed at 35.71% available. CPU averaged 36.61% (required <20%). T26 SSH BLOCKED, T34 and soak NOT RUN. Zero native launches. | [Second host sample and comparison](../evidence/final/20261204-clean-host-02/report.md) |
| 5 Dec · Third clean-host session | Gate A FAIL on CPU (23.39%) and available memory (29.22%). T26 SSH BLOCKED, T34 and soak NOT RUN. Zero native launches. | [Third host sample and three-session comparison](../evidence/final/20261205-clean-host-03/report.md) |
| 5 Dec · Host cleanup and fourth session | Closed eight ReGain preview servers and saved four terminal runs. Gate A FAIL on CPU (32.64%) and available memory (26.15%). T26 SSH BLOCKED, T34 and soak NOT RUN. | [Cleanup and gate receipts](../evidence/final/20261205-clean-host-04/report.md) |
| 5 Dec · Recording-conditions amendment | T26 SSH PASS on one attempt. All 130 sessions completed and replay matched 35,200 approvals and 140,800 substeps. Pre-run CPU 27.83%, available memory 28.18%, both descriptive. | [Amendment, conditions, commands and results](../evidence/final/20261205-recording-t26/report.md) |
| 5 Dec · Recording video path | T34 PASS (1/1). Paired SSH workbench PASS (20/20), including 10 left-policy stops before sequence 41. All instances closed. No ReGain servers or paired sessions remained. | [Both block results, host conditions and closure](../evidence/final/20261205-recording-video-path/report.md) |
