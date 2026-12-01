# ReGain Research Studio

From the prepared Windows checkout, launch the local workbench and its browser with one command.

```powershell
F:\ReGain\regain.cmd
```

The workbench opens at [127.0.0.1:8765](http://127.0.0.1:8765/). A second launch opens the running instance. To shut down from another terminal, run `F:\ReGain\regain.cmd --stop`. Ctrl+C also closes a foreground launch and stops its active session. The guest and the owner's temporary sign-in session have independent lifetimes.

The [G5 clean-clone guide](g5-reproduction.md) covers dependency installation, rebuilding and provisioning the guest controller, and building the DLLs used by the host regression suite.

## Before the first native run

The tested installation has Windows CPython 3.12.9 in `.venv`, MuJoCo 3.3.7, NumPy 2.5.5 and the prepared Ubuntu WSL2 QEMU/KVM guest running QNX 8.0.0. The private G3 runtime contains the verified host-key pin and deployed production executable. The launcher checks the guest OS and the full executable digest. The local Windows browser accesses the UI over loopback. No online service is required. [Environment and QNX setup](11-environment-setup.md) · [Frozen runtime](../experiments/g3-runtime-v1.json)

If the target is offline, the recorded comparison remains available. Check that the prepared guest is running. Choose **Open guest sign-in** to authenticate as the virtual machine's `qnxuser` in a separate terminal, then select **Check target**. The QNX developer portal account is used for licensing and downloads. Enter the guest password only in its terminal. If another application occupies port 8765, a different unprivileged port can be selected with `regain.cmd --port 8767`. Use the same port argument with `--stop`.

## Live experiment

Choose a controller, right-foot envelope and horizontal velocity offset. **Run experiment** locks the controls and opens a fresh native session. The initial pose is explicitly labelled as a G3 recorded starting state until the new session produces measurements. Every accepted command advances four 2.5 ms MuJoCo steps. Each transfer spans 2.6 simulated seconds. The live display spaces updates for inspection. The separate G3 paced study measures 100 Hz behavior.

The viewport projects the seven Walker capsules from their MuJoCo world transforms. The labels report solver-derived ground normal forces and foot contacts. The left ankle is the controlled virtual degree of freedom. The right biological driver follows the same predetermined trajectory across arms. The model has horizontal spring-damper support and free root pitch. The **Supervisor** panel reports approved normalized actuator control, pitch and signed support. Contact phase is derived from observed foot contacts. The production QNX decision carries `UNREPORTED` for its native phase field. Host and guest durations use their respective monotonic clocks.

**Stop run** latches the independent host gate. **Inject invalid observation** sends one synthetic out-of-bounds pitch sample while preserving the true measured state in the evidence. The workbench displays the native decision and withholds physics on rejection. **Reset run** explicitly discards the displayed session and unlocks the controls. Download the ZIP first to retain its CSV telemetry, raw observations, native replies and run manifest.

## G3 comparison

Select the envelope, velocity offset and repeat. A, B and C use aligned normal-force traces, with the frozen scoring window shaded. The table reports all six controllers, including phase, passive and C-ablation. Peak resultant and normal excess use the declared transition window. Horizontal support is measured over the whole trajectory. Expand the table for saturation, termination and control bounds. The paired criteria and 100 Hz timing results have separate denominators. [Frozen protocol](../experiments/g3-protocol.md) · [Study results](../evidence/g3/20261129-native/report.md)

**Download selection JSON** exports all six aligned timelines and the digest-verified provenance. The evidence panel also links the full compressed physics CSV, matched manifest, numerical audit and paced summary.

## Verification

```powershell
.\.venv\Scripts\python.exe -B -m unittest -v studio.test_live studio.test_comparison
.\.venv\Scripts\python.exe -B -m studio.audit_exports evidence/g4/20261129-workbench
.\.venv\Scripts\python.exe -B -m studio.check_launcher --port 8766
```

The last command uses a free test port and the prepared target. It checks duplicate launch, shutdown during native operation, port release and a fresh idle restart. [G4 checkpoint](../evidence/g4/20261129-workbench/report.md)
