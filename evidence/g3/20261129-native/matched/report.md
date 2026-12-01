# G3 matched native comparison

All 120 scored transfers completed on the virtual Walker. The bilateral controller C met the frozen combined criterion against bounded mirroring B and the phase reference in all ten comparisons for each envelope. C met it in none of the comparisons against local active A or C-ablation. Under the restricted envelope, C produced substantially lower right-foot loading than either A or C-ablation, with a small increase in the horizontal support supplied to the model. [Individual outcomes and 80 signed comparisons](results.json) · [Independent numerical audit](audit.json)

| Verification | Result |
|---|---|
| T06 matched control | Ten independently conditioned blocks each supplied the same full starting state to 12 scored sessions. All 31,200 scored requests returned fresh native approvals and authorized 124,800 physics substeps. |
| T10 repeatability | All metrics matched within the frozen 1×10⁻⁸ tolerance. All 60 repeat pairs also had bit-identical numerical physics rows and applied command sequences. |
| T17 passive and ablation | All 20 passive trials and all 20 C-ablation trials completed. The qualifying baselines and support tradeoffs are shown below. |

Conditioning added 4,000 independently approved passive updates and 16,000 unscored substeps. Each of the 130 sessions had a matching READY, the expected QNX FIFO role settings, a fixed-priority supervisor observation and exit 0. The audit matched observations to preceding physical rows, native replies to their session, sequence and host clock token, and every subsequent actuator value to its accepted command. The request record contained zero STOPs. [Conditioning snapshots](states.jsonl.gz) · [All observations and returned decisions](requests.jsonl.gz) · [Measured physics rows](physics.csv.gz)

## Force and support tradeoffs

Each row covers five horizontal root-velocity offsets and two independently conditioned repeats. Values are ranges of signed C-minus-baseline differences. The force column uses the peak right-foot resultant over steps 160–480 inclusive. Excess is the time integral of right normal force above its synthetic envelope in that window. Horizontal support is the applied root spring-damper force over the full trajectory. The final column counts matched pairs satisfying every frozen rule. [Frozen definitions](../../../../experiments/matched-host-protocol.md) · [Full contrasts](results.json)

| Envelope | Baseline | Peak resultant Δ (N) | Normal excess Δ (N·s) | Peak absolute horizontal support Δ (N) | RMS horizontal support Δ (N) | All rules |
|---|---|---:|---:|---:|---:|---:|
| Nominal | A | −0.773 to −0.696 | 0 | +0.0090 to +0.0472 | −0.00058 to +0.03010 | 0/10 |
| Nominal | B | −8.542 to −8.277 | 0 | −9.440 to −9.381 | −7.281 to −7.240 | 10/10 |
| Nominal | C-ablation | −0.761 to −0.692 | 0 | +0.0086 to +0.0092 | −0.00236 to +0.00095 | 0/10 |
| Nominal | Phase | −13.429 to −13.174 | 0 | −4.576 to −4.451 | −2.516 to −2.397 | 10/10 |
| Restricted | A | −22.281 to −22.035 | −8.585 to −8.452 | +0.1077 to +0.1444 | +0.0405 to +0.0836 | 0/10 |
| Restricted | B | −29.960 to −29.761 | −14.904 to −14.795 | −9.321 to −9.283 | −7.231 to −7.198 | 10/10 |
| Restricted | C-ablation | −22.276 to −22.031 | −8.581 to −8.452 | +0.0950 to +0.1287 | +0.0387 to +0.0539 | 0/10 |
| Restricted | Phase | −34.847 to −34.658 | −16.652 to −16.537 | −4.489 to −4.332 | −2.466 to −2.355 | 10/10 |

The nominal peak-resultant reductions against A and C-ablation were below the frozen 2%-of-weight threshold of 5.600 N. In the restricted profile, every baseline cleared that threshold. C also lowered excess duration by 5–10 ms against A and C-ablation in the restricted profile. Peak horizontal support increased in every one of those pairs, which failed the non-increase rule. The applied vertical support force and pitch support moment were zero throughout all scored arms. Every paired body-posture and command-bound test passed. [Per-rule counts and metric ranges](audit.json)

For C, the nominal peak right-foot resultant was 256.795–257.055 N and window excess integral was zero. Its restricted values were 235.397–235.571 N and 1.880–2.000 N·s. C used more command variation under restriction. Total variation rose from 0.389–0.392 in the nominal profile to 0.765–0.805 in the restricted profile. Peak absolute command stayed below 0.339 and peak slew was 2 control units/s to recorded precision. [Absolute measurements for each arm and condition](results.json)

## Passive characterization

All passive sessions applied zero left-ankle command. Both profiles produced a peak right-foot resultant of 270.224–270.244 N, peak normal force of 270.208–270.229 N and horizontal RMS support of 11.672–11.818 N. Nominal excess duration and integral were zero. The restricted envelope produced 0.4175 s above threshold and 18.532–18.540 N·s of normal excess with the same passive mechanics. [Passive ranges by profile](audit.json)

## Reproduction and limits

The measurement ran on branch `codex/g3-native-evaluation` at `3052f67b32bbcea60a1c24a1dfe699a529c991f4`, using Windows MuJoCo 3.3.7, NumPy 2.5.5 and the QNX 8.0.0 four-vCPU guest. The target verified the production ELF SHA-256 `cde51a94a7012e8897bebed0538700bd2720b8772e2b4c536d54286d4060c365`. Each scored transfer used a fresh native ingress, policy and supervisor session comprising 260 requests of four 2.5 ms substeps each. The nominal and restricted envelopes were 1.0 and 0.8 times model weight, respectively. The biological driver, model and actuator limits were fixed. [G3 protocol](../../../../experiments/g3-protocol.md) · [Target digest](../target.json) · [Sealed input and artifact hashes](manifest.json)

The measurement and completed native-data audit both exited 0. Reproduction requires the frozen environment and a new output directory for the runner. [Runner output](../matched-command.txt) · [Measurement runner](../../../../experiments/matched_native.py) · [Independent readback](../../../../experiments/audit_matched_native.py)

```powershell
.\.venv\Scripts\python.exe -B -m experiments.matched_native runs/g3-matched-new --freeze experiments/g3-protocol.md
.\.venv\Scripts\python.exe -B -m experiments.audit_matched_native runs/g3-matched-new
```

The first audit stopped before reading the trajectories because the installed MuJoCo binding required a writable state array. The corrected reader copied the decoded values into writable storage, authenticated the original auditor against the frozen Git revision and verified the four sealed artifact hashes before readback. The measurement runner, scores and raw records remained at their original hashes. [Original audit diagnostic](audit-01.txt) · [Original and corrected reader digests](audit.json)

The study covers one supported planar maneuver, five deterministic starting perturbations, two synthetic force envelopes and two repeats. The repeats establish numerical reproducibility in this environment. These lockstep trials provide simulated force and mechanics measurements. The separate paced experiment addresses 100 Hz timing. [Frozen experimental scope](../../../../experiments/g3-protocol.md)
