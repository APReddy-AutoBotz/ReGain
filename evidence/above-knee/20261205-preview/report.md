# Above-knee research preview

**Host simulation research preview. Not run on QNX. Fixed brake: recorded NO-GO.**

The [48-second Side-camera clip](../../../studio/landing/above-knee.webm) shows the same nominal right-to-left transfer four times. Each arm starts from the same conditioned state, with zero velocity offset and the original 2.5 ms physics step. The first pose holds for 4.0 s, the full 2.6 s of movement plays at 1×, and the final pose holds for 5.4 s. Both holds are labelled. The controller-loss caption starts at the cycle-83 boundary, 0.820 s into each affected transfer.

| Clip start | Arm | Recorded completion | Additional flexion vs. active knee |
| --- | --- | --- | ---: |
| 0 s | K1 · Active knee | Yes | 0.00° |
| 12 s | K2 · Knee controller lost, no fallback | No | 39.55° |
| 24 s | K3 1.0×, 0 ms · Fixed brake | No | 35.50° |
| 36 s | K3 1.5×, 0 ms · Stronger fixed brake | Yes | 19.21° |

The stronger brake completed this particular transfer. The frozen feasibility gate evaluated the primary 1.0× brake across the full matrix and recorded a NO-GO. The knee angle uses the simulation's signed coordinate. Brake labels use recorded applied torque and per-step slip. The force tags and horizontal harness reaction are measured simulation outputs. [Full feasibility report](../20261205-feasibility/report.md) · [Recorded per-run measurements](../20261205-feasibility/analysis/per-run.csv)

## Screenshots

[K2 at cycle 83](k2-cycle-83.png) · [K2 at the final pose](k2-final.png) · [K3 1.0× slipping at cycle 155](k3-slip.png) · [Landing section](landing-section.png)

## Verification

Branch `codex/above-knee-preview`, from main `42fc2072989ba59aebd900e721148ea433c82392`. The original gate is `5f414dc32110d11f01a299624637e75c054136b7` and its follow-up is `0fe2e2f66721e09e08e01aafc9a252d39fecb2bf`. The tested preview implementation is `02b383d604ab1f3e194616518311c1c4d431ee7f`. All 38 introduced host-study files matched their source Git blobs. [Source comparison](source-check.json)

Commands ran from the project checkout. In the table, `E` denotes this evidence directory, `URL` denotes the built site on loopback, and `python` denotes the project Python environment.

| Check | Command | Exit | Result |
| --- | --- | ---: | --- |
| Four pose regenerations | `python -B scripts/regenerate-knee-preview.py E` | 0 | PASS. All 1,041 sampled rows, the initial and final state hash, and all 47 CSV fields matched exactly for every arm. [Hashes](pose-fidelity.json) · [Full pose sequences](poses.json.gz) |
| Above-knee T32 fidelity and clip | `node scripts/render-knee-preview.cjs` | 0 | PASS. 50 independent MuJoCo reference frames per arm. Maximum endpoint error below 4.54 × 10⁻¹⁶ m, force error below 1.14 × 10⁻¹³ N, exact contact origins. VP9 at 1120 × 630 and 50 fps, 2,400 decoded frames. Zero browser console messages. [Measurements and FFprobe](render-fidelity.json) |
| T30 / T31 recorded values | `python -B -m unittest -v studio.test_recorded_replay` | 0 | PASS. Four tests compared both representations with native artifacts. [Test output](t30-t31.txt) |
| T31 offline builds | `python -B scripts/build-replay-site.py --three-archive runs/three-0.160.1-last.tgz --output runs/knee-replay-check.html` and the same build under Ubuntu WSL | 0, 0 | PASS. Both outputs and the distributed page are 3,721,939 bytes with SHA-256 `1fcb8190d31144527e983e4b363a24004d64e4ad504895890b4b43fc2a7edf89`. The native fallback was repackaged against the shared component with `--render-fallback` (exit 0). |
| T31 offline use | `node scripts/check-replay-browser.cjs http://127.0.0.1:8853/ runs/knee-offline` | 0 | PASS. Keyboard, print, mobile, four presets, zero offline HTTP requests and zero browser console messages. [Browser receipt](offline-check.json) |
| T32 / T35 native player | `node scripts/check-rehab-browser.cjs URL runs/knee-native-visual` | 0 | PASS. Four presets, 50 geometry frames per preset and 36 visibility checks. The recorded STOP cue, keyboard controls and planar fallback passed. Playback measured 60.0 fps on this host. [Rendered geometry](native-visual.json) · [Visibility readbacks](t35-visibility.json.gz) |
| T33 / T34 preserved gates | `python -B scripts/check-knee-preview-sources.py E/source-check.json` | 0 | Archived PASS verified. The T33 receipt covers 1,300 observations, 5,200 substeps and five terminal states. The T34 receipt shows both ankles ACTIVE at cycle 8, then STALE with ages of 2,319,438,970 ns. Fresh T33 and T34 executions were **NOT RUN** under the four-run limit. [Files and digests](source-check.json) |
| Public build and links | `python -B scripts/build-motion-site.py runs/knee-public --compiler <NDK-clang++> --linker <NDK-ld.lld>` and `python -B scripts/check-public-links.py runs/knee-public` | 0, 0 | PASS. Built with installed Android NDK 28.2.13676358. All 148 links passed. [Link audit](links.json) |
| Landing and media | `node scripts/check-knee-preview.cjs URL E` | 0 | PASS. The browser presented video frames in all four arms and near the end. The page fits at 390 px. Raw console and page-error lists were empty. Complete landing, including the embedded native replay, clip and poster, was 6,128,708 bytes against an 8,000,000-byte budget. [Page and media receipt](landing-check.json) |

The first capture with forced software graphics produced four Chromium ReadPixels performance warnings and exited 1. The accepted render used Edge's default graphics driver and the same pose data. Local playback verification used presented video frames because the loopback HTTP server returned time zero after seeking. The archived native tests used their original QNX receipts. Owner review and merge are separate from these checks.
