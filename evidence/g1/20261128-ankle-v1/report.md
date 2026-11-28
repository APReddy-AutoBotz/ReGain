# T15 with horizontal and pitch support

**FAIL, HOST-ONLY.** All 40 supported transfers completed. Changing the virtual ankle input shifted peak right-foot resultant force by 30.66–30.80 N. The lower-load arm drew additional pitch support in every matched contrast, which failed the frozen criterion.

The run finished on November 28, 2026 at 12:51:59 UTC (18:21:59 IST), on branch `codex/g1-control-authority` at `715049d2d41d78c9ac7c9f5df4305245fe74e1be`. The source, input hashes, environment and clock mode are in the [manifest](manifest.json). T15 covers R-17. The run used Windows 11, Python 3.12.9, MuJoCo 3.3.7 and NumPy 2.5.5.

The executed command was `.\.venv\Scripts\python.exe -m experiments.authority evidence/g1/20261128-ankle-v1`. Exit code 1. Stdout was `FAIL (40 trials; 40 completed)`. Use a new output directory for reproduction.

| Pulse amplitude (dimensionless) | Peak right resultant (N) | Peak horizontal support (N) | RMS horizontal support (N) | Peak pitch support (N·m) | RMS pitch support (N·m) |
|---|---:|---:|---:|---:|---:|
| Low, −0.3 | 250.23 | 7.54 | 5.58 | 4.720 | 3.414 |
| Nominal, +0.1 | 278.71 | 13.61 | 6.89 | 3.996 | 2.425 |
| High, +0.5 | 280.92 | 31.89 | 15.70 | 4.613 | 2.523 |
| Passive, 0 | 270.39 | 13.92 | 7.91 | 5.343 | 3.580 |

The table shows the predeclared zero-velocity-offset condition. Five initial X velocities were paired across arms and each condition repeated twice. All ten high-minus-low contrasts exceeded the 5.60 N threshold and passed the torso/COM checks. The low arm required 0.051–0.210 N·m additional peak pitch support and 0.875–0.938 N·m additional RMS pitch support across the offsets. All ten comparisons failed the support criterion. The absolute numerical tolerance was 1e−8. Applied vertical support was zero throughout. Repeated metrics and starting-state hashes met the frozen reproducibility requirement. The deterministic repeats establish numerical repeatability on this host.

The primary peak uses the magnitude of the summed world-frame right ground-on-foot force in the 0.4–1.2 s window. Data include 41,640 rows, covering the initial state and 1,040 post-step samples for all 40 trials. Every trial and matched comparison is available, including the support, envelope, stability and termination measurements. [Compressed raw CSV](raw.csv.gz) · [All trial results](results.json) · [Frozen scoring protocol](../../../experiments/authority-protocol.md)

The coupled harness creates the ambiguity that limits this result. One preregistered free-pitch alternative will investigate whether the transfer and load contrast survive removal of that rotational support. Adaptive tuning remains gated on T15 and owner review is pending.

A separate local clone of the freeze commit reproduced the exit code 1, all 40 trial summaries and the entire 41,640-row CSV with the same Windows Python environment. The uncompressed CSV SHA-256 was `185f9ccb65c5522f396a7323d73466a48335cef14e6385e82e89584613188583`. The clean checkout also passed all 13 unit tests and the G0-B standing probe (exit 0).
