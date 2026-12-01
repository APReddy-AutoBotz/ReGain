# ReGain

**Two legs. One rhythm. Renewed confidence.**

ReGain Research Studio is a QNX 8.0-powered virtual development and verification workbench for prosthetic-control research. It investigates constraint-aware bilateral coordination when the opposite biological limb has reduced capacity, rather than copying impairment or blindly equalizing force. The long-term goal is mobility confidence and independence; the hackathon product is an engineering testbed.

**Simulation only · December 1, 2026.** The QNX 8.0.0 controller and independent supervisor approve each command before MuJoCo advances the virtual left ankle. Across 120 matched G3 transfers, controller C reduced peak opposite-foot resultant force relative to A under the restricted envelope and required more horizontal support. C failed the frozen combined criterion against A and C-ablation in both envelopes. [G3 comparison](evidence/g3/20261129-native/matched/report.md)

The P1.1 release reproduced all 35,200 G3 command bit patterns over each of SSH stdio and TCP. Independent replay verified 140,800 solver steps per transport. In the nine-session TCP timing study, guest-service p99 was 0.376 ms idle, 0.867 ms with load below policy priority, and 4.660 ms with equal-priority load. T25 passed. The 10 ms end-to-end requirement (NFR-02) failed in all three conditions, with 779, 774 and 742 of 780 releases on time respectively. [Equivalence](evidence/p1-1/20261201-t22/report.md) · [Timing measurements](evidence/p1-1/20261201-preemption/paced-01/report.md)

The workbench soak completed 50/50 ordinary TCP transfers, 50/50 SSH stdio transfers and 20/20 TCP transfers with the policy killed before cycle 41. Each fault run completed with 40 ordinary approvals and 220 fresh degraded approvals. [Soak outcomes and failure classes](evidence/p1-1/20261201-soak/report.md)

## Launch the workbench

For a fresh checkout, install the pinned environment using the [clean-clone guide](docs/g5-reproduction.md) and provision the guest using the [P1.1 build and deployment commands](docs/p1-reproduction.md). From the prepared Windows installation, run one command.

```powershell
F:\ReGain\regain.cmd
```

The browser opens the local live experiment and recorded G3 comparison. Choose a controller and envelope before starting. Use **Reset run** to begin another session after completion or a latched stop. Shut down with `F:\ReGain\regain.cmd --stop`. [Operator guide and prerequisites](docs/g4-workbench.md) · [G4 measured evidence](evidence/g4/20261129-workbench/report.md)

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
