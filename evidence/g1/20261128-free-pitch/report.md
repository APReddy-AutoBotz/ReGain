# T15 with free root pitch and horizontal support

**PASS, HOST-ONLY.** All 40 simulated transfers completed. Across the five initial X velocities, the high ankle input raised the right-foot peak resultant by 30.888–30.900 N relative to the low input. Both deterministic repeats met the 5.60 N threshold, support limits and body-state limits in every condition. This establishes mechanical control authority for this restricted maneuver on the revised model.

The run finished on November 28, 2026 at 12:55:56 UTC (18:25:56 IST). Branch `codex/g1-control-authority`, source `ad46f2605ebab1a143439c97d6d36502feb8be57`, test T15, requirement R-17. The executed command was `.\.venv\Scripts\python.exe -m experiments.authority --free-pitch evidence/g1/20261128-free-pitch`. Exit code 0. Stdout was `PASS (40 trials; 40 completed)`. Use a new output directory for reproduction. The manifest records Windows 11, Python 3.12.9, MuJoCo 3.3.7, NumPy 2.5.5 and all frozen input hashes. [Manifest](manifest.json) · [Preregistration](../../../experiments/free-pitch-protocol.md)

| Pulse amplitude (dimensionless) | Right peak resultant (N) | Right peak normal (N) | Peak / RMS horizontal support (N) | Peak absolute pitch (rad) | Minimum COM height (m) |
|---|---:|---:|---:|---:|---:|
| Low, −0.3 | 250.07 | 250.05 | 13.74 / 9.68 | 0.0574 | 0.7639 |
| Nominal, +0.1 | 278.61 | 278.58 | 14.64 / 8.02 | 0.0451 | 0.7632 |
| High, +0.5 | 280.97 | 280.91 | 33.31 / 16.70 | 0.0535 | 0.7688 |
| Passive, 0 | 270.24 | 270.23 | 18.63 / 11.67 | 0.0634 | 0.7633 |

The table shows the zero-velocity-offset condition. Pitch support and vertical harness force were zero at every recorded step. Compared with high input, the low pulse increased peak absolute pitch by 0.0039 rad and lowered minimum COM height by 0.0049 m in this condition. Both differences were inside the frozen limits. The normal-force envelope illustrates a separate tradeoff. The right foot exceeded the 223.98 N synthetic envelope for 0.4225 s with the low pulse and 0.1700 s with the high pulse, while the integrated excess was 5.065 and 8.175 N·s respectively. These open-loop pulses characterize the plant. Adaptive coordination, final comparative outcomes and native command supervision require their own experiments.

An independent CSV readback reproduced all 40 primary peaks from steps 160–480 and checked the resultant against the magnitude of the right-foot XYZ vector in all 41,640 rows. It reproduced peak/RMS horizontal support, verified zero pitch and vertical support, checked every terminal dwell and found no solver warnings, invalid states or nonfoot contacts. The repeat and matched-state checks passed. [Raw compressed CSV](raw.csv.gz) · [All trial results](results.json)

The original pitch-supported configuration failed T15 because the lower-load arm required additional pitch support. Both configurations remain part of the evidence. Results cover a sagittal model, five initial-velocity variations, one synthetic capacity profile, one fixed virtual driver and a horizontal support spring-damper. Owner review is pending. [Original failed run](../20261128-ankle-v1/report.md)

An isolated local Git clone at the freeze commit using the same pinned Python environment reproduced the PASS, all 40 trial summaries and all 41,640 raw rows. The uncompressed CSV SHA-256 was `74ad21facd7cf7e3fee120304f6e56dd6292b3a1c6878ecc2de734e1d06e193f`. In that checkout, `python -m unittest discover -v` passed all 14 tests (exit 0) and `python -m experiments.authority --free-pitch runs/repro-free-pitch` exited 0. This repeat used the same Windows host.
