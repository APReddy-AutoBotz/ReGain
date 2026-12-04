# Rehab lab viewport

Branch `codex/final-sprint`, recorded page and renderer revision `4aaada0`. The full-size and feet views below show the same measured transfer at the same three decision boundaries. Geometry is reconstructed on the host from the commands issued on QNX. Playback changes the camera and selected measured frame. The rigid torso carries the illustrative arms, head and harness. The tether’s signed reading is the simulated horizontal support. Sag and sideways spacing illustrate the scene.

| Cycle in Left policy killed | Three-quarter | Feet close-up |
| --- | --- | --- |
| 1 | [Starting pose](left-1-default.png) | [Feet](left-1-feet.png) |
| 41 | [Policy loss](left-41-default.png) | [Feet and ankle states](left-41-feet.png) |
| 260 | [Last recorded cycle](left-260-default.png) | [Feet](left-260-feet.png) |

[Landing page](landing.png) · [390 px mobile](mobile-390.png) · [WebGL disabled](webgl-disabled.png) · [Live QNX workbench mid-transfer](live-workbench.png)

| Check | Result |
| --- | --- |
| T32 | PASS. Fifty frames for each of four presets. Maximum sagittal endpoint error below 5 × 10⁻¹⁶ m, maximum resultant vector difference below 1.2 × 10⁻¹³ N, and zero measured contact-origin displacement. The test reads world-space model transforms and the rendered arrow tip. [Browser receipt](browser-results.json) · [Independent MuJoCo geometry references](../20261204-poses/report.md) |
| T33 | PASS. Rebuilding the recorded samples matched all 1,300 complete native observations and five terminal states. [Reconstruction and source hashes](../20261204-poses/report.md) |
| Public and offline browsers | PASS. Recorded playback, camera selection, fault scrub, overlay, WebGL-disabled planar drawing and the 390 px layout worked. The offline page generated zero HTTP requests. [Public browser checks](browser-results.json) · [Offline check](../20261204-replay/offline-results.json) |
| Size and local playback | PASS. The self-contained replay occupies 2,657,376 bytes. The local desktop browser rendered about 60 fps at a 1280 × 720 viewport during 1× playback. The hosted Ubuntu runner rendered 36.4 fps at the same viewport and passed the 30 fps gate. [Local measurement](browser-results.json) · [CI measurement](ci-playback.txt) · [Passing hosted build](https://github.com/APReddy-AutoBotz/ReGain/actions/runs/47278003153) |
| Live source | PASS. Both virtual ankles received native approval during the captured ordinary X2 run. The workbench verified the guest’s identity and controller digest, and completed 260 samples and 1,040 solver steps. [Live receipt](live-workbench.json) |

From the prepared checkout with the repository’s Playwright dependency on `NODE_PATH`, the following commands exited 0. The URLs are local ports used for these captures.

```powershell
node scripts/check-rehab-browser.cjs http://127.0.0.1:8792/ evidence/final/20261204-visual
node scripts/check-replay-browser.cjs http://127.0.0.1:8797/ evidence/final/20261204-replay
node scripts/capture-live-lab.cjs http://127.0.0.1:8797/ evidence/final/20261204-visual
```

During development the geometry test detected a 0.985 N maximum vector error. Three.js's helper snapped a nearly vertical reaction to vertical. The renderer now orients the arrow directly from the measured unit vector.

Earlier hosted runs rendered 16.2 and 21.6 fps. Batching the rigid parts, baking lighting and rail shadows for the stationary room, and reusing the measurement table brought the measured rate above the threshold. The scrubber also refreshes the retained planar ankle views. [Initial CI run](https://github.com/APReddy-AutoBotz/ReGain/actions/runs/47276288549) · [Intermediate CI run](https://github.com/APReddy-AutoBotz/ReGain/actions/runs/47276898390)

The owner’s visual review determines which view to use in the submission video. [Shot list and camera presets](../../../docs/22-video-shot-list.md)
