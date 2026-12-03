# ReGain Research Studio

ReGain is a QNX 8.0 simulation workbench for measuring how a prosthetic-ankle controller or its failure changes the load on a virtual body before anyone wears a device.

Try a supported weight transfer in your browser. Interrupt either ankle at a time you choose and compare its motion and foot forces with both controllers active. This browser experiment runs the portable C++ policies and guards locally. [Open the interactive simulator](https://apreddy-autobotz.github.io/ReGain/)

To see how far the loaded left ankle moves when its sensor goes silent, choose the loss time, transfer direction and additional torso load. The simulation cuts both ankle drives at the first missing reading and continues the transfer alongside a run with the sensor reporting. At the default 1.20 s cutoff, the left foot carries 262.5 N vertically. The ankle rotates up to 2.35° from its pose at signal loss over the next half-second. The largest difference from the working-sensor run is 0.45°. These values describe the simulated mechanism. [Open the ankle sensor-loss experiment](https://apreddy-autobotz.github.io/ReGain/?experiment=sensor-loss) · [Reproduce the measurements with Python and the portable controllers](scripts/reference-sensor-loss.py)

The [ankle brake experiment](https://apreddy-autobotz.github.io/ReGain/?experiment=ankle-brake) compares two failures at the same instant under the same load. Both ankle motors switch off. In one run the left hinge instantly gains a passive dry-friction brake, with a simulated torque limit of 0, 2, 4 or 8 N·m (default 4). Both runs retain the original joint damping. The comparison measures the greatest absolute rotation from the shared loss pose during the following 0.50 s, sampled every 2.5 ms. The signed difference is the braked peak minus the unbraked peak. Ground reactions can diverge after engagement. These settings characterize the virtual model. Reproduce the default pair with `python scripts/reference-sensor-loss.py --brake-nm 4` on the prepared simulation host.

In the [brake delay comparison](https://apreddy-autobotz.github.io/ReGain/?experiment=ankle-brake&delay=200), both runs use the same brake strength, load and sensor failure time. Choose a simulated engagement delay from 0 to 500 ms in 10 ms increments. Both motors stop at sensor loss. The delayed ankle remains passive until its brake reaches full capacity in a single step. The displayed delay effect is the delayed peak minus the immediate peak over the same 0.50 s. At 500 ms the brake reaches capacity at the end of observation. To reproduce the example, run `python scripts/reference-sensor-loss.py --brake-nm 4 --delay-ms 200`.

In the [gradual brake comparison](https://apreddy-autobotz.github.io/ReGain/?experiment=ankle-brake&delay=100&rise=200), the brake waits 100 ms after sensor loss and then takes 200 ms to reach its selected torque capacity. Choose a rise time of 0–500 ms in 10 ms increments. Capacity rises linearly, with the mean capacity of each 2.5 ms physics interval applied to the left joint. The reference applies full strength at the end of the same delay. Both runs use the same load and final brake setting. The difference between their peak rotations over the first 0.50 s isolates the effect of gradual engagement. The graph ends at 0.50 s even if the rise is still underway. Reproduce this pair with `python scripts/reference-sensor-loss.py --brake-nm 4 --delay-ms 100 --rise-ms 200`.

The [brake rise profile comparison](https://apreddy-autobotz.github.io/ReGain/?experiment=ankle-brake&delay=100&rise=200&profile=early&against=late) holds both runs' load, sensor loss, engagement delay, final capacity and time to full strength fixed. For elapsed rise fraction `u`, the early, even and late profiles supply fractions `2u − u²`, `u` and `u²` of the selected torque limit. At halfway they provide 75%, 50% and 25%. The solver applies the mean capacity over each 2.5 ms integration interval. The result compares maximum absolute ankle rotation from the shared loss pose over 0.50 s. These curves are simulated assumptions. Reproduce the example with `python scripts/reference-sensor-loss.py --brake-nm 4 --delay-ms 100 --rise-ms 200 --profile early --against late`.

The **Selected strength at halfway** and **Reference strength at halfway** sliders set the fraction of final brake capacity available midway through each rise, from 1% to 99%. Both brakes start at zero and first reach their shared limit at the end of the rise. The assumed curve joins two quadratic segments smoothly at halfway and reproduces the existing presets at 25%, 50% and 75%. The example uses model weight only, signal loss at 1.20 s, a 100 ms delay, and a 200 ms rise to 4 N·m. Compare the largest ankle rotation during the first 500 ms after loss, or scrub the timeline to see when the two ankles diverge. Reproduce the comparison with `python scripts/reference-sensor-loss.py --brake-nm 4 --delay-ms 100 --rise-ms 200 --profile 65 --against 35`. [Compare 65% with 35% at halfway](https://apreddy-autobotz.github.io/ReGain/?experiment=ankle-brake&delay=100&rise=200&mid=65&refmid=35)

In the **quarter-rise comparison**, set the torque capacity at 25% and 75% of elapsed rise time for each brake. A single slider fixes the halfway strength for both. Capacity changes linearly between the five points, starting at zero and reaching the shared limit at the end of the rise. Each quarter setting can meet the halfway value to create a plateau. The example uses a 100 ms delay and 200 ms rise to 4 N·m, with the same 50% halfway strength and 75% three-quarter strength in both runs. Only the first-quarter strength differs (40% selected, 25% reference). Compare maximum absolute left ankle rotation over 500 ms from the shared loss pose. Reproduce it with `python scripts/reference-sensor-loss.py --brake-nm 4 --delay-ms 100 --rise-ms 200 --profile 50 --quarters 40 75 --reference-quarters 25 75`. [Open the quarter-rise comparison](https://apreddy-autobotz.github.io/ReGain/?experiment=ankle-brake&shape=quarters&delay=100&rise=200)

In the [smooth versus straight-line comparison](https://apreddy-autobotz.github.io/ReGain/?experiment=ankle-brake&shape=smooth&delay=100&rise=200), both simulated brakes pass through the same strengths at 0%, 25%, 50%, 75% and 100% of the rise. The reference connects them with straight lines. The smooth brake uses a monotone cubic Hermite curve with zero slope at engagement and full strength. Each interior slope is the harmonic mean of the neighboring segment slopes, or zero beside a plateau. Both runs apply the mean available capacity over each 2.5 ms physics step. The default compares 40%, 50% and 75% strength after a 100 ms delay during a 200 ms rise to 4 N·m. The outcome is peak absolute left ankle rotation from the common loss pose in the next 500 ms. Reproduce it with `python scripts/reference-sensor-loss.py --brake-nm 4 --delay-ms 100 --rise-ms 200 --profile 50 --quarters 40 75 --smooth-rise`. These shapes are assumptions about the simulated brake.

## The 20-second result

In a supported transfer from right to left, we stopped the left ankle’s policy process. The QNX supervisor reduced that ankle’s command to zero while the right policy kept receiving approvals. The **right foot’s peak resultant force rose from 234.8 N to 269.8 N (+35.0 N)** in the scoring window. Open **Left policy killed** and move the cursor through the fault. The replay opens without the guest or SDK. [Recorded comparison](https://apreddy-autobotz.github.io/ReGain/compare.html) · [Offline copy to open from your checkout](site/index.html) · [Original measurements](evidence/v2/20261201-stage-d/faults/physical-outcomes.md)

## How ReGain uses QNX

| QNX feature | What ReGain uses it for | File and function |
| --- | --- | --- |
| Channels, native messages and disconnect pulses | The supervisor holds the request from the physics host, checks each ankle’s proposal and replies with a pair of decisions. A disconnect identifies the lost policy. The two-ankle controller uses a fixed-priority channel. | [`two_loop.cpp`, `main`](controller/qnx/two_loop.cpp#L274), [`two_service.cpp`, `serve`](controller/qnx/two_service.cpp#L203) |
| Receive priority and timer pulses | The one-ankle service can create a channel with or without fixed priority. The scheduling study measured inherited and fixed priorities. A monotonic timer can wake the supervisor while a policy is silent. | [`supervisor_service.cpp`, `create_supervisor_channel` and `serve_supervisor`](controller/qnx/supervisor_service.cpp#L251), [scheduling study](evidence/g2/20261129-close/scheduling/report.md) |
| Side-channel connections | The ingress and policies connect to the supervisor with `ConnectAttach` using `_NTO_SIDE_CHANNEL`. | [`native_loop.cpp`, `bind_peer`](controller/qnx/native_loop.cpp#L131), [`two_loop.cpp`, `bind`](controller/qnx/two_loop.cpp#L116) |
| Kernel send and reply timeouts | `TimerTimeout` bounds blocking in the following `MsgSend`. The caller checks the result before using the reply. | [`native_loop.cpp`, `send_request`](controller/qnx/native_loop.cpp#L123), [`two_loop.cpp`, `send_request`](controller/qnx/two_loop.cpp#L111) |
| Process isolation | The two-ankle launcher forks a policy process per ankle and a separate ingress process. The parent supervises them. | [`two_loop.cpp`, `main`](controller/qnx/two_loop.cpp#L274) |
| FIFO scheduling and affinity | Each role sets its scheduling policy and reads back its effective priority. The separate timing executable pins descendants to a common CPU for the load study. | [`native_loop.cpp`, `configure_role`](controller/qnx/native_loop.cpp#L51), [`paced_instrumentation.cpp`, `pin_descendants`](controller/qnx/paced_instrumentation.cpp#L54) |
| Read-only resource manager | A separate process attaches `/dev/regain/status` and serves the latest decision. In the paired device read the left state changed to degraded while the right stayed active. | [`regain_diag.cpp`, `main` and `read_status`](controller/qnx/regain_diag.cpp#L31), [`regain_pair_diag.cpp`, `main` and `read_status`](controller/qnx/regain_pair_diag.cpp#L31), [paired evidence](evidence/sprint/20261203-pair-console/report.md) |
| Shared memory | The supervisor publishes a session-specific snapshot. A diagnostic reader opens it read-only and checks the revision for consistency. | [`diag_snapshot.cpp`, `SnapshotWriter::open`, `publish` and `read_snapshot`](controller/qnx/diag_snapshot.cpp#L20) |
| Kernel tracing | The two-ankle trace shows the left disconnect between two pair decisions. The one-ankle capture includes timer and IPC events. | [`supervisor_service.cpp`, `Server::event`](controller/qnx/supervisor_service.cpp#L56), [paired trace](evidence/sprint/20261203-pair-console/trace-excerpt.txt), [T14 decoded trace](evidence/p1/20261201-trace/report.md) |

## Measured results

| Experiment | Outcome |
| --- | --- |
| One virtual prosthesis | In the restricted transfer, C lowered peak force on the opposite foot and needed more horizontal support. C failed the combined criterion against local control and its own ablation in both loading conditions. [120 matched transfers](evidence/g3/20261129-native/matched/report.md) |
| Two virtual prostheses | X2 lowered peak force on the initially loaded foot by 23.5–23.9 N against local control and its ablation. RMS horizontal support rose. All 80 transfers completed and all 40 combined comparisons failed. [Native comparison](evidence/v2/20261201-stage-d/matched-results.md) |
| Timing under load | Guest-service p99 was 0.867 ms with lower-priority CPU load, passing T25. The end-to-end 10 ms deadline requirement, NFR-02, failed in all three load conditions. [Timing and missed releases](evidence/p1-1/20261201-preemption/paced-01/report.md) |

## Build and run

For native control, the measured setup used a Windows 11 x64 host, CPython 3.12, Ubuntu 24.04 on WSL2 and a QEMU/KVM x86_64 guest running QNX 8.0.0. Source the licensed QNX SDP 8.0.0 environment in Ubuntu. The C build uses `qcc -Vgcc_ntox86_64` and the C++ build uses `q++ -Vgcc_ntox86_64_cxx`. Follow the clean-clone instructions to install the pinned Python environment, then the preview guide to build and deploy both controller families. [Clean-clone setup](docs/g5-reproduction.md) · [Build and deployment commands](docs/19-two-prosthesis-preview.md#reproduce-on-the-prepared-installation) · [QNX package record](docs/qnx8-api-ref.md) · [Compiler variants](scripts/build-qnx.sh)

From PowerShell at the root of that prepared checkout, run one command.

```powershell
.\regain.cmd
```

The browser opens the local workbench. Choose **Two prostheses (preview)** for the native two-ankle experiment, or open the standalone recorded comparison above. Use **Reset run** for another experiment and `.\regain.cmd --stop` to shut down the server. [Operator guide](docs/g4-workbench.md)

To reproduce the public website with Python and a WebAssembly-capable Clang/LLD toolchain, run `python scripts/build-motion-site.py runs/public`, then `python -m http.server 8772 --bind 127.0.0.1 --directory runs/public`. Open `http://127.0.0.1:8772/`. The build verifies the pinned MuJoCo browser package, compiles the portable policy and guard, and packages both conditioned starting states. The deployed site serves every runtime asset from the same origin.

## Model and release evidence

The planar model uses external horizontal support and prescribed hip and knee motion. The studies examine weight transfer with one or two virtual ankles. Walking confidence and independence motivate the research. These experiments contain no device or human measurements. [Model and scope](docs/19-two-prosthesis-preview.md#scope-of-the-measurements)

The P1.1 release reproduced all 35,200 G3 command bit patterns over each of SSH stdio and TCP. Independent replay verified 140,800 solver steps per transport. Guest-service p99 was 0.376 ms idle and 4.660 ms with equal-priority load. Idle, lower-priority and equal-priority conditions completed 779, 774 and 742 of 780 releases on time, respectively. [Equivalence](evidence/p1-1/20261201-t22/report.md) · [Timing measurements](evidence/p1-1/20261201-preemption/paced-01/report.md)

The workbench soak completed 50/50 ordinary TCP transfers, 50/50 SSH stdio transfers and 20/20 TCP transfers with the policy killed before cycle 41. Each fault run completed with 40 ordinary approvals and 220 fresh degraded approvals. [Soak outcomes and failure classes](evidence/p1-1/20261201-soak/report.md)

## Reproduce the host feasibility check on Windows

From the repository root, using CPython 3.12 x64 and an approved project-local dependency installation:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r sim/requirements-win-py312.txt
.\.venv\Scripts\python.exe -m unittest -v protocol.test_observation sim.test_walker
.\.venv\Scripts\python.exe -m sim.g0_probe runs/my-first-stance
```

Use a fresh output directory for each run. The probe writes both feet's measured forces, applied support and the observations before and after the paired ankle inputs. It runs headless and uses a fixed virtual posture driver. For native target prerequisites see the [QNX worksheet](docs/qnx8-api-ref.md).

To reproduce the G1 transfer in the same environment, run `.\.venv\Scripts\python.exe -m experiments.authority --free-pitch runs/my-first-transfer`. Omit `--free-pitch` and choose another fresh directory to reproduce the original failed support check (exit 1). Each run writes every trial's raw measurements and scoring decisions. [T15 comparison and raw evidence](docs/experiment-protocol.md)

The six-arm HOST-ONLY controller study completed 120 matched transfers. Under the restricted loading envelope the bilateral controller lowered peak opposite-foot force and exposure compared with local active control, while requiring more horizontal support and command movement. It failed the frozen combined criterion against local active control and its own ablation. [Full results and reproduction](evidence/g2/runner/20261128-matched-v1/report.md)

## Start here
Open the local repo in Codex. Read [AGENTS.md](AGENTS.md), [START-HERE.md](START-HERE.md), [kickoff prompt](docs/12-codex-kickoff.md), [parallel plan](docs/08-delivery-plan.md) and [review decisions](docs/15-review-disposition.md). v0.2 supersedes v0.1.

## Intended product workflow
Configure a synthetic experiment, run an actual QNX-approved virtual prosthesis command loop, compare A/B/C policies against identical physics and biological driver, examine actual force/transfer/support outcomes and fault handling, export evidence. First prove that the virtual prosthetic actuator has meaningful influence on the opposite limb's measured force. Passive reference and C-ablation support scientific comparison. One coherent workbench; no cloud, hardware, or LLM control.

## QNX evidence map

| Capability | Implementation | Verification |
|---|---|---|
| Native message passing and bounded timeouts | [IPC probe](controller/qnx/ipc-smoke.md) and [replay](controller/qnx/replay.md) | T01, T07, T16 · [native execution](evidence/g2/20261129-close/report.md) |
| Event-driven independent supervisor and timer pulses | [Supervisor service](controller/qnx/supervisor_service.md) | T07, T08, T16 · [host STOP](evidence/g2/20261129-close/pending/report.md) and [native races](evidence/g2/20261129-close/races/report.md) |
| Scheduling and effective priorities | [Native controller](controller/qnx/native_loop.cpp) | [T16 scheduling](evidence/g2/20261129-close/scheduling/report.md) · [T09 paced timing](evidence/g3/20261129-native/paced/report.md) |
| Causal virtual physics loop and bilateral policy | [Live step gate](studio/live.py), [control law](controller/core/policy.cpp) and [QNX ingress](controller/qnx/native_loop.cpp) | [Native live readback](evidence/g5/20261129-release/readback.json) and [matched G3 readback](evidence/g5/20261129-release/g3-readback.json) |
| Kernel trace | Owner-armed QNX capture of a policy fault during a restricted C transfer | [T14 binary, decoded IPC and deadline pulse](evidence/p1/20261201-trace/report.md) |
| Read-only QNX diagnostics | Session-bound snapshots at `/dev/regain/status` | [T19 live readback, permissions and manager loss](evidence/p1/20261201-diagnostics/report.md) |
| Authenticated loopback TCP | SSH launches the native ingress and supplies the one-time session token | [T23 and side-by-side T09 timing](evidence/p1/20261201-tcp/report.md) |
| Policy phase and optional degraded operation | Native decisions identify the phase source. On a configured policy fault the guard can ramp virtual input to zero. | [T24 phase replay](evidence/p1/20261201-phase/report.md) · [T18 fault transfers](evidence/p1/20261201-degraded/report.md) |
| P1 release equivalence | Both transports reproduced 35,200 G3 command bit patterns and 140,800 physics substeps on the final freeze | [T22 and clean-clone checks](evidence/p1/20261201-closeout/report.md) · [Earlier baseline attempts](evidence/p1/20261201-behaviour-lock/report.md) |
| P1.1 host physics and release equivalence | Compared the old and revised posture drivers on the same measured inputs. Both transports reproduced the full native G3 command stream. | [Host profile](evidence/p1-1/20261201-host-physics/report.md) · [T22](evidence/p1-1/20261201-t22/report.md) |
| Scheduler preemption and end-to-end deadlines | Nine TCP sessions compared idle, priority-7 and priority-8 load on one guest CPU. | [T25 and NFR-02](evidence/p1-1/20261201-preemption/paced-01/report.md) |
| Workbench soak and sign-in recovery | 120 sequential fresh sessions, including 20 policy kills before cycle 41. | [Block outcomes and readback](evidence/p1-1/20261201-soak/report.md) · [Sign-in recovery](evidence/p1-1/20261201-soak/operating-conditions.md) |
| One-command launch after prerequisites | [Windows launcher](regain.cmd) and [local server](studio/server.py) | [G4 launch tests](evidence/g4/20261129-workbench/launcher-test.json) and [G5 release review](evidence/g5/20261129-release/report.md) |

The QNX ingress sends typed requests to `serve_supervisor`, which receives observations, guard proposals and kernel pulses. Only a matching approval releases the next four MuJoCo steps. [Native event loop](controller/qnx/supervisor_service.cpp) · [Host approval gate](protocol/host_gate.py)

## v2 preview

Choose **Two prostheses (preview)** to run both virtual ankles under separate QNX policies. All 80 native matched transfers completed. X2 lowered the initially loaded foot’s peak force by 23.5–23.9 N against both baselines. RMS horizontal support rose, so all 40 comparisons failed the combined criterion. In the fault study, a single-policy kill or hang latched that ankle while the other retained policy approval. [Preview results, trade-offs and launch instructions](docs/19-two-prosthesis-preview.md)

## Engineering documentation
- [Requirements](docs/01-product-requirements.md), [research](docs/02-research-and-prior-art.md), [architecture](docs/03-system-architecture.md), [simulation and authority](docs/04-simulation-design.md).
- [Protocol](docs/05-interface-contract.md), [safety](docs/06-safety-and-risk.md), [verification](docs/07-verification-and-evidence.md), [parallel plan](docs/08-delivery-plan.md).
- [UX](docs/09-experience-design.md), [submission](docs/10-hackathon-submission.md), [environment](docs/11-environment-setup.md), [kickoff](docs/12-codex-kickoff.md), [decisions/status](docs/13-decisions-and-status.md), [future roadmap](docs/14-future-roadmap.md), [review disposition](docs/15-review-disposition.md).
- Evidence worksheets: [QNX API/build reference](docs/qnx8-api-ref.md), [model provenance](docs/model-provenance.md), [experiment protocol](docs/experiment-protocol.md).
- [Traceability](docs/traceability.csv), [evidence templates](evidence/README.md).

## Hackathon and license
[Official rules](https://qnx.devpost.com/rules), Robotics & Medical. Native QNX 8.0 virtual target allowed. Deadline Dec 15 14:00 EST = Dec 16 00:30 IST; internal target Dec 15 18:00 IST. Target category and QNX-specific bonus; Grand Prize ambition. One overall + one bonus = $13,500 maximum cash; tutorial is an alternate bonus. Recheck live rules/eligibility. Public source, exact QNX evidence, reproducible build/run, public demo under three minutes. MIT for original project materials; external SDK, images, model assets and dependencies retain own terms. No personal health data, secrets, restricted SDK redistribution or new costs without approval.
