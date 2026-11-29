# G5 clean-clone release review

**November 29, 2026 · T12 PASS.** A fresh public Git clone built both QNX controllers, ran the workbench against the licensed QNX 8.0.0 guest and reproduced the frozen G3 measurements. The reviewed workbench is `codex/g4-workbench` at `bc74f5df0721acc37793c53a18b4251cbbc28d66`. The G5 branch is `codex/g5-release-review`. Commit `913804fe84666ba7f3de57f44348424ff4431130` contains the reproduction guide and digest-checked guest deployment utility. [Reproduction guide](../../../docs/g5-reproduction.md) · [20.6-second workbench recording](workbench.webm)

## Fresh execution

| Check | Result |
|---|---|
| Clean setup | Cloned from public GitHub into an empty Windows directory. Created a new CPython 3.12.9 environment with user-site packages disabled. Installed nine pinned wheels, including MuJoCo 3.3.7 and NumPy 2.5.5. Dependency check passed. [Wheel names and hashes](wheels.json) |
| Native rebuild and cold deployment | QNX GCC 12.2.0 rebuilt the production and paced x86-64 executables. Both SHA-256 digests matched the G3 freeze. After a guest reboot, installed both through the authenticated, host-key-pinned local SSH session. A second deployment from the fetched G5 commit verified both copies. [Build record](native-build.json) · [First deployment](deploy.txt) · [Repeat](deploy-repeat.txt) |
| Live control | Restricted envelope, C, zero velocity offset. QNX returned 260 bound approvals. The host applied each approved ankle command for four MuJoCo steps. The run completed 1,040 steps in 2.600 simulated seconds and the guest channel exited 0. Both foot-force series and the applied command matched G3 at all 260 control boundaries. Maximum time disagreement was 4.06 × 10⁻¹³ s. [Native requests and physics](full-run.zip) · [Numerical readback](readback.json) |
| Fault handling | A separate browser run injected an invalid pitch observation. The independent native supervisor returned `STOP / INVALID_OBS` at sequence 7, with no ankle command. Physics stayed at step 24. [Fault download](fault-run.zip) |
| G3 view and export | The selected condition showed all six arms, 1,041 samples per arm, 40/80 comparisons and both timing pools. The browser selection download matched the data loaded from the G3 evidence. [Browser export](comparison-export.json.gz) |
| Launch lifecycle | A second clean-clone instance passed two launches on an unused port. Starting twice reused the instance, active shutdown exited 0, and a restart returned an idle session with empty history. [Launcher receipt](launcher-check.json) |
| Regression | The first clean run returned exit 1 with 20 errors because the Windows policy and guard test DLLs were absent. After building both from source with the installed Clang/LLD toolchain, all 67 tests passed in 21.899 seconds. The reproduction guide now includes both builds. [Regression output](regression-after-build.txt) |

The run used an existing licensed QNX SDK and a previously provisioned QSTI on WSL2/QEMU/KVM. Ubuntu initially failed to start with `Wsl/Service/CreateInstance/E_FAIL`. Restarting Ubuntu alone did not restore its offline disk. Following owner approval, Docker was stopped gracefully, WSL restarted, and the existing PostgreSQL container restored and checked for readiness. The guest booted from its existing overlay. A fresh SDK install, first-time license registration, initial QSTI creation and reproduction on a second physical host were **NOT RUN** in G5. [Build and retry log](native-build.json) · [Target setup worksheet](../../../docs/qnx8-api-ref.md)

## Independent check of G3

On the clean host, the metric audit, MuJoCo reintegration and paced audit produced three files byte-identical to the archived outputs. Reintegration covered 140,800 solver steps including conditioning, 120 scored transfers, 60 repeat pairs and 80 paired contrasts. The timing readback covered all 1,560 scheduled releases and recalculated 88 distributions. The inputs were the original G3 target records. Fresh G5 target execution is identified in the table above. [Commands, exit codes and digests](g3-readback.json) · [Frozen G3 results](../../g3/20261129-native/report.md)

