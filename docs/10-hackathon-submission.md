# Hackathon and judging strategy

Official sources: https://qnx.devpost.com/ and https://qnx.devpost.com/rules (checked Nov 28, 2026). The sponsor is BlackBerry Ltd; Devpost administers. The project category selected is Robotics & Medical. The rules allow QNX 8.0 under QEMU and require a meaningful QNX connection. Deadline Dec 15, 2026 14:00 EST = Dec 16 00:30 IST. Submission period began Nov 2. India is not named among example excluded jurisdictions; owner must independently satisfy age, residence, conflicts and all other terms. Sponsor makes final determination.

Target Robotics & Medical and Best Use of QNX-specific Technologies; Grand Prize ambition. Official section 8 allows one overall + one bonus + one noncash Community Choice; maximum cash $13,500. Codelab alternate bonus if P0 finished. Section 6 viability screen and possible automated AI analysis; no predicted winning odds.

## Required submission checklist (owner completes)
- [ ] Register on Devpost; read/accept live rules and license terms; confirm personal eligibility.
- [ ] Choose Robotics & Medical only.
- [ ] Public GitHub repository with detectable open-source LICENSE, original source, all necessary permitted assets, documented dependencies and source provenance.
- [ ] Actual QNX 8.0 build/run instructions: exact version, actual x86_64 virtual target (QEMU preferred), host, compiler, native binaries/process execution and verification commands. Do not redistribute proprietary QNX materials.
- [ ] Identify exact files/functions for native IPC, event-driven supervisor, timer/pulse, scheduling/timeout, actual evidence in README; trace if supported, optional diagnostic resource manager; tested one-command start after prerequisites; no host-only substitute.
- [ ] Description of working features, actual results, limitations and motivation. No claims of clinical benefit or patent novelty.
- [ ] Public YouTube demo under 3 minutes, actual target/simulation footage, no unlicensed music, marks or third-party assets. Founder story optional; no personal health details unless owner chooses independently.
- [ ] Reproduce from clean clone, verify links without login and check repository visibility/license before submission.
- [ ] Optional codelab URL in designated field if authored within submission window and complete.
- [ ] Submit ahead of deadline, verify confirmation and archive final SHA, URL and receipt. No fake votes or vote automation.

## Judge scorecard — four equally weighted official criteria
| Criterion | Evidence to show |
|---|---|
| Technological implementation | Actual QNX native policy/supervisor IPC, bounded timeout, physics causal loop, timing/fault tests, reproducible code |
| Design | Simple end-to-end experiment workflow, understandable real telemetry and accessible comparison/export |
| Potential impact | Specific bilateral-limb coordination challenge, especially restricted opposite limb, plausible research pathway; no clinical outcomes claimed |
| Innovation & AI creativity | Constrained bilateral policy, fair ablation and baseline comparison, independent supervisor; acknowledge prior art |

QNX-specific bonus: native message passing is integral to approval path; demonstrate timeout/rejection, real target logs and optional trace with actual measurements. Explain why separation and predictable scheduling matter; do not claim QNX automatically certifies safety. AI creativity criterion does not require an LLM in an actuator path.

## 2:45 demo storyboard (actual software only)
0:00–0:15 — Show working product: real QNX-connected virtual transfer and measured comparison (replay labelled).
0:15–0:35 — Explain the human problem, model assumptions and SIMULATION ONLY.
0:35–1:15 — Authority sweep and matched A/B/C outcomes with force envelope, transfer/support tradeoffs and ablation.
1:15–1:55 — Inject virtual policy failure; independent supervisor and host STOP or separately validated degraded mode; actual evidence.
1:55–2:25 — QNX native execution, trace if supported, separate timing domains and exact source links.
2:25–2:45 — Evidence export, tested launch and reproducibility, limitations and future vision. Under three minutes. No predetermined winning curve or clinical claims.

## Draft description (replace placeholders with measured facts)
ReGain Research Studio is a virtual development and verification workbench exploring real-time coordination between a virtual powered prosthesis and a biological limb that may have reduced loading capacity. A native QNX 8.0 controller and independent command supervisor exchange observations and approved commands with a physics-based simulation. The testbed compares local sensing, mirroring and constraint-aware bilateral control under matched conditions. [Insert measured results with run IDs, sample counts, hardware/clock details and limitations after verification.] The project is an open-source research prototype, not a medical device or demonstration of clinical fall reduction.

## Optional tutorial
Explain how to cross-compile a tiny QNX service, exchange native messages, set a bounded blocking timeout, connect a host simulation and reproduce a stopped fault. Use actual tested commands and output; publish only if verified.
