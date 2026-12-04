# Host regression and replay build

**PASS.** The host suite passed all 84 tests on Windows x64 with CPython 3.12.9, MuJoCo 3.3.7 and NumPy 2.5.5. The independent Ubuntu build used CPython 3.12.3 under WSL. Both builds used the same pinned, integrity-checked Three.js package. Their replay HTML and the candidate page matched byte for byte. [Host output](host-regression.txt) · [Replay sizes and SHA-256](replay-builds.txt)

Branch `codex/final-sprint`, base `c64fe1f6d9f238ba928fffc48aedf69e66e56b84`. The full suite ran against the sprint working changes. The dedicated replay tests and both independent builds were repeated against the committed renderer and page from `4aaada0`. Commands below were run from the sprint checkout. On Windows, `python` denotes the existing pinned project virtual environment. The host build used the installed NDK 28.2.13676358 Clang/LLD.

| Check | Command | Exit | Evidence |
| --- | --- | ---: | --- |
| Host policy build | `python -B -m controller.core.build_policy policy` | 0 | [Compiler and linker commands](build-policy.txt) |
| Host guard build | `python -B -m controller.core.build_policy guard` | 0 | [Compiler and linker commands](build-guard.txt) |
| Full host regression | `python -B -m unittest discover -v` | 0 | [84 tests](host-regression.txt) |
| T30 and T31 source and embedded data | `python -B -m unittest -v studio.test_recorded_replay` | 0 | [Four tests](recorded-replay.txt) |
| Windows replay build | `python -B scripts/build-replay-site.py --output runs/replay-determinism-windows.html` | 0 | [Artifact digest](replay-builds.txt) |
| Ubuntu replay build | `wsl -d Ubuntu -- python3 -B scripts/build-replay-site.py --output runs/replay-determinism-ubuntu.html` | 0 | [Artifact digest](replay-builds.txt) |
| Three-file equality | Compared the complete byte strings of both outputs and `site/index.html` in Python. | 0 | [Byte lengths and SHA-256](replay-builds.txt) |

Native execution, live screenshots, browser interactions and rendered frame-rate measurements have separate evidence.
