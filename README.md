# ReGain

**Two legs. One rhythm. Renewed confidence.**

ReGain is a simulation-only research prototype for constraint-aware bilateral prosthetic gait coordination, built for the QNX Global Hackathon 2026 (Robotics & Medical). It investigates how a virtual prosthesis can coordinate with a biological limb that may itself have reduced capacity, using bilateral sensing and body-state estimation rather than copying the other limb or blindly equalizing foot forces.

The motivation is greater mobility confidence and independence. The research question is whether adaptive coordination improves **measured simulation outcomes** compared with credible baseline controllers. This is not a medical device, clinical guidance, a fall-prevention guarantee, or software for human or hardware use.

**Status (2026-11-28): planning baseline only.** No implementation, QNX boot, physics results, or clinical validation has been completed. All milestones remain open.

## Start here

1. [AGENTS.md](AGENTS.md) — mandatory instructions for Codex.
2. [START-HERE.md](START-HERE.md) — local setup and first feasibility gate.
3. [Project charter and product requirements](docs/01-product-requirements.md).
4. [Research and differentiation](docs/02-research-and-prior-art.md).
5. [Architecture](docs/03-system-architecture.md), [simulation and control design](docs/04-simulation-design.md), [interface specification](docs/05-interface-contract.md).
6. [Safety and risk register](docs/06-safety-and-risk.md), [verification plan](docs/07-verification-and-evidence.md).
7. [Delivery plan](docs/08-delivery-plan.md), [UX specification](docs/09-experience-design.md), [hackathon submission](docs/10-hackathon-submission.md).
8. [Technical setup and troubleshooting](docs/11-environment-setup.md), [Codex kickoff](docs/12-codex-kickoff.md), [decision log](docs/13-decisions-and-status.md), [post-hackathon roadmap](docs/14-future-roadmap.md).
9. [Traceability matrix](docs/traceability.csv) and [evidence templates](evidence/README.md).

## Intended architecture

Host physics engine (MuJoCo) <--> native QNX 8.0 controller inside QEMU <--> read-only engineering studio. The host generates simulated sensor observations and applies only validated virtual commands. QNX is responsible for the candidate coordination policy and independent supervision, not just logging. A clearly labelled portable host test adapter may be used for development; it does not count as QNX execution.

## Submission target

Official deadline: 15 Dec 2026, 14:00 EST / 16 Dec 2026, 00:30 IST. Internal target: 15 Dec 2026, 18:00 IST. [Official rules](https://qnx.devpost.com/rules). Public repository; original source, reproducible build/run instructions, open-source license, real target footage, public YouTube video under three minutes. Verify the live rules before submission.

## License and scope

Project source and documentation: MIT (see [LICENSE](LICENSE)). External QNX SDKs, images, binaries, model assets and libraries retain their own terms; do not redistribute restricted packages or credentials. The license does not imply fitness for human use or regulatory approval. All numerical limits in the prototype are synthetic engineering parameters, not patient-specific or clinical limits.
