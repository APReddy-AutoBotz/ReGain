# Recorded comparison acceptance

On December 3, the four presets passed T30 and T31. The original native measurements are from the [paired study](../../v2/20261201-stage-d/matched-results.md) and [fault trials](../../v2/20261201-stage-d/faults/physical-outcomes.md). Both views serve the same generated HTML. A guest is required only for the live workbench modes.

| Preset | Right-foot peak resultant, reference → comparison | First degraded cycle |
| --- | ---: | ---: |
| Left policy killed | 234.81377 → 269.82529 N | 41 |
| Right policy killed | 234.81377 → 235.16941 N | 41 |
| Both policies killed | 234.81377 → 269.33334 N | 41 |
| Lower peak, more support (L2 → X2) | 258.57519 → 234.81377 N | No fault |

All five unique runs share integration-state digest `15cf9998eaf4d9e723eeaaa65c37e6dd38dcca6e9c4afd93a4c7e79bb4f7f828`. In the fourth preset, RMS horizontal support increased from 7.29310 to 7.32422 N. Peak force uses all observed solver steps in the specified scoring window. The charts show pre-command measurements at native cycle boundaries and the decision for the ensuing interval.

The fault archives retained foot loads and native decision frames. They omitted per-cycle horizontal support. The [reconstruction](../../../scripts/reconstruct-replay-substeps.py) used the measured initial state and native commands and matched every recorded observation, the published trial metrics, and all three terminal state digests across 780 cycles and 3,120 solver steps. Its gzip outputs reproduced byte for byte. The two unfaulted runs use the original solver CSV. Each preset links to the input files and displays their SHA-256 values.

| Verification command from the checkout | Exit | Observed result |
| --- | ---: | --- |
| `python -B -m unittest discover -v` with the pinned host environment | 0 | [83 host tests passed](host-regression.txt), including the existing live workbench tests. |
| `python -B -m unittest studio.test_recorded_replay` | 0 | Four tests. Independent checks cover every cycle, native frames, published peaks and initial state. A real early STOP and unequal initial states exercise the limits of comparison. |
| `python scripts/build-replay-site.py` on Windows, then a separate Ubuntu build and binary comparison | 0 | Byte-identical HTML, SHA-256 `fce9e186ca163e9fd3d03488b3a585ce50e8136913218d2ed7ba42e900a35a29`. |
| `node scripts/check-replay-browser.cjs http://127.0.0.1:8789 evidence/sprint/20261203-replay` using the existing Playwright install | 0 | [Browser results](browser.json). The workbench link opened the replay. All four presets worked from a local file with networking disabled. Arrow keys, Home and End selected the expected values. The 390 px view fit and the print rendering produced a PDF. |

[Desktop capture](replay-desktop.png) · [Mobile capture](replay-mobile.png) · [Fidelity tests](../../../studio/test_recorded_replay.py) · [Self-contained replay](../../../site/index.html)

T26 was not rerun in this sprint. The controller, protocol, simulation implementation and frozen inputs are unchanged. The existing native [SSH and TCP equivalence checks](../../v2/20261201-stage-e/report.md) remain the applicable results.
