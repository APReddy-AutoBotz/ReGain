# Experiment protocols

## G1 authority feasibility
The first T15 protocol is frozen before the assistance sweep. It specifies a single supported right-to-left transfer, matched initial states, four input amplitudes, an opposite-limb force threshold, and explicit limits for completion, stability and external support. The five initial velocity variations each have a deterministic repeat. [Frozen protocol](../experiments/authority-protocol.md) · [Configuration](../experiments/authority-v1.json)

| HOST-ONLY configuration | Freeze | Transfers completed | T15 outcome |
|---|---|---:|---|
| Horizontal and pitch support | `715049d` | 40/40 | FAIL. The lower-load input increased RMS pitch support by 0.875–0.938 N·m. [Evidence](../evidence/g1/20261128-ankle-v1/report.md) |
| Horizontal support, free pitch | `ad46f26` | 40/40 | PASS. The signed high-minus-low force contrast was +30.888–30.900 N, against the 5.60 N threshold. All support and body checks passed. [Alternate preregistration](../experiments/free-pitch-protocol.md) · [Evidence](../evidence/g1/20261128-free-pitch/report.md) |

## Final comparison (freeze after G1, before evaluation)
Same plant, initial state, driver, support, synthetic profile, seed/variation grid, perturbations, supervisor and actuator limits across A/B/C/C-ablation; passive reference separately characterized. Explicit available observations and ablated feature(s); same C tuning otherwise. Fairly tune baselines on separate development trials; freeze policy parameters before final runs.
Primary candidate peak opposite-limb resultant GRF in declared transfer window, or normal if vector invalid; freeze metric/window, direction, tolerance, termination handling and material degradation limits before trials. Secondary normal envelope duration/integral, transfer completion/abort, torso/COM proxies, support and command metrics. Include all trials and tradeoffs; do not cherry-pick. At least five declared variations/repeats per P0 scenario where meaningful; deterministic repeats and declared initial-state variation, not artificial noise.
Separate lockstep physics from paced timing. Guest/host clocks independently, same-clock fault onset/detection/stop definitions; record actual p50/p95/p99/max, sample count, misses and trace overhead. No clinical thresholds, hardware or personal data.
The six-arm portable comparison used the free-pitch plant, two synthetic loading envelopes, five initial conditions and two repeats. The [frozen host protocol](../experiments/matched-host-protocol.md) and [all observed results](../evidence/g2/runner/20261128-matched-v1/report.md) include the failed comparisons against local active control and ablation. G3 froze the native runtime, configuration, scoring, timing mode and sample plan. The QNX guest completed all 120 matched transfers. The paced 100 Hz target failed in both load conditions. [Native protocol](../experiments/g3-protocol.md) · [Measured results](../evidence/g3/20261129-native/report.md)