| Recorded outcome | Result |
|---|---|
| Combined mechanical criterion | **FAIL overall**, 40/80 pairs met every rule. C passed against mirroring and the phase reference across both envelopes. C required more peak horizontal support than local active and C-ablation. Nominal peak-force reductions against those two arms also missed the frozen threshold. |
| Every scheduled release within 10 ms | **FAIL**. Idle 724/780 on time, host cycle p99 11.626 ms. Loaded 525/780 on time, host cycle p99 13.170 ms. Each pool recorded zero hard watchdog timeouts. |

Force is reported in newtons for a supported planar virtual transfer with a fixed biological driver. External support is part of the outcome. The workbench displays phase from MuJoCo contacts. The native phase field remains `UNREPORTED`. These results establish neither clinical benefit nor a hard real-time guarantee. [Frozen protocol](../../../experiments/g3-protocol.md)

## Release review

- **Public access and source.** Anonymous GitHub access identified the public repository and MIT license. The fetched README, license, launcher and G3/G4 gate reports matched their Git blobs at the reviewed SHA. The README maps native IPC, supervisor decisions, scheduling and the host physics gate to source. [Public verification](public.json) · [QNX source map](../../../README.md)
- **Assets and dependencies.** The upstream Walker MJCF, its three included XML files and the Apache-2.0 license matched pinned DeepMind sources byte for byte. The project retains the upstream license and attribution. Original ReGain materials use MIT. The dependency receipt lists wheel versions, hashes, license labels and distribution notices. QNX tools and the guest image remain separately licensed installation prerequisites. [Model provenance](../../../docs/model-provenance.md) · [Wheel inventory](wheels.json) · [QNX licensing](https://qnx.software/en/developers/get-started/qnx-everywhere/licensing)
- **Tracked contents and links.** The workbench SHA contained 487 tracked files. The review inspected 509 objects including expanded archives and checked 363 distinct relative Markdown link pairs. The selected path, binary-signature and credential-pattern checks returned zero findings. Every checked link resolved. This check covers the selected revision's tracked contents. [Inventory and check scope](inventory.json) · [Review script](review-candidate.py)
- **Footage.** The silent 1280 × 900 recording shows the live native transfer in progress, its completion and the recorded G3 comparison. It uses 84 timed browser viewport captures from the session, encoded as a 20.583-second VP8 clip. Browser playback decoded distinct frames at 0.25, 8 and 19.583 seconds. [Recording](workbench.webm) · [Capture timings](capture.json) · [Playback check](playback.json) · [Download hashes](SHA256SUMS)
- **Scope and owner decisions.** Engineering review and T12 passed for the prepared installation. Kernel trace T14 remains **BLOCKED** by guest privilege. Optional T13, T18, T19 and T21 are **NOT RUN**. G6 remains open for owner eligibility and category confirmation, the public YouTube video, selection of the submission revision, submission and receipt. [Submission worksheet](../../../docs/10-hackathon-submission.md) · [Official rules](https://qnx.devpost.com/rules)

## Reproduction command results

| Command in the clean checkout | Exit |
|---|---|
| `git clone --branch codex/g4-workbench https://github.com/APReddy-AutoBotz/ReGain.git F:\ReGain-G5-clean`, create isolated venv, install locked wheels, `python -m pip check` | 0 each |
| `sh scripts/build-qnx.sh` and `sh scripts/build-qnx-paced.sh` after restoring Ubuntu | 0 each |
| `python3 scripts/deploy-frozen-controllers.py --paced` on the prepared local guest connection | 0 on initial install and repeat |
| `regain.cmd --port 8775 --no-browser` | Live instance started and served the run. The review instance was left open. |
| `python -B -m controller.core.build_policy policy` and `python -B -m controller.core.build_policy guard` | 0 each |
| `python -B -m unittest discover -v` | 1 on first clean attempt, 0 after building the test libraries |
| `python -B -m studio.check_launcher --port 8776` | 0 |
| `python -B -m studio.audit_exports runs/g5` | 0 |
| Recorded G3 audit, offline reintegration, paced audit and quantile verification | 0 each. [Exact invocations](g3-readback.json) |

The online checks fetch public Git and upstream license/model files during setup and review. Native control and the browser-to-workbench connection run locally. Owner review precedes any merge or submission.
