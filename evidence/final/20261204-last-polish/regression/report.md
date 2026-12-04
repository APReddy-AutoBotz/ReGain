# Last-polish regression

Branch `codex/last-polish`, based on `568e7c7`, renderer `3b19304`, final player `9cc25eb`. The renderer used for the gallery and media has capture-source SHA-256 `c1ba42dbd0b3d112db93fab8fa3cea4b10bee31d36c7a0e137bcb539fdfe829b`. Tests below ran from the checkout on Windows with the project Python environment and Microsoft Edge. The Linux packaging check used the local Ubuntu WSL installation.

| Check | Command | Exit | Result |
| --- | --- | ---: | --- |
| Final host regression | `python -B -m unittest discover -v` | 0 | [84 tests passed in 102.036 s with other project checks paused](host-regression.txt) |
| T30 and T31 | `python -B -m unittest -v studio.test_recorded_replay` | 0 | [Four tests passed against the final offline page and native sources](t30-t31.txt) |
| T33 | `python -B scripts/reconstruct-replay-poses.py --check --output evidence/final/20261204-poses` | 0 | [Five native recordings, 1,300 exact observations, 5,200 substeps and five matching final states](t33.txt) |
| Independent offline builds | `python -B scripts/build-replay-site.py --three-archive runs/three-0.160.1-last.tgz --output runs/last-polish-windows.html` and `wsl -d Ubuntu -- python3 -B scripts/build-replay-site.py --three-archive runs/three-0.160.1-last.tgz --output runs/last-polish-linux.html` | 0, 0 | [Both outputs and the distributed page are byte-identical at 3,720,513 bytes](replay-builds.json) |
| Workbench and standalone replay | `node scripts/check-replay-browser.cjs http://127.0.0.1:8811/ evidence/final/20261204-last-polish/regression/offline` | 0 | [All four presets, keyboard scrubbing, print and mobile passed. Zero offline HTTP requests and zero console messages](local-and-offline.json) |
| Public browser routes | `node scripts/check-motion-browser.cjs http://127.0.0.1:8810/` | 0 | [Landing, interactive transfer, interrupted and baseline trajectories, exploratory controls and retained routes passed. Empty raw console](public-browser.json) |
| Browser transfer geometry and display | `node scripts/check-transfer-lab.cjs http://127.0.0.1:8810/` | 0 | [52 samples per arm; recorded status, contact origin, force and segment geometry agreed. The disabled-WebGL browser used the planar fallback at 390 px](browser-transfer.json) |
| Link audit | `python -B scripts/check-public-links.py runs/last-public` | 0 | [143 links passed](links.json) |

The software-only transfer check compares the rendered geometry against the interactive worker. The largest endpoint discrepancy was 4.66 × 10⁻¹⁶ m or less. The force-vector discrepancy was below 1.14 × 10⁻¹³ N and the projected contact origins matched exactly. The displayed supervisor statuses were checked at the same boundaries. [Measured torso and hip movement in the native recording](displacement.md)

An earlier full host run performed alongside headless browser checks exited 1. The locally spawned Python mock for the `slew` case missed its startup deadline in `test_failed_decision_latches_stop`. The complete isolated rerun passed against the same code, test and existing deadlines. [Concurrent run and traceback](host-concurrent-timeout.txt) · [Final isolated run](host-regression.txt)
