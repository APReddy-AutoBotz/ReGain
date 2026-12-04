# Visual-polish regression

Branch `codex/visual-polish`, based on merge `5f3925d`. The host suite passed 84 tests on Windows x64 with Python 3.12.9, MuJoCo 3.3.7 and the project's locally built policy and guard DLLs. The browser transfer ran the existing MuJoCo 3.6.1 worker and portable policy.

| Check | Command from the checkout | Exit | Result |
| --- | --- | ---: | --- |
| Host regression | `python -B -m unittest discover -v` | 0 | [84 tests passed](host-regression.txt) |
| T30 and T31 | `python -B -m unittest -v studio.test_recorded_replay` | 0 | [Four checks of recorded and embedded data passed](t30-t31.txt) |
| T33 | `python -B scripts/reconstruct-replay-poses.py --check --output evidence/final/20261204-poses` | 0 | [1,300 native observations and all five terminal states matched](t33.txt) |
| Interactive transfer | `node scripts/check-transfer-lab.cjs http://127.0.0.1:8798/` | 0 | [Both selectable runs, 52 frames each, and the 390 px fallback passed](browser-transfer.txt) |
| Independent replay builds | `python -B scripts/build-replay-site.py --output runs/polish-replay-windows.html` and `wsl -d Ubuntu -- python3 -B scripts/build-replay-site.py --output runs/polish-replay-ubuntu.html` | 0, 0 | [Windows and Ubuntu outputs matched the complete page byte for byte](replay-builds.txt) |

The transfer check compares the rendered segment endpoints with the worker's existing joint and capsule coordinates. It compares each displayed ground reaction with the existing resultant and vertical readings, and its origin with the normal-force-weighted floor contact location. The maximum endpoint discrepancy was below 5 × 10⁻¹⁶ m. Both force comparisons were below 1.2 × 10⁻¹³ N. The displayed statuses matched the portable guard results at every sampled frame, including the transition into degradation. A second Edge process launched with `--disable-webgl` showed the paired planar views and supported scrubbing the interrupted transfer.
