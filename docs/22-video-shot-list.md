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
| 0:00–0:15 | **Live.** Place the guest console showing `uname -srm` beside **Live experiment**. Choose **Two prostheses (preview)**, **Right to left**, **X2 · Opposite-foot load**, **0 m/s**, **Ramp to passive under supervision**, **50 ms**. Select **Run experiment**. Show the moving model, **LIVE · QNX TARGET**, and initially **APPROVED** on both sides. Let this ordinary run complete. [Live controls and measured run](../evidence/v2/20261201-stage-e/report.md) | “These two virtual ankles have separate controllers running on QNX. Each time the body shifts weight, the supervisor checks both commands before the simulator can move.” |
| 0:15–0:40 | Keep the planar model visible, labelled **Simulation only**. Overlay “In one study of 11 prosthetic foot users who answered a questionnaire, 45% changed their activities because they might fall.” Give the source title underneath. [Fogelberg et al., questionnaire results](https://doi.org/10.1097/JPO.0000000000000102) | “People who use prostheses describe changing everyday activities when they feel unsure of their footing. We built a place where an engineer can ask what happens to the load on the other foot when one controller goes silent.” |
| 0:40–1:30 | **Live.** Select **Reset run**. Recheck the same controls as the opening take, then **Run experiment**. Once both statuses show **APPROVED**, press **Stop left policy** early in the transfer, near the first 120 solver steps. Keep the left and right supervisor readouts and command graph in frame. Expect left **DEGRADED_APPROVED**, a ramp to **0.0000**, right **APPROVED**, and **1040 solver steps** on completion. Choose **Download run evidence** before resetting. Hold the finished graph on screen. [Browser export readback](../evidence/v2/20261201-stage-e/browser/exports-readback.json) | “I’m stopping the left policy process. The supervisor now generates a fresh command for the left ankle each cycle, bringing it down to zero. The right ankle still has to earn approval on every cycle. Both decisions affect the model.” |
| 1:30–2:00 | **Recorded.** Open the **Left policy killed** preset in the standalone page. Set focus on the scrubber, press **Home**, then use the right arrow to reach the marked cycle **41**. Advance to **55** for the zero left command. Show the recording label and both peak *resultant* forces in the summary, **234.8 N → 269.8 N (+35.0 N)**. The foot-force curves themselves show the normal component. Show the sources while leaving the summary in frame if space permits. [Fault receipts](../evidence/v2/20261201-stage-d/faults/ramp-receipts.json) · [Peak resultants](../evidence/v2/20261201-stage-d/faults/physical-outcomes.md) | “Here is the recorded comparison. The same starting condition, once with both controllers running and once with the left process stopped. Even though the right controller kept running, peak force under its foot rose by 35 newtons.” |
| 2:00–2:25 | **Recorded.** Choose **Lower peak, more support**. Show the ordinary local controller (L2) and coordinated controller (X2). In this block, the right-foot peak is **258.6 N** under L2 and **234.8 N** under X2. RMS horizontal support is **7.2931 N** and **7.3242 N**, respectively. Use the measurements command below if the on-screen display rounds those two support values together. [Selected trials](../evidence/v2/20261201-stage-d/matched/results.json) · [Combined verdicts](../evidence/v2/20261201-stage-d/matched-results.md) | “This controller reduced the peak force on the foot. The spring supporting the body supplied more force over the run, so the controller missed our combined target. An engineer needs to see both numbers before taking this design to a test rig.” |
| 2:25–2:43 | Show the README table **How ReGain uses QNX**. Cut to the decoded **recorded one-policy trace** and its disconnect marker. Then show the device read with the source label from the diagnostic take below. [Trace excerpt](../evidence/p1/20261201-trace/capture-01/excerpt.txt) · [One-policy device read](../evidence/p1/20261201-diagnostics/t19-01.json) | “QNX delivers the disconnect to the supervisor. An engineer can inspect the kernel trace and read the decision through a separate diagnostic process.” |
| 2:43–2:48 | End card with **Simulation only**, the repository name and replay address. Put both clickable URLs in the video description. [Repository](https://github.com/APReddy-AutoBotz/ReGain) · [Recorded replay](https://apreddy-autobotz.github.io/ReGain/) | “Open the replay and see what changed under each foot.” |

### Commands for the recorded shots

From the checkout root in PowerShell, open the offline page using `Start-Process (Resolve-Path .\site\index.html).Path`. Both recorded shots use the same self-contained file. The fixed scoring window captures the peak of the total contact force, which can differ from an individual normal-force reading at the cursor. [Scoring protocol](../experiments/v2-matched-protocol.md)

For the trade-off take, show the two original trial records with their full precision if needed.

```powershell
$study = Get-Content -Raw .\evidence\v2\20261201-stage-d\matched\results.json | ConvertFrom-Json
$study.trials | Where-Object { $_.direction -eq 'right-to-left' -and $_.offset_m_s -eq 0 -and $_.repeat -eq 1 -and $_.arm -in 'L2','X2' } | Select-Object arm,right_peak_resultant_n,rms_support_x_n
```

For the QNX take, open the README’s source table and isolate the actual fault marker. In the terminal output the marker reads `ReGain entered DEGRADED last_seq=41 reason=8`. This capture comes from the one-ankle policy failure.

```powershell
Select-String -SimpleMatch '## How ReGain uses QNX' .\README.md -Context 0,12
Select-String -SimpleMatch 'ReGain entered DEGRADED' .\evidence\p1\20261201-trace\capture-01\excerpt.txt
```

**Diagnostic take.** Use the paired device shot only after the owner has registered its session-bound manager and successfully run the paired test. The regular browser experiment picks a different session ID on every launch. Run the dedicated fixture so the manager and both ankles share `two-diag-v2`. This command invokes the actual guest `cat /dev/regain/status` at the measured cycles. It writes to a fresh directory on every take.

```powershell
$take = 'runs/video-diag-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
$condition = Read-Host 'Describe the current host load'
.\.venv\Scripts\python.exe -B -m experiments.two_diagnostics $take --owner-condition $condition
if ($LASTEXITCODE -eq 0) {
    (Get-Content -Raw (Join-Path $take 'device-reads.json') | ConvertFrom-Json).received
}
```

Show the received text. At cycle **35** expect both sides **ACTIVE**. At **41** and **65** expect **left_state=DEGRADED** and **right_state=ACTIVE**. The recorded private-page study observed left reason **8**. The device test accepts **8** (disconnect) or **11** (budget expiry) according to the actual take. [Fixture and assertions](../experiments/two_diagnostics.py) · [Guest read command](../protocol/diag_guest.py) · [Independent private-page readback](../evidence/v2/20261201-stage-e/status-pages/page-reads.json)

If direct paired registration or readback is unavailable, show the successful **recorded one-policy device read**. Label it “Recorded QNX device read · one policy”. The following command displays the archived `cat /dev/regain/status` snapshot at sequence **20**, **ACTIVE**, **20 approvals**, **0 degraded**. [One-policy result](../evidence/p1/20261201-diagnostics/t19-01.json)

```powershell
(Get-Content -Raw .\evidence\p1\20261201-diagnostics\t19-01.json | ConvertFrom-Json).snapshot | Format-List
```

The live button takes effect at the next available cycle. In the archived browser take the left ankle degraded at **33** and first reached zero at **46**. The controlled Stage D replay injected the fault at **41** and reached zero at **55**. Keep the actual cycle numbers with their own footage. Once the export has been saved, `.\regain.cmd --stop` shuts down the local server. [Browser take](../evidence/v2/20261201-stage-e/browser/exports-readback.json) · [Recorded experiment](../evidence/v2/20261201-stage-d/faults/ramp-receipts.json)
