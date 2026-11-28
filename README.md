# ReGain

**Two legs. One rhythm. Renewed confidence.**

ReGain Research Studio is a proposed QNX 8.0-powered virtual development and verification workbench for prosthetic-control research. It investigates constraint-aware bilateral coordination when the opposite biological limb has reduced capacity, rather than copying impairment or blindly equalizing force. The long-term goal is mobility confidence and independence; the hackathon product is an engineering testbed.

**SIMULATION ONLY | v0.2 planning baseline | 2026-11-28.** No QNX installation, implementation, physics results, clinical validation or device readiness is asserted. No physical device or human-connected control. Synthetic profiles and limits only; no claims of reduced falls or first-in-world novelty.

## Start here
Open the local repo in Codex. Read [AGENTS.md](AGENTS.md), [START-HERE.md](START-HERE.md), [kickoff prompt](docs/12-codex-kickoff.md), [parallel plan](docs/08-delivery-plan.md) and [review decisions](docs/15-review-disposition.md). v0.2 supersedes v0.1.

## Intended product workflow
Configure a synthetic experiment, run an actual QNX-approved virtual prosthesis command loop, compare A/B/C policies against identical physics and biological driver, examine actual force/transfer/support outcomes and fault handling, export evidence. First prove that the virtual prosthetic actuator has meaningful influence on the opposite limb's measured force. Passive reference and C-ablation support scientific comparison. One coherent workbench; no cloud, hardware, or LLM control.

## QNX evidence map (planned, NOT implemented)

| Capability | Planned code location | Verification |
|---|---|---|
| Native message passing and bounded timeouts | controller/qnx/ | T01, T07, T16 |
| Event-driven independent supervisor and timer pulses | controller/qnx/ | T07, T08, T16 |
| Scheduling and effective priorities | controller/qnx/ | T09, T16 |
| Causal virtual physics loop, bilateral policy | sim/, controller/core/, controller/qnx/ | T02, T03, T05, T15, T17 |
| Kernel trace (competitive target) | evidence/ | T14 |
| Read-only native diagnostics (optional) | controller/qnx/ | T19 |
| One-command launch after prerequisites | scripts/ | T20, T12 |

Replace planned locations with exact implemented file/function links and measured evidence before submission. Host-only/replay tests never stand in for native integrated execution.

## Engineering documentation
- [Requirements](docs/01-product-requirements.md), [research](docs/02-research-and-prior-art.md), [architecture](docs/03-system-architecture.md), [simulation and authority](docs/04-simulation-design.md).
- [Protocol](docs/05-interface-contract.md), [safety](docs/06-safety-and-risk.md), [verification](docs/07-verification-and-evidence.md), [parallel plan](docs/08-delivery-plan.md).
- [UX](docs/09-experience-design.md), [submission](docs/10-hackathon-submission.md), [environment](docs/11-environment-setup.md), [kickoff](docs/12-codex-kickoff.md), [decisions/status](docs/13-decisions-and-status.md), [future roadmap](docs/14-future-roadmap.md), [review disposition](docs/15-review-disposition.md).
- Evidence worksheets: [QNX API/build reference](docs/qnx8-api-ref.md), [model provenance](docs/model-provenance.md), [experiment protocol](docs/experiment-protocol.md).
- [Traceability](docs/traceability.csv), [evidence templates](evidence/README.md).

## Hackathon and license
[Official rules](https://qnx.devpost.com/rules), Robotics & Medical. Native QNX 8.0 virtual target allowed. Deadline Dec 15 14:00 EST = Dec 16 00:30 IST; internal target Dec 15 18:00 IST. Target category and QNX-specific bonus; Grand Prize ambition. One overall + one bonus = $13,500 maximum cash; tutorial is an alternate bonus. Recheck live rules/eligibility. Public source, exact QNX evidence, reproducible build/run, public demo under three minutes. MIT for original project materials; external SDK, images, model assets and dependencies retain own terms. No personal health data, secrets, restricted SDK redistribution or new costs without approval.
