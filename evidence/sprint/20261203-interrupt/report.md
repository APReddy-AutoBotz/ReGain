# Host-only interrupted-transfer probe

**Decision: NO-GO.** All 60 runs completed the planned post-cue window. Only 40 met the preregistered settling definition. In every early-cue pair, controller C reduced the right-foot peak resultant relative to A. In every late-cue run, the right-foot peak resultant was zero. Both comparisons therefore missed the required magnitude at the late cue. The native scenario was dropped. [Preregistered protocol](../../../experiments/interrupt-probe-protocol.md) · [Decision and provenance](result.json) · [All contrasts](contrasts.csv)

| Cue step | Arm | Settled out of 10 | Signed horizontal support impulse, N·s, min to max |
| ---: | --- | ---: | ---: |
| 200 | A, local active | 6 | −11.5368 to −11.2334 |
| 200 | C, bilateral | 0 | −7.1087 to −6.8951 |
| 200 | Passive | 4 | −14.4364 to −14.1413 |
| 400 | A, local active | 10 | −11.3334 to −11.1257 |
| 400 | C, bilateral | 10 | −11.3409 to −11.1589 |
| 400 | Passive | 10 | −18.0289 to −17.6854 |

The impulse is the sum of the applied horizontal support force multiplied by the solver timestep during the 400 post-cue steps. Negative values point toward decreasing root x. Each row spans five G3 initial velocity offsets and their deterministic repeats. The [per-run table](trials.csv) includes every impulse, both feet's peak normal and resultant forces, peak and RMS horizontal support, peak absolute torso pitch and pitch rate, and first qualifying dwell end step.

The magnitude threshold was 2% of model weight, approximately 5.600 N. At step 200, signed C − A contrasts ranged from −30.292 to −29.199 N, and passive − A from +16.034 to +16.147 N. Both differences were 0 N in every late-cue pair. A reduced force under the early cue by itself does not establish settling or performance in another maneuver. The four prescribed hip and knee targets held at the cue, the biological right ankle kept its G3 reference, and the left virtual ankle used its assigned policy. The external spring-damper acted throughout. [Per-step trajectories](physics.csv.gz) · [Conditioning log](conditioning.jsonl.gz)

## Reproduction and readback

Branch `codex/submission-sprint`. Preregistration commit `bd07463e83955b1b2e806a751514e87cb52f2426` preceded scoring. Both host libraries were rebuilt from the sprint checkout with the installed Clang/LLD toolchain. The runner was present as an uncommitted file at measurement time. Its exact SHA-256, the protocol and DLL digests, Python and MuJoCo versions, and the checkout revision at result write are in [result.json](result.json).

| Command in the sprint checkout with the project Python | Exit | Result |
| --- | ---: | --- |
| `python -B -m controller.core.build_policy policy` | 0 | Host DLL built |
| `python -B -m controller.core.build_policy guard` | 0 | Host DLL built |
| `python -B -m experiments.interrupt_probe evidence/sprint/20261203-interrupt` | 0 | Matrix completed; scientific gate NO-GO |

Use a fresh output directory when repeating the run. Independent readback of the CSV files verified all 60 observed windows, four held references, the evolving biological-ankle reference, both foot peaks, support metrics, torso peaks, dwell times, all 20 pairs and the decision. All 30 pairs of repeated trial summaries matched numerically. All ten conditioned integration-state digests matched the [native G3 initial states](../../g3/20261129-native/matched/states.jsonl.gz). This supported planar model and fixed biological driver measure neither human balance nor a wearer's stopping ability.
