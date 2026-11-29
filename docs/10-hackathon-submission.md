# Hackathon and judging strategy

Official sources: https://qnx.devpost.com/ and https://qnx.devpost.com/rules (checked Nov 28, 2026). The sponsor is BlackBerry Ltd; Devpost administers. The project category selected is Robotics & Medical. The rules allow QNX 8.0 under QEMU and require a meaningful QNX connection. Deadline Dec 15, 2026 14:00 EST = Dec 16 00:30 IST. Submission period began Nov 2. India is not named among example excluded jurisdictions; owner must independently satisfy age, residence, conflicts and all other terms. Sponsor makes final determination.

Target Robotics & Medical and Best Use of QNX-specific Technologies; Grand Prize ambition. Official section 8 allows one overall + one bonus + one noncash Community Choice; maximum cash $13,500. Codelab alternate bonus if P0 finished. Section 6 viability screen and possible automated AI analysis; no predicted winning odds.

## Submission checklist

Checked engineering items refer to the G5 candidate. The owner chooses the submission revision and confirms its public links at filing. [G5 release review](../evidence/g5/20261129-release/report.md)

- [ ] Register on Devpost; read/accept live rules and license terms; confirm personal eligibility.
- [ ] Choose Robotics & Medical only.
- [x] Public GitHub repository with detectable open-source LICENSE, original source, all necessary permitted assets, documented dependencies and source provenance.
- [x] Actual QNX 8.0 build/run instructions: exact version, actual x86_64 virtual target (QEMU preferred), host, compiler, native binaries/process execution and verification commands. Do not redistribute proprietary QNX materials.
- [x] Identify exact files/functions for native IPC, event-driven supervisor, timer/pulse, scheduling/timeout, actual evidence in README; trace if supported, optional diagnostic resource manager; tested one-command start after prerequisites; no host-only substitute.
- [x] Description of working features, actual results, limitations and motivation. No claims of clinical benefit or patent novelty.
- [ ] Public YouTube demo under 3 minutes, actual target/simulation footage, no unlicensed music, marks or third-party assets. Founder story optional; no personal health details unless owner chooses independently.
- [x] Reproduce from clean clone, verify links without login and check repository visibility/license before submission.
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

## Measured project description for owner review

ReGain Research Studio runs a supported planar weight transfer in MuJoCo. A QNX 8.0 controller proposes a command for the virtual left ankle, and an independent QNX supervisor decides whether the host may advance physics. A browser operator can inspect both feet's measured forces, trigger an invalid observation, and download the commands and decisions.

Across 120 matched transfers, the bilateral controller lowered peak right-foot resultant force relative to local active control under the restricted envelope. It also needed more external horizontal support, so those comparisons missed the frozen combined criterion. The separate 100 Hz experiment recorded deadline misses at idle and under CPU load. The measurements apply to this virtual maneuver and environment. [G3 results](../evidence/g3/20261129-native/report.md) · [G5 release review](../evidence/g5/20261129-release/report.md)

## Optional tutorial
Explain how to cross-compile a tiny QNX service, exchange native messages, set a bounded blocking timeout, connect a host simulation and reproduce a stopped fault. Use actual tested commands and output; publish only if verified.
