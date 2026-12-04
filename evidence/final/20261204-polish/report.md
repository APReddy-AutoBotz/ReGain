# Visual polish review

`codex/visual-polish` starts at the PR #20 merge commit `5f3925d50f4543d2d6a2022514d4a0e6b4d25069`. Its second parent is `eda336dd1cb62fa7ae9195037f3a2198d82b3c44`. The finished renderer and deterministic replay are in `e6706e8`. [Owner review PR](https://github.com/APReddy-AutoBotz/ReGain/pull/21)

The matched peak right-foot force changed by 35.0115 N. Dividing by the recorded 279.9806 N model weight gives 12.5050%. Both the summary and the permanent scope label use the source values. The number beside each individual foot is the magnitude of its instantaneous ground reaction. At cycle 41, the 231.3 N right-foot arrow describes that frame. The +35.0 N headline compares two peaks over the scoring window. [Recorded values and model scale](wording-metrics.json)

## Owner screenshots

Select a row to inspect the same preset and cycle in the two fixed cameras. The images show the force vector above the body, the ankle markings on the outside of the joints, the at-foot labels and the original corner labels. Three-quarter and Feet close-up look between the parallel bars at all tested frames. Both bars are opaque.

| Preset | Cycle | Three-quarter | Feet close-up |
| --- | ---: | --- | --- |
| Left ankle controller stopped | 1 | [Full view](visual/kill-left-001-default.png) | [Ankles and plates](visual/kill-left-001-feet.png) |
| Left ankle controller stopped | 41 | [Full view](visual/kill-left-041-default.png) | [Ankles and plates](visual/kill-left-041-feet.png) |
| Left ankle controller stopped | 260 | [Full view](visual/kill-left-260-default.png) | [Ankles and plates](visual/kill-left-260-feet.png) |
| Right ankle controller stopped | 1 | [Full view](visual/kill-right-001-default.png) | [Ankles and plates](visual/kill-right-001-feet.png) |
| Right ankle controller stopped | 41 | [Full view](visual/kill-right-041-default.png) | [Ankles and plates](visual/kill-right-041-feet.png) |
| Right ankle controller stopped | 260 | [Full view](visual/kill-right-260-default.png) | [Ankles and plates](visual/kill-right-260-feet.png) |
| Both ankle controllers stopped | 1 | [Full view](visual/kill-both-001-default.png) | [Ankles and plates](visual/kill-both-001-feet.png) |
| Both ankle controllers stopped | 41 | [Full view](visual/kill-both-041-default.png) | [Ankles and plates](visual/kill-both-041-feet.png) |
| Both ankle controllers stopped | 260 | [Full view](visual/kill-both-260-default.png) | [Ankles and plates](visual/kill-both-260-feet.png) |
| Lower peak, more support | 1 | [Full view](visual/tradeoff-001-default.png) | [Ankles and plates](visual/tradeoff-001-feet.png) |
| Lower peak, more support | 41 | [Full view](visual/tradeoff-041-default.png) | [Ankles and plates](visual/tradeoff-041-feet.png) |
| Lower peak, more support | 260 | [Full view](visual/tradeoff-260-default.png) | [Ankles and plates](visual/tradeoff-260-feet.png) |

[Landing at 1280 × 720](visual/landing.png) · [Landing at 390 × 844](visual/mobile-390.png) · [Live QNX workbench](visual/live-workbench.png) · [Planar fallback](visual/webgl-disabled.png) · [Final camera shot list](../../../docs/22-video-shot-list.md)

## Verification

