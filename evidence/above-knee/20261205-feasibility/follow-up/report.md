# Why the fixed brake missed the transfer gate

The original host gate tested three brake capacities and two engagement delays. This follow-up checked two explanations for its failures at zero velocity offset and the nominal envelope. The first was sensitivity to the physics step. The second was an error in how the simulator applied elastic brake torque. Both directions still failed with the numerically corrected 1.0× brake. [Original matrix and verdict](../report.md)

## What the hardware literature suggests for a virtual mechanism

A review of prosthetic knee mechanisms describes competing mechanical demands. Resistance can prevent early buckling, and the knee must subsequently permit flexion when the limb unloads. Andrysek and colleagues studied an automatic stance-phase lock with a mechanical release. Those results concern a different device and movement. They motivate separating hold and release in a new simulation test. They do not establish which cue would work in this supported transfer. [Mechanisms review](https://doi.org/10.3389/fbioe.2022.950110) · [Andrysek et al.](https://pubmed.ncbi.nlm.nih.gov/21697198/)

## Eight finer-step runs

At 0.625 ms, the active left knee delivered +2.776 J net after the cycle-83 fault boundary in the right-to-left transfer. The 1.0× brake slipped for about 0.57 s. The 1.5× brake completed the transfer and ended at −18.82°, while the active knee ended near straight. The stronger brake required 30.04 N·s of horizontal support impulse versus 16.65 N·s with the motor active, about 80% more. The active knee's work establishes how that reference trajectory was achieved. Other passive trajectories or sources of work would need their own tests.

At the reverse cycle-41 fault, both 1.0× and 1.5× used at most 9.518 N·m, below either capacity. They produced identical final state hashes, ended at −4.25° and failed the dwell. The active knee finished at −31.96°. Higher capacity could not change a trajectory that never reached the lower brake limit. [Finer-step measurements](diagnostics.json)

## Numerical correction and direct test

The v1 brake holds the start-of-step torque over each integration. We prescribed a 0.005 rad bend and return below slip, over 80 ms in total. The element started and ended with zero strain. Its applied torque delivered +2.344, +1.172 and +0.586 mJ at 2.5, 1.25 and 0.625 ms respectively. The exact elastic cycle work is zero.

The diagnostic correction solves for the step-average torque jointly with the virtual knee displacement. It integrates the same bounded spring-and-slip law over that displacement. The maximum cumulative discrepancy between joint work, stored energy and slip dissipation was below 2 × 10⁻¹¹ J in each corrected transfer. All eight starting-state hashes and the four active-reference final hashes matched the original matrix. [Corrected-step measurements](brake-work.json)

| Transfer and fault | Step | Corrected 1.0× completes | Extra flexion vs active | Support impulse, brake / active | Right ankle saturated |
| --- | ---: | --- | ---: | ---: | ---: |
| Right to left, cycle 83 | 2.5 ms | No | 35.500° | 24.41 / 16.63 N·s | 0 s |
| Right to left, cycle 83 | 1.25 ms | No | 35.514° | 24.36 / 16.63 N·s | 0 s |
| Left to right, cycle 41 | 2.5 ms | No | 0.000425° | 18.12 / 5.75 N·s | 0.855 s |
| Left to right, cycle 41 | 1.25 ms | No | 0.000576° | 18.14 / 5.75 N·s | 0.856 s |

The near-zero extra flexion in the reverse direction measures how far the brake bent *beyond* the active knee. The braked knee held back the intended flexion. This explains how the flexion metric can look good while the transfer fails. The original 10% time-step gate was not rescored. These two selected cells establish diagnostic outcomes only.

## Next experiment for owner review

First check whether a published passive hold-and-release mechanism has a usable release cue on the prosthetic side in this specific transfer. The model must offer a window in which release permits the commanded bend and another in which engagement resists the external flexion moment. Measure dynamic knee work, slip and support in both. If a suitable window exists, preregister one separate candidate with fixed capacity, independent energy checks and the original limits on completion, support and driver effort. Use independent development and evaluation cases, retain the six v1 brake variants as references, and include previously unseen fault timings or offsets. A static holding capacity alone does not establish that the rest of the transfer can be completed.

## Checkpoint

Branch `codex/above-knee`, v1 base `5f414dc32110d11f01a299624637e75c054136b7`. On the Windows host from `D:\ReGain\final-sprint`, the following commands exited 0. The preserved mechanical gate is **NO-GO**. The isolated v1 elastic-cycle energy check **failed**. The corrected energy-balance check **passed**. Corrected 1.0× transfer completion **failed** in four of four tested cases. A revised mechanism and full validation are **NOT RUN**.

```powershell
$py = '..\.venv\Scripts\python.exe'
$out = 'evidence/above-knee/20261205-feasibility/follow-up'
& $py -m experiments.above_knee_diagnosis "$out/diagnostics.json"
& $py -m experiments.above_knee_brake_work "$out/brake-work.json"
& $py -m unittest -q experiments.test_above_knee
```

The data writers require new paths on reproduction. The two focused unit tests passed.
