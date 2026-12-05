# Above-knee preview feasibility gate

**NO-GO for the hackathon preview.** Losing the virtual left-knee controller produced a visible buckle as weight moved onto that side. The immediate 17.736 N·m brake briefly held the knee, then slipped. It failed the transfer at the loaded fault across all five velocity offsets. The predeclared gate passed two of five conditions. [Frozen protocol](../../../experiments/above-knee-feasibility-protocol.md) · [Decision by matched cell](analysis/decision.json)

## What a judge would see

In the nominal, zero-offset right-to-left transfer, the three knees started at the same −18.18° at cycle 83. Four tenths of a second later the active knee had straightened to −10.91°, the unprotected knee had folded to −31.86°, and the braked knee was still near −18.65°. By the end the active knee was near straight, the unprotected knee was at −39.18°, and the braked knee was at −35.14°. The brake reached capacity and slipped for 0.5725 s. The right-foot peak changed little, from 165.20 N with active control to 166.45 N without it. The weight stayed on the right foot for longer. Right-foot impulse was 6.30–6.41 N·s with active control and 234.36–234.54 N·s without it across offsets. [Loaded-fault measurements](right-to-left-83.md)

The reverse transfer exposed a different failure. At zero offset, losing control at cycle 41 increased the right-foot peak from 270.66 to 460.27 N. The immediate brake kept that peak at 280.69 N, but the left knee stayed near its engagement angle while the reference called for flexion. The transfer failed the terminal pitch requirement. The horizontal support impulse rose from 5.75 to 18.16 N·s and the right-ankle driver spent 0.8575 s saturated, compared with zero under active control. [Reverse-transfer measurements](left-to-right-41.md)

## Frozen decision

| Condition | Result | Measured outcome |
| --- | --- | --- |
| 1. K1 completes every primary cell | PASS | 40/40 across both directions, faults, envelopes and five offsets. |
| 2. K2 changes knee flexion or right-foot peak consistently at the loaded fault | PASS | Right-to-left K2 added 39.539–39.559° versus K1 across all five offsets in both envelopes, above 15°. Its right-foot peak rose by only 1.248–1.289 N. The 5%-weight threshold was 13.999 N. |
| 3. Immediate 1.0× K3 completes and halves K2 flexion | FAIL | 20/40 completed. Only 8/40 met both requirements. At cycle 83 right-to-left, the brake allowed 35.476–35.508° additional flexion, and 0/10 completed. |
| 4. Support and prescribed driver effort stay within bounds | FAIL | Only 20/80 cells at 1.0× met both checks across the two delays. In the loaded right-to-left transfer, immediate-brake support impulse rose 45.84–47.02% versus K1, beyond 25%. The reverse cycle-41 immediate brake also increased right-ankle saturation. |
| 5. Half-step GO metrics stay within 10% | FAIL | 116/120 GO-relevant comparisons stayed within tolerance. In both envelopes K2's paired right-foot peak change at the loaded right-to-left fault went from +1.2493 to +0.8117 N (35.03%). Reverse cycle-41 K3 additional flexion went from 0.003392° to 0.001709° (49.63%). The latter percentage represents a very small angle. The individual gate-threshold classifications stayed the same. |

The 1.5× immediate brake completed all ten loaded right-to-left cells and allowed about 19.21° of additional flexion. It also failed all ten reverse cycle-41 transfers. The protocol designates 1.0× for the decision. [All 384 run outcomes](analysis/per-run.csv) · [All 936 half-step endpoint changes](analysis/half-step.csv)

## Calibration and coverage

The static sign test passed for the −150° to 0° knee. Model weight was 279.981 N. In both G3 nominal Arm A zero-offset repeats, left normal force went from 37.030 N at cycle 82 to 215.833 N at cycle 83, crossing the 139.990 N threshold. The maximum quasi-static loaded flexion moment was 17.735923 N·m at substep 369. Holding capacities were 8.867962, 17.735923 and 26.603885 N·m. The two fixed loss times were 0.400 s and 0.820 s. The loaded cycle came from the archived right-to-left transfer and was applied at the same time in the reverse direction. [Static check](sign.json) · [Archive calibration and hashes](calibration.json)

All 360 primary and 24 half-step cells ran to their full horizons, yielding 424,320 scored physics substeps. Terminal dwell passed in 220/360 and 16/24, respectively. Every other run failed terminal dwell. Each direction/fault table gives knee motion, brake torque and slip, both foot loads, harness effort, all four prescribed-joint efforts, trunk motion and completion.

| Transfer | Cycle 41 | Cycle 83 |
| --- | --- | --- |
| Right to left, onto the prosthetic side | [All arms and metrics](right-to-left-41.md) | [All arms and metrics](right-to-left-83.md) |
| Left to right, onto the opposite side | [All arms and metrics](left-to-right-41.md) | [All arms and metrics](left-to-right-83.md) |

## Reference fidelity and limitations

**Live K0 bit identity FAIL. Archived K0 replay PASS.** The ten distinct right-to-left host K0 trajectories started at the exact G3 states. Their final hashes differed from the G3 native-command runs. The maximum command difference was 1.78 × 10⁻¹⁵ control units. Maximum pointwise differences were 4.63 × 10⁻¹¹ N at the left foot and 2.91 × 10⁻¹¹ N at the right. Separately, applying the archived commands on the host reproduced every recorded observation and all ten final state hashes exactly. Both reference rows are shown in the right-to-left tables. G3 did not record the reverse direction. All K1–K3 comparisons used fresh host decisions and identical pre-fault mechanics within each cell. [Reference fidelity results](g3-reference/reference-checks.json) · [Exact G3 reference metrics](g3-reference/per-run.csv)

This is one supported planar model with deterministic offsets, one repeat per cell and a compliant finite-capacity brake. The two envelope settings share the same physical Arm A law, so their matching trajectories do not provide independent replication. The calibration uses measured contact loads and gravity at archived poses and omits inertial moments. The applied brake capacity, the 50 ms delay and the time-step effects qualify any interpretation of holding performance. The observed buckle and compensation concern this simulated transfer.

## Handoff

Local branch `codex/above-knee` starts at submission main `42fc2072989ba59aebd900e721148ea433c82392`. The pre-score freeze is `533da74c2e211a5cf7decbd3ba3bf5a0de477c81`, the measured plant and runner are `48444673bab9211709c85c981fd45a0dcdf33478`, and the analysis source is `df952e765d7285309026d4255eb5d95d28b075e2`. The 13 focused host tests passed. Native integration, SSH/TCP T26, workbench, browser and 3D work were outside this host gate and have status **NOT RUN** for this branch. The next action is owner review of the NO-GO. [Command exits](commands.md) · [Host tests](host-tests.txt) · [Run manifest](matrix/manifest.json) · [Session and termination records](matrix/sessions.jsonl)

### Three sentences for the future roadmap

In a host-only supported-transfer study, loss of a separately controlled virtual left knee produced about 39.5° of additional flexion when weight moved onto it. A fixed passive brake sized to the largest measured quasi-static knee moment delayed the buckle but still allowed about 35.5° of additional flexion and failed the loaded transfer. ReGain deferred the above-knee preview because the brake missed the completion and support criteria and two decision metrics exceeded the time-step tolerance.
