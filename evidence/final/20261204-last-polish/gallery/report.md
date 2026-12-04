# Devpost gallery

On `codex/last-polish` (base `568e7c7`), the recorded player supplied four [1600 × 900 PNGs](../../../../docs/devpost-images/). Each file is a native-resolution browser screenshot at device scale factor 1. Images were inspected together for framing and readability. The page supplied all visible text.

| Still | Recorded selection |
| --- | --- |
| [Start](../../../../docs/devpost-images/01-start-three-quarter.png) | Cycle 1, **Three-quarter**. Both native approvals are visible. |
| [Fault](../../../../docs/devpost-images/02-controller-stopped-feet.png) | Cycle 41, **Feet close-up**. The fault caption appears above the L and R tags. |
| [End](../../../../docs/devpost-images/03-end-three-quarter.png) | Cycle 260, **Three-quarter**. Left remains degraded and right approved. |
| [Comparison](../../../../docs/devpost-images/04-comparison-charts.png) | Dotted cycle-41 marker, cycle-55 cursor, matched baseline and interrupted run. All four charts fit on screen. |

The chart image uses the player's two-column export layout. Its solid cursor marks cycle 55, where the left command is zero. The separate dotted marker identifies the fault throughout all four plots. The chart lines distinguish measurements with labels and line patterns. The supervisor bands also name their states. [Capture values, selected states, image hashes and empty browser console](manifest.json)

From the checkout with the project's installed Playwright and Microsoft Edge, these commands exited 0.

```powershell
python -B scripts/build-replay-site.py --capture-source --three-archive runs/three-0.160.1-last.tgz --output runs/last-polish-gallery.html
node scripts/export-devpost-images.cjs runs/last-polish-gallery.html docs/devpost-images
```
