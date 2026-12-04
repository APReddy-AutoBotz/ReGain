# ReGain | Recording script

Target running time **2:48**. Record the shots as separate takes. Use English narration and matching captions. Keep the **Simulation only** label, units, and source labels in frame. Record only the console, the project and the operator's voice. Set captions using the recorded values after checking the export.

## Before recording

Use the prepared Windows checkout and its QNX guest. Bring up the native workbench and the offline page in separate browser tabs. From PowerShell at the checkout root:

```powershell
.\.venv\Scripts\python.exe -B -m studio.guest check
.\regain.cmd
```

The first command should return `online: true`, `QNX`, version `8.0.0` and the verified executable digest in JSON. When the launcher opens the browser, use a second PowerShell window in the same checkout for the remaining commands. Open `site/index.html` from disk in the second tab. Get the guest console signed in off camera. At its ordinary shell prompt run `uname -srm` and expect `QNX 8.0.0 x86pc`. [Target probe](../docs/qnx8-api-ref.md) · [Guest check](../studio/guest.py) · [Build and provisioning](19-two-prosthesis-preview.md#reproduce-on-the-prepared-installation)

| Time | What to show and do | Narration / English captions |
| --- | --- | --- |
| 0:00–0:15 | **Live.** Place the guest console showing `uname -srm` beside **Live experiment**. Choose **Two prostheses (preview)**, **Right to left**, **X2 · Opposite-foot load**, **0 m/s**, **Ramp to passive under supervision**, **50 ms**. Select **Run experiment**. Show the **Weight shift** viewport, **LIVE · QNX TARGET**, and initially **APPROVED** on both sides. Let this ordinary run complete. [Live controls and measured run](../evidence/v2/20261201-stage-e/report.md) | “These two virtual ankles have separate controllers running on QNX. Each time the body shifts weight, the supervisor checks both commands before the simulator can move.” |
| 0:15–0:40 | Keep the planar model visible, labelled **Simulation only**. Overlay “In one study of 11 prosthetic foot users who answered a questionnaire, 45% changed their activities because they might fall.” Give the source title underneath. [Fogelberg et al., questionnaire results](https://doi.org/10.1097/JPO.0000000000000102) | “People who use prostheses describe changing everyday activities when they feel unsure of their footing. We built a place where an engineer can ask what happens to the load on the other foot when one controller goes silent.” |
| 0:40–1:30 | **Live.** Select **Reset run**. Recheck the same controls as the opening take, then **Run experiment**. Once both statuses show **APPROVED**, press **Stop left policy** early in the transfer, near the first 120 solver steps. Keep the left and right supervisor readouts and command graph in frame. Expect left **DEGRADED_APPROVED**, a ramp to **0.0000**, right **APPROVED**, and **1040 solver steps** on completion. Choose **Download run evidence** before resetting. Hold the finished graph on screen. [Browser export readback](../evidence/v2/20261201-stage-e/browser/exports-readback.json) | “I’m stopping the left policy process. The supervisor now generates a fresh command for the left ankle each cycle, bringing it down to zero. The right ankle still has to earn approval on every cycle. Both decisions affect the model.” |
| 1:30–2:00 | **Recorded.** Open the **Left ankle controller stopped** preset in the standalone page. Set focus on the scrubber, press **Home**, then use the right arrow to reach the marked cycle **41**. Advance to **55** for the zero left command. Show the recording label and both peak *resultant* forces in the summary, **234.8 N → 269.8 N (+35.0 N)**. The foot-force curves themselves show the normal component. Show the sources while leaving the summary in frame if space permits. [Fault receipts](../evidence/v2/20261201-stage-d/faults/ramp-receipts.json) · [Peak resultants](../evidence/v2/20261201-stage-d/faults/physical-outcomes.md) | “Here is the recorded comparison. The same starting condition, once with both controllers running and once with the left process stopped. Even though the right controller kept running, peak force under its foot rose by 35 newtons, about 12.5 percent of the model’s body weight.” |
| 2:00–2:25 | **Recorded.** Choose **Lower peak, more support**. Show the ordinary local controller (L2) and coordinated controller (X2). In this block, the right-foot peak is **258.6 N** under L2 and **234.8 N** under X2. RMS horizontal support is **7.2931 N** and **7.3242 N**, respectively. Use the measurements command below if the on-screen display rounds those two support values together. [Selected trials](../evidence/v2/20261201-stage-d/matched/results.json) · [Combined verdicts](../evidence/v2/20261201-stage-d/matched-results.md) | “This controller reduced the peak force on the foot. The spring supporting the body supplied more force over the run, so the controller missed our combined target. An engineer needs to see both numbers before taking this design to a test rig.” |
| 2:25–2:43 | Show the README table **How ReGain uses QNX**, then the three decoded **recorded two-policy trace** markers and the paired device’s received text. Keep the recording label on the screen. [Paired trace and device reads](../evidence/sprint/20261203-pair-console/report.md) | “QNX delivers the disconnect to the supervisor. An engineer can inspect the kernel trace and read the decision through a separate diagnostic process.” |
| 2:43–2:48 | End card with **Simulation only**, the repository name and replay address. Put both clickable URLs in the video description. [Repository](https://github.com/APReddy-AutoBotz/ReGain) · [Recorded replay](https://apreddy-autobotz.github.io/ReGain/compare.html) | “Open the replay and see what changed under each foot.” |

### Commands for the recorded shots

Use the following camera settings after owner visual review. Leave the engineering overlay on for both sources. Keep the feet on the plates in frame during the staggered-stance weight shift. If the visual gate selects the planar fallback, record the existing sagittal live viewport and recorded ankle drawings.

| Take | View and camera |
| --- | --- |
| 0:00–0:15 | Live **Weight shift** viewport, **Three-quarter**, Cinematic off. This default camera views the stance at 45° from the side. Include both plates, rails, harness and live source label. |
| 0:15–0:40 | **Side**, Cinematic off. Hold the straight transverse view on the supported stance. Its section plane cuts through the near rail so the legs remain visible. |
| 0:40–1:30 | Live **Weight shift** viewport, **Feet close-up**, Cinematic off. Keep both force arrows, the L and R foot tags and their supervisor state words visible alongside the telemetry. |
| 1:30–2:00 | Recorded **Left ankle controller stopped**. Begin at cycle 1 in **Three-quarter**. Select **Feet close-up** and scrub to cycle 41 for the fault caption. Advance at **¼×** through the ramp, then show cycle 260 in **Three-quarter**. The summary gives full-run peaks. Each foot tag gives the force at the selected cycle. |
| 2:00–2:25 | Recorded **Lower peak, more support**, **Side**, at **½×**. Keep the harness pull direction and magnitude and the two run-level support summaries in view. |
| 2:25–2:48 | Switch to the recorded trace and device reads, then the public landing page. Keep the QNX recording label visible on the end card. |

From the checkout root in PowerShell, open the offline page using `Start-Process (Resolve-Path .\site\index.html).Path`. Both recorded shots use the same self-contained file. The fixed scoring window captures the peak of the total contact force, which can differ from an individual normal-force reading at the cursor. [Scoring protocol](../experiments/v2-matched-protocol.md)

The [Devpost stills](devpost-images/) show cycle 1 in **Three-quarter**, cycle 41 in **Feet close-up**, cycle 260 in **Three-quarter**, and the four recorded comparison charts. The chart cursor is at cycle 55 so the dotted fault marker at cycle 41 stays visible. To reproduce the 1600 × 900 PNGs from the self-contained player with the project's Playwright installation, run `node scripts/export-devpost-images.cjs site/index.html docs/devpost-images`.

For the trade-off take, show the two original trial records with their full precision if needed.

```powershell
$study = Get-Content -Raw .\evidence\v2\20261201-stage-d\matched\results.json | ConvertFrom-Json
$study.trials | Where-Object { $_.direction -eq 'right-to-left' -and $_.offset_m_s -eq 0 -and $_.repeat -eq 1 -and $_.arm -in 'L2','X2' } | Select-Object arm,right_peak_resultant_n,rms_support_x_n
```

For the QNX take, show the README table, then the three decoded markers from the **recorded two-policy trial**. Both ankles received ordinary approval at cycle 40. The left policy disconnected after that decision. The delivered pair for cycle 41 has left status 5 and right status 2. [Decoded trace markers](../evidence/sprint/20261203-pair-console/trace-excerpt.txt)

```powershell
Select-String -SimpleMatch '## How ReGain uses QNX' .\README.md -Context 0,12
Get-Content .\evidence\sprint\20261203-pair-console\trace-excerpt.txt
```

**Diagnostic take.** Show the actual archived output of the guest command `cat /dev/regain/status`, labelled “Recorded QNX device read · two ankle policies”. Use the following command to display only the three received lines. At cycle **35** both sides reported **ACTIVE**. At **41** and **65**, the left reported **DEGRADED** with reason **8** (disconnect), and the right still reported **ACTIVE** with reason **0**. The same session supplies the kernel trace, the device text, and the native approvals. [Device readback](../evidence/sprint/20261203-pair-console/native/device-reads.json) · [Verification](../evidence/sprint/20261203-pair-console/report.md)

```powershell
(Get-Content -Raw .\evidence\sprint\20261203-pair-console\native\device-reads.json | ConvertFrom-Json).received
```

For a fresh take with the paired manager registered, use the dedicated fixture below. It runs `cat /dev/regain/status` on the guest at each sampled cycle. It uses the fixed session name `two-diag-v2`. The ordinary browser experiment generates a different session name on each launch. [Fixture](../experiments/two_diagnostics.py) · [Guest command](../protocol/diag_guest.py)

```powershell
$take = 'runs/video-diag-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
$condition = Read-Host 'Describe the current host load'
.\.venv\Scripts\python.exe -B -m experiments.two_diagnostics $take --owner-condition $condition
if ($LASTEXITCODE -eq 0) {
    (Get-Content -Raw (Join-Path $take 'device-reads.json') | ConvertFrom-Json).received
}
```

The live button takes effect at the next available cycle. In the archived browser take the left ankle degraded at **33** and first reached zero at **46**. The controlled Stage D replay injected the fault at **41** and reached zero at **55**. Keep the actual cycle numbers with their own footage. Once the export has been saved, `.\regain.cmd --stop` shuts down the local server. [Browser take](../evidence/v2/20261201-stage-e/browser/exports-readback.json) · [Recorded experiment](../evidence/v2/20261201-stage-d/faults/ramp-receipts.json)
