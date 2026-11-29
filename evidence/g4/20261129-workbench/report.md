# G4 workbench review · November 29, 2026

**T11 PASS. T20 PASS on the prepared Windows and QNX installation.** The browser launched a fresh native C-arm transfer, displayed the Walker geometry and measured load, and exported the observations, approvals and physics timeline. The two other browser actions exercised a real native rejection and replayed the frozen G3 comparison. [Live capture](../../../output/playwright/g4-live.png) · [Fault capture](../../../output/playwright/g4-fault.png) · [G3 comparison capture](../../../output/playwright/g4-comparison.png)

## Revision and environment

- Review branch `codex/g4-workbench`. The implementation and final display test ran at `6e400e0e1428ecc64b0ced1bf51191bb1ae387b4`. Its G3 base is `651549d635746efe9f17ca5afcdfbf1f88c09c8e`.
- Windows CPython 3.12.9, MuJoCo 3.3.7, NumPy 2.5.5, local Edge, Ubuntu WSL2 and the existing private QEMU/KVM QNX 8.0.0 target. Startup verified the guest OS and production controller SHA-256 `cde51a94a7012e8897bebed0538700bd2720b8772e2b4c536d54286d4060c365`. [Launch receipts](launcher-test.json)
- Live run `studio-43bc007e34784cf3b5a676a6ee960388` used C, the restricted right-foot envelope, and zero initial velocity offset. Its starting integration state came from G3 native passive conditioning. Every subsequent group of four 2.5 ms physics steps required fresh matching approval from the running guest. [Live export](full-run.zip)

## Verification

| Check | Measured result |
|---|---|
| T11 live experiment | 260 approvals, 1,040 physics steps, 2.600 s simulated, native channel exit 0. All seven projected capsule transforms and both ground-reaction normals came from the active MuJoCo model. |
| Live numerical readback | All 260 commands and both foot normals matched G3 C at the corresponding four-step boundaries with absolute error 0. Maximum difference in elapsed simulation time was 4.06 × 10⁻¹³ s. |
| T11 invalid sensor | The injected input was a synthetic torso pitch of 0.75 rad. QNX returned `STOP / INVALID_OBS` on sequence 3, with a null command. The host held at 8 steps. The exported request preserves the actual observation alongside the injected one. |
| T11 review and export | The selected file contains six arms × 1,041 aligned samples. Its decoded contents equal the verified G3 selection. The browser switched envelope, offset and repeat. Both terminal live ZIP files contain CSV and native JSON records. |
| T11 interaction | A keyboard Enter on the focused Run control launched the experiment. Configuration locked during operation. Desktop and 390 px views rendered, including the reduced-motion setting. The narrow G3 layout had no horizontal page overflow. |
| T20 launch | The normal Windows command opened the local UI. Two additional test launches on port 8766 reused the existing server on duplicate invocation. A stop during a native run released the port and exited 0. Relaunch started idle, verified the guest, and stopped with exit 0. |

[Numerical readback](readback.json) · [Browser text and assertions](browser.json) · [Native fault export](fault-run.zip) · [Downloaded G3 selection, losslessly compressed](comparison-export.json.gz) · [Narrow viewport](../../../output/playwright/g4-mobile.png)

## Recorded G3 result displayed

For restricted, zero offset, repeat 1, the peak right-foot resultant was 257.68 N for A, 265.36 N for B and 235.40 N for C. Corresponding RMS horizontal support was 9.092, 16.364 and 9.147 N. C met the combined criterion against B and phase in both profiles and missed it against A and C-ablation. The total was 40 of 80 pairs. The separate paced study completed 724 of 780 slots on time at idle and 525 of 780 under load. Its host cycle p99 was 11.626 ms and 13.170 ms respectively. [Frozen G3 readout](../../g3/20261129-native/report.md)

## Commands and earlier diagnostic

| Command or interaction | Exit or outcome |
|---|---|
| `F:\ReGain\regain.cmd` | Opened the workbench at `http://127.0.0.1:8765`. The review instance remains available after the run. |
| `node --check studio/static/app.js` | 0 |
| `python -B -m unittest discover -v` in the project environment | 0, all 67 passed. [Full regression receipt](host-tests.txt) |
| `python -B -m studio.check_launcher --port 8766` | 0 |
| Headed Edge with Playwright, live, synthetic fault, comparison, downloads and responsive layout | 0 |
| `python -B -m studio.audit_exports evidence/g4/20261129-workbench` | 0 |

The first browser attempt timed out waiting for READY and took zero physics steps. A standalone probe measured 12.875 s from launch to READY and then received an approval. The workbench now allows up to 35 s for startup. The production command deadline and native supervisor watchdog use the frozen values. The final UI uses the high-resolution host performance counter for round-trip duration and the native reply's QNX monotonic timestamps for guest duration. [Original startup receipt](first-attempt.zip) · [Operator guide](../../../docs/g4-workbench.md)

## Limits and next gate

These tests use a previously installed and booted licensed guest. The workbench covers one supported planar transfer with a fixed biological driver. Its live visualization is paced for inspection. The displayed contact phase comes from MuJoCo foot contacts. The production native phase field reports `UNREPORTED`. Optional degraded mode and diagnostic resource manager tests T18 and T19 were not run. G5 clean-clone reproduction and release review remain pending.
