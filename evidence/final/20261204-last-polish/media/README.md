# Recorded QNX fallback movie

The video shows the retained `two-f-kill-left-1` run from the default Three-quarter camera. The ordinary player advances at 1× on the recorded observation timestamps with the engineering overlay enabled. At 25 fps it shows 66 frames covering cycles 1 through 260. Frame 10 captures native cycle 41 and supplies the lossless PNG poster. The VP9 stream is 1280 × 720, 2.64 s, with no audio.

## Reproduce

Run these commands in PowerShell from the repository root with Node, Playwright, Edge, FFmpeg/ffprobe and the project Python available. The commands below use the project's existing environment and a locally cached copy of the pinned Three.js tarball. Omitting `--three-archive` fetches and verifies the same package. Each render opens a fresh browser, replays the source data and encodes newly captured PNG frames.

```powershell
$env:NODE_PATH = Join-Path $env:LOCALAPPDATA 'npm-cache\_npx\31e32ef8478fbf80\node_modules'
..\.venv\Scripts\python.exe -B scripts/build-replay-site.py --three-archive runs/three-0.160.1-last.tgz --render-fallback --media-dir studio/replay/media --output site/index.html
..\.venv\Scripts\python.exe -B scripts/build-replay-site.py --three-archive runs/three-0.160.1-last.tgz --render-fallback --media-dir runs/last-polish-media-b --output runs/last-polish-media-b/replay.html
..\.venv\Scripts\python.exe -B scripts/check-fallback-builds.py studio/replay/media runs/last-polish-media-b site/index.html --output evidence/final/20261204-last-polish/media/independent-builds.json
```

The capture used Edge 158.0.4370.45 with SwiftShader, Node 24.22.1, Python 3.12.9 and FFmpeg 9.1. Both independent builds and the verification exited 0. Every decoded YUV420p frame matched across the two builds. The receipt records both clip hashes, poster hashes, source hashes and byte counts. The media manifest lists the recorded sequence number and decoded SHA-256 of each frame. Re-rendering on a different browser, font stack or encoder may produce different pixels or compressed bytes.

| Artifact | Physical bytes | SHA-256 |
| --- | ---: | --- |
| VP9 WebM | 213,201 | `a9479649cde246b4d4874019e49fcf9faedb41b63ab3f1a906efde7a7d7e45d2` |
| Cycle-41 PNG | 108,379 | `0b858e30d8cedcc47278006d248373f98ad810c4f09f96e62249d14ca72b8487` |
| Self-contained replay HTML | 3,720,513 | `345b9420726d9c35959bc8818d483dd0650af3ddce3f3698b7f545c5cf5baad6` |

The deployed comparison HTML contains one copy of each media asset, including base64 overhead. The landing page embeds that same URL. Adding the separate source WebM to the complete replay HTML gives a conservative total of 3,933,714 bytes.

With the packaged site served on port 8810, this check exited 0. On a 390 px viewport with WebGL disabled, the landing page, comparison and disconnected file each showed the cycle-41 poster, played the WebM and accepted planar scrubbing to the final cycle. The offline browser made zero HTTP requests. Each view recorded zero console messages and zero JavaScript errors.

```powershell
node scripts/check-fallback-media.cjs http://127.0.0.1:8810/ site/index.html evidence/final/20261204-last-polish/media/browser.json
```

[Per-frame manifest](../../../../studio/replay/media/manifest.json) · [Independent build verification](independent-builds.json) · [Browser verification](browser.json)