| Gate | Result | Receipt |
| --- | --- | --- |
| T26 SSH | PASS. All 35,200 native commands and 130 terminal states reproduced. | [SSH equivalence](native/t26-stdio/equivalence.json) |
| T26 authenticated TCP | PASS. All 35,200 commands and 130 terminal states reproduced. | [TCP equivalence](native/t26-tcp/equivalence.json) |
| T30 | PASS. Four recorded presets retained their native cycle values, fault boundaries, shared start and peak measurements. | [Replay tests](regression/t30-t31.txt) |
| T31 | PASS. Windows and Ubuntu produced identical 3,286,236-byte pages. Offline replay generated zero HTTP requests. Keyboard, 390 px, print and planar fallback passed. | [Build hashes](regression/replay-builds.txt) · [Offline browser](browser-offline.json) |
| T32 | PASS. Across 200 sampled frames, maximum sagittal endpoint error was below 5 × 10⁻¹⁶ m and maximum force vector error below 1.2 × 10⁻¹³ N. Measured contact origins matched exactly. | [Rendered geometry](visual/browser-results.json) |
| T33 | PASS. The five trajectories reproduced all 1,300 original observations and five terminal states. | [Reconstruction](regression/t33.txt) |
| T34 | PASS for receipt integrity. The original paired-device read and native log match their committed bytes. The original test supplied the live staleness determination. | [Checksum comparison](native/t34-checksums.json) |
| T35 | PASS. Both camera presets at cycles 1, 41 and 260 of all four recordings. All 48 foot tags were in frame without overlap, all 912 arrow samples and 3,072 ring samples were visible. No rail or frame intervened on the 2,160 leg and foot rays. | [Camera rays and screen results](visual/t35-visibility.json) |
| Fault caption and pulse | PASS. On playback the affected ring expanded once and returned to its resting size. The opposite ring retained its radius. The caption expired after about two seconds. | [Timed samples](visual/browser-results.json) |
| Browser console | PASS locally. The normal public and offline checks collected every console message. Their logs and page-error lists are empty. | [Public views](browser-motion.json) · [Offline and workbench](browser-offline.json) |
| Hosted performance, console and size | PASS on Ubuntu at `ce4ef24`. The 1280 × 720 browser rendered 55 frames in 1.8001 s, or 30.55 fps, with Cinematic enabled on Mesa llvmpipe. The local desktop rendered 60.0 fps. The 3,286,236-byte replay is below the 6 MB limit. Hosted public console messages, warnings and errors were empty. | [Hosted receipt](visual/ci-playback.txt) · [Passing CI run](https://github.com/APReddy-AutoBotz/ReGain/actions/runs/47346088223) |
| Interactive transfer | PASS. Both browser simulations use the same 3D component. Poses, status, contact origins, all three world-force components and resultants agreed with the existing worker. | [104 sampled frames and fallback](regression/browser-transfer.txt) |
| Live capture | PASS. The workbench verified QNX 8.0.0 and its executable digest. Both ankles received approval and the ordinary transfer completed. | [Run receipt](visual/live-workbench.json) |
| Host regression and links | PASS. All 84 host tests and all 143 local link checks passed. | [Host suite](regression/host-regression.txt) · [Link audit](links.json) |

The camera test casts rays through the rendered scene at 19 positions along each measured arrow and 64 around each ankle ring. It evaluates the actual transparent-pass draw order and records opaque anatomy in front of an annotation separately. Each at-foot tag has an in-viewport projected ray and a DOM rectangle check. The rail and frame checks sample each thigh, shin and foot at five positions and three lateral offsets. The reported clearance covers the requested views and frames. Manual orbit and Cinematic mode allow other sightlines. Body shape, joint markers and sideways spacing remain illustrative in this planar simulation.

## Commands and checkpoints

The following commands ran from the prepared checkout. The test runners used the repository's Python environment, Playwright and Edge. The two native processes used the owner's existing signed-in guest.

| Command | Exit | Evidence or outcome |
| --- | ---: | --- |
| `gh pr merge 20 --merge --match-head-commit eda336dd1cb62fa7ae9195037f3a2198d82b3c44`; `git fetch origin main`; `git merge-base --is-ancestor eda336d origin/main`; `git switch -c codex/visual-polish` after fast-forwarding local main | 0 each | Branch is rooted at the verified merge. |
| `python -B -m unittest discover -v`; `python -B -m unittest -v studio.test_recorded_replay`; `python -B scripts/reconstruct-replay-poses.py --check --output evidence/final/20261204-poses` | 0 each | [Host and replay receipts](regression/report.md) |
| `python -B scripts/build-replay-site.py`; `python -B scripts/build-motion-site.py runs/polish-public` with the prepared compiler and linker | 0 each | [Complete-page hashes](regression/replay-builds.txt) |
| `python -B scripts/check-public-links.py runs/polish-public` | 0 | [Link coverage](links.json) |
| `node scripts/check-rehab-browser.cjs http://127.0.0.1:8798/ evidence/final/20261204-polish/visual` | 0 | Images, T32, T35, fault timing, local FPS, size and fallback |
| `node scripts/check-motion-browser.cjs http://127.0.0.1:8798/`; `node scripts/check-transfer-lab.cjs http://127.0.0.1:8798/` | 0 each | Public controls, links, console and interactive transfer fidelity |
| `node scripts/check-replay-browser.cjs http://127.0.0.1:8799/ evidence/final/20261204-polish/offline`; `node scripts/capture-live-lab.cjs http://127.0.0.1:8803/ evidence/final/20261204-polish/visual` | 0 each | Local workbench, file replay and native screenshot |
| `python -B -m experiments.role_equivalence` once per transport with the existing study configuration | 0 each | [Full arguments, durations and exits](native/commands.jsonl) |

The first local visibility check exited 1 on the cycle 41 left ankle. Adjusting the viewing angle and moving the ring to the outside of its joint cleared the sightline. The first hosted benchmark rendered 28.0 fps and exited 1. Single-sample rendering, an opaque floor with baked shadows and one contact-shadow draw per foot reduced the cost. A later hosted console check caught Chromium's software WebGL fallback stalling on a GPU readback. The composited SwiftShader driver ran without the console warning but rendered 17.2 fps. The hosted desktop OpenGL run then used Xvfb and Mesa llvmpipe for WebGL and compositing. All console messages were collected throughout. [SwiftShader measurement](https://github.com/APReddy-AutoBotz/ReGain/actions/runs/47345291684) [Initial performance run](https://github.com/APReddy-AutoBotz/ReGain/actions/runs/47343620418) · [Driver warning](https://github.com/APReddy-AutoBotz/ReGain/actions/runs/47344656092)

The live-capture retry on the already completed workbench at port 8799 exited 1 because its run controls were locked. The final capture on the idle workbench at port 8803 exited 0 and completed 260 samples and 1,040 solver steps.

The owner reviews the captures and chooses the final video views. PR #21 stays open for that review.
