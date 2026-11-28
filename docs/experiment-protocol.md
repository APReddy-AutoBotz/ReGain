# Experiment protocols

## G1 authority feasibility
The first T15 protocol is frozen before the assistance sweep. It specifies a single supported right-to-left transfer, matched initial states, four input amplitudes, an opposite-limb force threshold, and explicit limits for completion, stability and external support. The five initial velocity variations each have a deterministic repeat. [Frozen protocol](../experiments/authority-protocol.md) · [Configuration](../experiments/authority-v1.json)

## Final comparison (freeze after G1, before evaluation)
Same plant, initial state, driver, support, synthetic profile, seed/variation grid, perturbations, supervisor and actuator limits across A/B/C/C-ablation; passive reference separately characterized. Explicit available observations and ablated feature(s); same C tuning otherwise. Fairly tune baselines on separate development trials; freeze policy parameters before final runs.
Primary candidate peak opposite-limb resultant GRF in declared transfer window, or normal if vector invalid; freeze metric/window, direction, tolerance, termination handling and material degradation limits before trials. Secondary normal envelope duration/integral, transfer completion/abort, torso/COM proxies, support and command metrics. Include all trials and tradeoffs; do not cherry-pick. At least five declared variations/repeats per P0 scenario where meaningful; deterministic repeats and declared initial-state variation, not artificial noise.
Separate lockstep physics from paced timing. Guest/host clocks independently, same-clock fault onset/detection/stop definitions; record actual p50/p95/p99/max, sample count, misses and trace overhead. No clinical thresholds, hardware or personal data.
Freeze record: date, SHA, protocol/config hashes, primary metric, acceptance/tolerance, sample plan and reviewer. Actual status NOT RUN until evidence.
