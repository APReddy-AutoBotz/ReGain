# Public front door

December 4, 2026. The checks ran from `codex/final-sprint` on the working tree based on `c64fe1f6d9f238ba928fffc48aedf69e66e56b84`.

| Check | Status | Receipt |
| --- | --- | --- |
| Public Pages build | PASS | The pinned MuJoCo archive passed its SHA-512 check and the installed Clang/LLD toolchain built the WASM controller. The headline reads the matched, completed comparison from the embedded replay. |
| README and public links | PASS | All 141 references checked against the checkout and built Pages tree, including file anchors. Nine previously published Pages URLs and seven pinned GitHub code, trace and source URLs also returned HTTP 200. [Local link audit](links.json) · [Hosted HEAD responses](hosted-links.json) |
| Recorded and browser labels, old links, physical-response regression | PASS | Edge 158.0.4370.45. The headline, provenance and force change were visible above the viewport on the narrow layout. Each of the seven historical query strings opened its original settings on the Exploratory page. Existing browser checks verified angles, loads, paired commands, force divergence, resource loading, controls, keyboard and mobile behavior. [Browser receipt](browser.json) |
| README structure | PASS | The 92-line README puts the recorded result first. The QNX table matched the original. All seven exploratory paragraphs retained their text. One relative script link was rebased for the new document directory. [README check](readme.json) |

The native headline is the change in peak **right-foot resultant force** in the scoring window. The browser simulator runs the portable policies and guards with a separate MuJoCo version. The links check targets the proposed Pages tree. Its network probe verifies the already published destinations.

## Reproduction on the prepared Windows host

The build, link check and browser check each exited 0. Run these commands in PowerShell from the sprint checkout. Keep the loopback server running during the browser check.

```powershell
$llvm = 'D:\Android\SDK\ndk\28.2.13676358\toolchains\llvm\prebuilt\windows-x86_64\bin'
..\.venv\Scripts\python.exe scripts/build-motion-site.py runs/frontdoor --compiler "$llvm\clang++.exe" --linker "$llvm\ld.lld.exe"
..\.venv\Scripts\python.exe scripts/check-public-links.py runs/frontdoor
..\.venv\Scripts\python.exe -m http.server 8792 --bind 127.0.0.1 --directory runs/frontdoor
```

Set `NODE_PATH` to the directory containing the installed Playwright package and run the browser check in a second terminal.

```powershell
node scripts/check-motion-browser.cjs http://127.0.0.1:8792/
```

The first sandboxed Edge launch exited 1 during Chromium crashpad pipe registration. The same headless regression succeeded with browser launch permission. [Desktop capture](../20261204-visual/landing.png) · [390-pixel layout](../20261204-visual/mobile-390.png)
