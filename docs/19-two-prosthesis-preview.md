# Two prostheses (preview)

ReGain can assign both virtual ankle actuators to independent policies during a supported transfer. The workbench starts in its original one-prosthesis configuration. Choosing **Two prostheses (preview)** before starting gives each ankle its own policy state, command and supervisor result. The hips and knees keep the same model driver in every arm. The one-prosthesis G3 study remains the headline result.

## Mechanical authority

The first test asked whether changing one ankle could meaningfully alter the peak resultant force on the opposite foot while preserving the original support and posture limits. A free-pitch planar Walker completed all 20 local-impedance reference transfers and all 20 passive transfers. The measured high-minus-low pulse contrasts were positive in every ankle-by-movement cell. The table gives the range over five starting-velocity offsets and two repeats per cell.

| Movement | Commanded ankle | Opposite foot | High minus low peak force | Original criteria |
|---|---|---|---:|---|
| Right to left | Left | Right | +39.52 to +40.05 N | PASS |
| Right to left | Right | Left | +41.55 to +41.77 N | FAIL on support |
| Left to right | Left | Right | +41.55 to +41.77 N | FAIL on support |
| Left to right | Right | Left | +39.52 to +40.05 N | PASS |

Each ankle qualified in one movement. X2 therefore uses C’s original subtractive adjustment on the destination ankle. The other ankle’s continuous-load adjustment is zero. L2 uses A’s impedance rule on both ankles. X2-ablation masks the opposite foot’s continuous normal and resultant load on both sides. Passive supplies two independently approved zero commands. [Stage B sweep and signed contrasts](../evidence/v2/20261201-stage-b/report.md) · [Prospective comparison protocol](../experiments/v2-matched-protocol.md)

## Matched transfers

All 80 host-only transfers completed. X2 lowered the peak resultant on the initially loaded foot by **23.52–23.89 N against L2** and **23.50–23.86 N against X2-ablation** in each direction. The other foot’s peak rose by **1.53–1.59 N** across these comparisons. Peak horizontal support fell slightly, while RMS horizontal support increased by **0.0200–0.0311 N against L2** and **0.0132–0.0256 N against X2-ablation**. The frozen support criterion allowed an increase of at most 1e−8 N. **X2 failed the combined criterion in all 40 comparisons.** The full tables include normal excess, command variation, pitch, minimum COM height, support forces and support moment. [Host results and trade-offs](../evidence/v2/20261201-stage-c/matched-results.md)

The native matrix also completed all 80 transfers. Offline replay of QNX’s own 20,800 approved pairs matched every recorded observation, 83,200 solver substeps and all 80 final integration states exactly. The numerical values differed slightly across the Windows and QNX policy runs. Of 41,600 individual joint commands, 30,010 had different binary64 representations. The largest absolute difference was 9.64×10⁻¹⁴ normalized command. The two runtimes reached the same combined-criterion verdict in every comparison. [Native outcomes](../evidence/v2/20261201-stage-d/matched-results.md) · [Independent physics replay](../evidence/v2/20261201-stage-d/matched/reintegration.json) · [Cross-runtime comparison](../evidence/v2/20261201-stage-d/matched/cross-runtime.json)

## Native process and host boundaries

The QNX launcher creates a fixed-priority supervisor channel, two policy children and an ingress child. The supervisor binds each role using the PID from the launcher and the kernel-reported connection ID. The ingress registers the observation before it releases work to either policy. Only the ingress registration can receive a decision that authorizes physics. The supervisor holds one pending receive ID for the pair and checks the original sender and cancellation flag before delivering it. Policy processes receive acknowledgements. [Supervisor implementation](../controller/qnx/two_service.cpp) · [QNX message identity](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.getting_started/topic/s1_msg_msginfo.html) · [QNX cancellation flag](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.getting_started/topic/s1_msg_nto_mi_unblock_req.html)

The launch configuration records the study arm and movement. The version 2 READY frame identifies the two-prosthesis role set and the policy family (A for L2, C for X2, C-ablation for X2-ablation, and passive for Passive). Each DECISION names `left_ankle` and `right_ankle` separately.

Each ankle uses the existing ±0.5 command bound and 2.0/s slew rule. The optional 50 ms policy budget applies independently to each leg. A latched leg receives a fresh supervisor-approved ramp toward zero on each valid observation. The other leg still needs a current policy approval. The guest uses its monotonic clock and an absolute receive timeout. The host independently verifies the entire decision and its own deadline before advancing either ankle. [Host gate](../protocol/host_gate.py) · [QNX receive timeouts](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/t/timertimeout.html)


## Policy isolation and physical outcomes

