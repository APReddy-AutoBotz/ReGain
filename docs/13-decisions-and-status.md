# Decisions and execution status

Active baseline v0.2, 2026-11-28 IST. The baseline incorporates two independent reviews and the owner's adjudicated decisions. [Review disposition](15-review-disposition.md)

| Decision | Status | Rationale / revisit trigger |
|---|---|---|
| D01 ReGain working name | Retained | No legal/trademark clearance |
| D02 Robotics & Medical + QNX-specific bonus | Retained | One overall + one bonus; $13,500 cash ceiling |
| D03 Simulation only | Fixed | No human, physical or clinical use |
| D04 Native QNX controller + host MuJoCo | Retained | Genuine causal feedback required |
| D05 Prefer x86_64 QEMU, documented alternate VM | Revised | Ubuntu QSTI restriction; WSL2 unverified, inspect actual host |
| D06 Left virtual powered ankle / planar model | Provisional | Licensed upstream Walker first; revisit with evidence |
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
| G0-A | BLOCKED | Windows and WSL2 inventories completed. No discoverable QNX compiler, SDK or guest. Native T01, priority/trace probes and QNX-to-physics integration NOT RUN. [Inventory and exit codes](../evidence/g0-a/result.md) |
| G0-B | PASS (HOST-ONLY) | Pinned Walker assets, solver force sign and balance, repeatable supported stance and paired one-step response. [Raw result](../evidence/g0-b/20261128-stand-01/result.json) |
| G1 | NOT RUN | Supported transfer and control authority unverified |
| G2 | NOT RUN | Native supervisor, policies, integrated feedback not implemented |
| G3 | NOT RUN | No comparative/fault/timing evidence |
| G4 | NOT RUN | Workbench/launch not implemented |
| G5 | NOT RUN | Reproduction and audit not done |
| G6 | NOT RUN | Submission not made |

Open questions: host compatibility/SDK/permissions; model and support; actual virtual ankle authority; primary metric and tolerances; observed timing; no clinical expert/patent/trademark review complete. Owner handles license and final approval; Codex leads authorized engineering.

## November 28 engineering checkpoint

On `codex/g0-feasibility`, the initial clean checkout at `839b891` fast-forwarded to approved baseline `f8cc82e2675de215f509c223e939e8f61b2d6bf5` with `git pull --ff-only origin main` (exit 0). Commit `9ac5411` freezes the v1 observation fields, units, 16 KiB bound and golden fixture. Seven portable test methods exercise malformed frames, numeric ranges, identity/sequence matching and exact preservation of the host clock token. Integrated T07 remains open. [Protocol](05-interface-contract.md) · [Test output](../evidence/g0-a/observation-tests.txt)

The owner approved MuJoCo 3.3.7 and its dependencies in the repository-local Windows Python 3.12.9 environment. Commit `41a0623` records the upstream Walker files and the G0-B thresholds before solver trials. Unit checks verify control ownership, force frame/sign under shear, wire encoding of measured observations, and asset digests. The paired physics probe began in identical MuJoCo integration states. [Model and reproducibility details](model-provenance.md)

Native setup is on the critical path for December 5. The owner handles QNX registration, license deployment and SDP installation. Check feasibility November 29 and escalate by November 30 if a supported target remains unavailable. [Routes and native test queue](qnx8-api-ref.md)
Update with date/time IST, author, branch/SHA, exact commands/exit codes, test and requirement IDs, evidence path, status, limitations, alternatives, owner action and next gate. Keep failed results.
