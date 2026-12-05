# Live take log · 5 December 2026

Every attempt used the local paired workbench. The operator signed into QNX off camera. Each successful recording captured pixels from the dedicated workbench and guest-console windows simultaneously. The console command was `uname -srm`; it returned `QNX 8.0.0 x86pc` in the same authenticated session. No take contains the sign-in.

| Take | Recorder exit | CPU at start | Free RAM (KiB) | Result |
| --- | ---: | ---: | ---: | --- |
| [01](take-01/receipt.json) | 1 | 24% | 1,052,668 | Guest-console window did not open. No run started. |
| [02](take-02/receipt.json) | 1 | 42% | 2,202,892 | Guest answered. FFmpeg rejected the capture statistics interval. No run started. |
| [03](take-03/receipt.json) | 1 | 34% | 2,481,584 | The console handle identified a hidden pseudoconsole. Frame capture failed before the run. |
| [04](take-04/receipt.json) | 0 | 19% | 2,386,712 | Complete, 1,049 frames. Left degraded at interval 9 and reached zero at 11. Operating the fault button scrolled part of the viewport out of frame. |
| [05](take-05/receipt.json) | 0 | 42% | 2,438,764 | Complete, 997 frames. Left degraded at 132 and reached zero at 136. Stable viewport, earlier fault relative to the narration. |
| [06](take-06/receipt.json) | 0 | 27% | 2,523,968 | Selected, 914 frames. Left degraded at 163 and reached zero at 166. The change to Feet close-up coincides with the narrated stop. Both supervisor states and guest identity stay visible. |

All three complete runs used two prostheses, X2, right-to-left, zero offset and the 50 ms policy budget, with the supervised ramp enabled. Every run completed 1,040 physics steps and all 260 right-ankle decisions were APPROVED. Each take directory contains its original local `raw.mkv` and its own `export.zip` obtained through Download run evidence. [Hashes, independent export checks and selected edit](selected.json)

The live edit uses frames 132 through 851 inclusive of take 06, a continuous 24.0 seconds at 1×. The recording shows three-quarter first and feet close-up after the actual stop. The independent audit decoded each output frame, checked timestamps against the 30 Hz schedule within 1.1 ms, and found zero dropped output frames in FFmpeg's counters across all three takes. Windows Graphics Capture delivers changed window surfaces. The application polls its native feed every 240 ms during a run, so successive 30 fps pictures can legitimately show the same observation.

The workbench used an isolated app window with notifications disabled and a scale factor of 1. The capture boundaries excluded browser chrome, the Windows taskbar, desktop and unrelated windows. System-wide scaling was 125%. Focus Assist and the user's other applications were left as found. Each receipt records the capture viewport, wall times and host measurements.

`python -B -m protocol.diag_guest read` exited 1 because this guest had no registered status device. The diagnostics scene uses the archived paired device reads, with “Recorded QNX device read” on screen. [Original device evidence](../../evidence/sprint/20261203-pair-console/native/device-reads.json)

## Reproduction

Run the repository's guest sign-in and live workbench first. From the repository root with Playwright on the Node module path, use `node video/capture-live.cjs http://127.0.0.1:8860/ take-NN` with a fresh numeric directory for each attempt. The recorder refuses to overwrite an existing attempt.

For this edit, `python -B video/audit-takes.py take-06 --in-frame 132 --frames 720` exited 0. It read each ZIP, checked the left-side disconnect and ramp as well as all 260 right-side approvals, and verified each local recording against its receipt.