T28 stopped a wrong-joint proposal, a duplicate and a missing proposal before cycle 41 could advance either ankle. With per-leg degradation enabled, T29 latched each faulted leg at cycle 41, reached zero by cycle 55 on the left and cycle 44 on the right, and kept the healthy leg policy-approved. An invalid observation stopped both ankles. A replacement policy could not reactivate a latched leg.

All twelve kill and hang transfers, including loss of both policies, completed in this supported model. Without a fault, X2’s window peaks were 266.51 N left and 234.81 N right. With the left policy lost, those peaks were 264.90 N and 269.83 N. With the right policy lost, they were 286.85 N and 235.17 N. Losing both raised the peaks to 288.35 N and 269.33 N. The full table gives completion, forces, horizontal and vertical support, support moment and pitch for every repeat, including early STOPs. [Individual physical outcomes](../evidence/v2/20261201-stage-d/faults/physical-outcomes.md) · [Ownership and isolation evidence](../evidence/v2/20261201-stage-d/report.md)

## Reproduce on the prepared installation

Use the pinned Windows Python environment, licensed QNX 8 SDK, project guest sign-in and loopback forwards from the existing reproduction guide. From Ubuntu in the checkout, source the SDK environment, build the original and preview targets, and provision the digest-named programs. [Host and guest prerequisites](p1-reproduction.md)

```sh
. ~/qnx800/qnxsdp-env.sh
sh scripts/build-qnx.sh
sh scripts/build-qnx-paced.sh
sh scripts/build-two-qnx.sh
python3 -B -m studio.guest login
python3 -B scripts/deploy-frozen-controllers.py --v2 --paced --diag
python3 -B scripts/deploy-frozen-controllers.py --two --diag
```

Run `regain.cmd` from Windows and choose **Two prostheses (preview)**. Select a movement and controller before launch. For the isolation demonstration, select **Ramp to passive under supervision**, start X2, and use **Stop left policy** or **Stop right policy**. The supervisor panel shows each ankle’s decision, reason and command. Download the run evidence before resetting. Selecting **Stop the run** keeps the default whole-session response to a policy loss.

For an independent measurement, use fresh output directories and describe the actual host conditions. Run the commands sequentially with the project Python environment. The native comparison and preview workbench use the two-policy executable over SSH stdio. T26 separately rechecks the one-ankle build on SSH and TCP. Each replay reads the original decision frames.

```powershell
$condition = Read-Host "Describe the current host load"
python -B -m experiments.two_matched runs/v2-host --owner-condition $condition
python -B -m experiments.two_readback runs/v2-host
python -B -m experiments.two_matched runs/v2-native --native --owner-condition $condition
python -B -m experiments.two_readback runs/v2-native
python -B -m experiments.two_compare_modes runs/v2-host runs/v2-native
python -B -m experiments.two_faults runs/v2-faults runs/v2-native --owner-condition $condition
python -B -m experiments.two_fault_readback runs/v2-faults runs/v2-native
```

The optional `--compare-host runs/v2-host` argument to `experiments.two_readback` reproduces the failed bit-for-bit cross-runtime check. The `two_compare_modes` command reports the differences across every completed transfer.

The read-only diagnostic service attaches to `/dev/regain/status` for a specified session. Its registration requires the owner’s QNX console privileges. Copy the diagnostic executable to a new root-owned directory, verify the full SHA-256 against the preview freeze, and launch it using the session identifier. The service drops to `qnxuser` after registering. The diagnostic fixture uses `two-diag-v2`. Each read includes both leg states and reasons for one sequence number. Reason 0 denotes ordinary approval, 8 denotes a disconnected peer and 11 denotes the policy budget expiry. [Two-policy executable digests](../experiments/two-native-v1.json)

An independent guest read of both private status pages matched the native decisions at cycles 35, 41 and 65. The left leg reported a disconnect at cycle 41 and stayed degraded at cycle 65. The right leg reported active at all three reads. [Captured bytes and decoded states](../evidence/v2/20261201-stage-e/status-pages/page-reads.json)

On the prepared host, `python -B -m experiments.two_diagnostics runs/v2-status --owner-condition $condition` compares the registered device output with the timed run’s decisions. Use a separate output directory and `--pages` to check the two private publications directly.

The clean-clone review exercised a default native C run and both preview policy-stop buttons. Every exported transfer contained 260 native decisions and 1,040 solver steps. [Clean reproduction and browser evidence](../evidence/v2/20261201-stage-e/report.md)

## Scope of the measurements

The force values are ground-reaction forces in a supported planar simulation. The model uses prescribed hip and knee motion, two mirrored supported transfers and five small velocity offsets. Repeats test determinism. No human or device measurements enter this study. Claims about other movements or independently varied bodies would require new model configurations, prospective authority sweeps and new held-out comparisons. Claims about hardware timing would also require measurements on that hardware.
