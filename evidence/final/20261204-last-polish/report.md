# Last presentation pass

PR #21 was merged into `main` as `568e7c7abc048d0adaaa6693c1efa5978a81dcb8`. The ancestry check confirmed its second parent, `97fbca89f58f435a19be61f14f4952f6f657ce86`, before creating `codex/last-polish`. The presentation and media are at `9cc25eb`. `git diff --exit-code 568e7c7 706e4fb -- controller protocol experiments sim` exited 0.

## What the owner will see

Only the ankle supervisor state has a colour code. Approved is light grey, Degraded is amber and Stopped is red. Both force arrows have a white fill and dark outline. The at-foot tags carry L or R, the measured force and the state word. The duplicate corner labels were removed. The comparison graphics use text and neutral stroke patterns. [Cycle 41 close-up](../../../docs/devpost-images/02-controller-stopped-feet.png)

The Three-quarter camera now looks at the mannequin from 45° between the front and side axes. The rail lengths and supports in the illustrated room provide an open sightline to the legs. Side looks straight along the transverse axis, with zero camera elevation. Its section plane cuts away the near rail. If two ankle markers would overlap in projection, a short neutral leader connects a marker to its measured ankle attachment. Both arrows retain their original measured contact point, direction and scale.

## How much movement to expect

Distances were computed from the 260 retained sagittal poses of `two-f-kill-left-1`. Torso means the midpoint of the torso capsule. Each hip is the proximal thigh hinge. The hip hinge locations coincide in the planar simulation. The table excludes the illustrated sideways spacing.

| Recorded point | Maximum distance from cycle 1 | Largest distance between any two cycles | First-to-last distance |
| --- | ---: | ---: | ---: |
| Torso center | 2.077 cm at cycle 84 | 3.425 cm, cycles 84–196 | 1.398 cm |
| Left hip | 1.667 cm at cycle 83 | 2.643 cm, cycles 83–195 | 1.127 cm |
| Right hip | 1.667 cm at cycle 83 | 2.643 cm, cycles 83–195 | 1.127 cm |

The full fore–aft range was 3.226 cm at the torso center and 2.411 cm at each hip. The real shift is easiest to see by watching the foot loads alongside this small motion. [Calculation, axes, cycle indices and source hash](regression/displacement.json) · [Reproduction script](regression/measure-displacement.py)

## Owner screenshots

| Left ankle controller stopped | Three-quarter, 45° | Side, transverse | Feet close-up |
| --- | --- | --- | --- |
| Cycle 1 | [Oblique](visual/kill-left-001-default.png) | [Side](visual/kill-left-001-side.png) | [Feet](visual/kill-left-001-feet.png) |
| Cycle 41 | [Oblique](visual/kill-left-041-default.png) | [Side](visual/kill-left-041-side.png) | [Feet](visual/kill-left-041-feet.png) |
| Cycle 260 | [Oblique](visual/kill-left-260-default.png) | [Side](visual/kill-left-260-side.png) | [Feet](visual/kill-left-260-feet.png) |

[Desktop landing, 1280 × 720](visual/landing.png) · [Mobile landing, 390 × 844](visual/mobile-390.png) · [WebGL-disabled landing](visual/webgl-disabled-landing.png) · [All preset, camera and cycle checks](visual/t35-visibility.json)

| Devpost gallery, 1600 × 900 | File |
| --- | --- |
| Cycle 1, default | [Starting load](../../../docs/devpost-images/01-start-three-quarter.png) |
| Cycle 41, feet close-up | [Controller loss and supervisor takeover](../../../docs/devpost-images/02-controller-stopped-feet.png) |
| Cycle 260, default | [Final recorded pose](../../../docs/devpost-images/03-end-three-quarter.png) |
| Comparison charts | [Fault marker, load and approval histories](../../../docs/devpost-images/04-comparison-charts.png) |

[Export settings, labels and PNG hashes](gallery/manifest.json) · [Camera choices for the video](../../../docs/22-video-shot-list.md)

## Recorded fallback

The poster shows the actual cycle 41 frame. With WebGL disabled, the viewer can play the recorded left-controller-loss clip on the landing or comparison page, then use the existing planar ankle view beneath it. The self-contained replay contains the same clip and poster for offline use. It labels the video “Pre-rendered from the recorded QNX run.” The clip always depicts that recording, including when the comparison selector displays another preset.

The 1280 × 720 VP9 WebM is 213,201 bytes. All 66 decoded frames matched across two independent renders. Its SHA-256 is `a9479649cde246b4d4874019e49fcf9faedb41b63ab3f1a906efde7a7d7e45d2`. The offline HTML is 3,720,513 bytes including its media. Counting a separate source copy of the WebM as well gives 3,933,714 bytes. [Exact build command and environment](media/README.md) · [Independent frame hashes](media/independent-builds.json) · [Disabled-WebGL playback](media/browser.json) · [Committed VP9](../../../studio/replay/media/left-controller.webm)

## Gate results and commands

The workstation used the pinned project Python and existing Playwright installation. Commands below ran from the checkout. Each linked receipt records the inputs and outputs.

