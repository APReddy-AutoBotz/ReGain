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
| D09 100 Hz/10 ms experimental period | Provisional | Measure, no guarantee; freeze after profiling |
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
| G0-A | BLOCKED | SDP 8.0.0.00141 installed. GCC 12.2.0 built five native executables. The stock QSTI reached login. Guest uname, T01, scheduling and trace probes remain pending. [Commands and observations](../evidence/g0-a/20261128-wsl-qemu/report.md) |
| G0-B | Owner accepted · PASS (HOST-ONLY) | Pinned Walker assets, solver force sign and balance, repeatable supported stance and paired one-step response. [Raw result](../evidence/g0-b/20261128-stand-01/result.json) |
| G1 | Owner accepted · PASS (HOST-ONLY, free pitch) | All 40 transfers completed. Higher left-ankle input increased peak right-foot resultant by 30.888–30.900 N across the five initial velocity variations. The original pitch-supported configuration failed its support guard. [Both protocols and results](experiment-protocol.md) |
| G2 | BLOCKED on native G0-A | Six portable policies/arms, host guard, independent host timeout and runner exercised. The three-process controller session and supervisor fault probe linked for QNX. Guest fault behavior and QNX-to-MuJoCo causality remain unverified. [Guard checks](../evidence/g2/guard/host-tests.txt) · [Native service](../controller/qnx/supervisor_service.md) |
| G3 | Native evaluation NOT RUN | All 120 matched portable transfers completed and reproduced. C failed the frozen combined benefit rule against A and C-ablation in both profiles. Paced target timing and native fault trials remain outstanding. [Raw data and report](../evidence/g2/runner/20261128-matched-v1/report.md) |
| G4 | NOT RUN | Workbench/launch not implemented |
| G5 | NOT RUN | Reproduction and audit not done |
| G6 | NOT RUN | Submission not made |

Open questions include authenticated guest execution, controller behavior and timing, and whether the host mechanical observations reproduce under native supervision. Final comparison requires a separate native runtime freeze.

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

The canonical Windows checkout and project Python environment are now on F:. The old workspace folder was in use, so its 12 existing directory entries and six root files link to the F: copies. Git reports `F:/ReGain` as its worktree from either path. Open `F:\ReGain` for future work. Both Git ref sets and staged entries agreed at `06a8e6c`. All 9,990 source files had F: counterparts before cleanup. MuJoCo 3.3.7, NumPy 2.5.5 and pip 24.3.1 loaded from the relocated Python environment.

The QNX SDK, QEMU and guest overlays reside in the Ubuntu virtual disk on F:. QEMU switched its active overlay and backing file while the guest remained running. Both copies of the 50,826,834,432-byte logical base disk matched the extracted image SHA-256 `12530f3117efc07701bde2b8d864b22b93bc330f418692b896c8c8dc64f06e3d`. Only the F: overlay and F: raw disk remained open in QEMU. The detached historical overlay also resolves to the verified F: image. The downloaded installer was moved to the ignored private folder and verified by SHA-256. Removing the verified D: duplicate reclaimed 5,505,687,552 bytes. Immediately afterward D: had 41.23 GiB free and F: had 734.68 GiB free.