| Gate | Status | Command and result |
| --- | --- | --- |
| Branch prerequisite | PASS | `gh pr merge 21 --merge --match-head-commit 97fbca89f58f435a19be61f14f4952f6f657ce86`, `git fetch origin main`, `git merge-base --is-ancestor 97fbca8 main` and `git switch -c codex/last-polish` each exited 0. |
| T26 TCP | PASS | `python -B -m experiments.role_equivalence` with `--transport tcp` exited 0 after 679.492 s. The replay matched 35,200 approved commands, 140,800 substeps and 130 terminal states. [TCP equivalence](native/t26-tcp/equivalence.json) · [Exact invocation](native/commands.jsonl) |
| T26 SSH | PASS on retry | The same command with `--transport stdio` exited 0 after 1,361.099 s. The replay matched all 35,200 approved commands, 140,800 substeps and 130 terminal states. The first attempt exited 1 before the matrix completed. [SSH equivalence](native/t26-stdio-retry/equivalence.json) · [Failure and retry conditions](native/report.md) |
| Hosted performance and video verification | PASS | Ubuntu rendered 40.0 fps on the presentation commit and 32.15 fps on `706e4fb` at 1280 × 720. Both runs decoded and compared two independent VP9 renders. The latter also checked every console message with WebGL disabled. [First CI receipt](visual/ci-playback.txt) · [Hosted check on `706e4fb`](https://github.com/APReddy-AutoBotz/ReGain/actions/runs/47353516131) |
| T30 | PASS | `python -B -m unittest -v studio.test_recorded_replay` exited 0 and reproduced the retained recorded metrics and cycles. [Tests](regression/t30-t31.txt) |
| T31 | PASS | The same suite checked the embedded values. Independent Windows and Ubuntu builds reproduced the committed HTML byte for byte. Disconnecting the browser produced zero HTTP requests. [Build and browser receipts](regression/report.md) |
| T32 | PASS | `node scripts/check-rehab-browser.cjs http://127.0.0.1:8810/ evidence/final/20261204-last-polish/visual` exited 0. At 50 frames for each of four comparisons the maximum endpoint difference was below 5 × 10⁻¹⁶ m, the maximum force error below 1.2 × 10⁻¹³ N, and the contact-origin error zero. [Actual rendered geometry](visual/browser-results.json) |
| T33 | PASS | `python -B scripts/reconstruct-replay-poses.py --check --output evidence/final/20261204-poses` exited 0. All 1,300 observations and five terminal states matched. [Reconstruction](regression/t33.txt) |
| T34 | PASS on retry | Reader PID 16998430 reported both ankles ACTIVE at cycle 8, then STALE at guest age 2,319,438,970 ns after the fixture stopped its disposable supervisor. The fixture exited 0. On the first attempt the initial read already exceeded its freshness limit and the fixture exited 1. The original receipt and log passed an independent hash check. [Native commands, both attempts and retained hashes](native/report.md) |
| T35 | PASS | The browser checked 36 combinations and 72 foot tags. It tested the actual state ring and tag colours against each recorded ankle decision. Both tag words and both common force-arrow colours were checked. It cast 1,368 rays along the arrows, 4,608 on the ring contours and 3,240 against potential room obstructions along the legs and feet. A separate retained terminal STOP decision produced red rings, red bars and “Stopped” on both feet. [Visibility and palette](visual/t35-visibility.json) · [Terminal STOP](visual/browser-results.json) |
| WebGL-disabled video | PASS | `node scripts/check-fallback-media.cjs http://127.0.0.1:8810/ site/index.html` exited 0. The poster, video and underlying planar scrubbing worked on the landing, comparison and disconnected file. [Browser receipt](media/browser.json) |
| Independent video rendering and size | PASS | Two calls to `scripts/build-replay-site.py --render-fallback` and the FFmpeg decoded-hash comparison exited 0. The default packaging build validates the source, media digests and combined byte limit. [Build commands](media/README.md) |
| Devpost gallery | PASS | The browser exported four 1600 × 900 PNGs from the recorded page. The chart image retains the dotted fault marker at cycle 41. [Exporter arguments and results](gallery/report.md) |
| Public, interactive and offline browser | PASS | The public and offline browser suites exited 0 with empty console and error lists. Both interactive arms agreed with the original browser worker at all 52 sampled frames. All 143 local link checks passed. [Commands, exits and receipts](regression/report.md) |
| Host regression suite | PASS on retry | The isolated run passed all 84 tests in 102.036 s, exit 0. An earlier concurrent run exited 1 on test-peer startup. [Passing log](regression/host-regression.txt) · [First run](regression/host-concurrent-timeout.txt) · [Exact command](regression/report.md) |

Measured clearance applies to the recorded preset frames at cycles 1, 41 and 260 in the three fixed cameras. Free orbit and Cinematic mode allow other sightlines. Side is a true sagittal projection, so the limbs can overlap one another in that view. The short ankle leaders and labels preserve their identities. Two Windows builds reproduced the committed clip frame for frame. The two Ubuntu CI builds also matched each other. Ubuntu rendered a 225,812-byte clip with its installed browser, fonts and encoder; the committed Windows clip is 213,201 bytes. The cross-platform packaging check reproduced the same committed HTML and embedded assets on both hosts.

Owner visual review is pending on [PR #22](https://github.com/APReddy-AutoBotz/ReGain/pull/22).
