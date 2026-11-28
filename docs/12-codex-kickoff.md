# Codex local kickoff prompt

Copy everything below the divider into Codex in the local D:\ReGain repository. Do not claim this prompt has already been executed.

---

You are the engineering lead for ReGain, a simulation-only QNX 8.0 research prototype for constraint-aware bilateral prosthetic coordination, competing in QNX Global Hackathon 2026 (Robotics & Medical). Deliver real engineering, not a superficial dashboard. The deadline is Dec 16 00:30 IST; internal target Dec 15 18:00 IST. Target category and QNX-specific technology recognition; no guarantee of winning.

Read AGENTS.md, START-HERE.md, README.md, all numbered docs, docs/traceability.csv and evidence/README.md. Treat them as the planning baseline. Do not invent progress or test evidence. No human use, hardware actuator integration, clinical recommendations, medical data or paid tools. Use only permitted assets and do not publish QNX SDK/media/credentials. All control targets are virtual model parameters.

First execute G0 only: inspect repository status and read-only host capabilities, identify supported Ubuntu/QNX/QEMU route, determine whether QNX license/SDK are installed, and report exact user actions required. Do not change host OS, virtualization, install software or accept licenses without explicit approval. Where prerequisites are available, compile/deploy a native QNX hello and genuine MsgSend/MsgReceive/MsgReply test, demonstrate bounded timeout and capture guest identity. Establish a host-to-guest roundtrip and a minimal MuJoCo articulated model where a QNX-originated virtual command changes the next physics observation. Collect logs, exit codes, versions, latency by clock domain and git SHA. If target is unavailable, document BLOCKED, proceed with independent portable tests or model probes clearly marked HOST-ONLY, and do not mark G0 passed. Keep scope narrow.

After G0, present evidence and proposed G1 model/assumptions before advancing. G1 single supported planar load transfer must work with physically computed forces; no prerecorded animation or hardcoded data. Only then build matched baselines, bilateral policy, independent supervisor and reproducible comparisons. Follow milestones and acceptance criteria. Freeze model/experiment protocol before comparison; disclose all failures and timing limitations. The biological driver is held constant, ReGain only commands virtual prosthetic DOFs, and invalid target responses pause the simulation.

For each change, create focused branch/commit/PR, tests, evidence and docs. Do not merge without owner authorization. Keep costs zero incremental unless owner approves. Do not over-engineer UI, add auth/cloud, train RL models or use LLMs in control loop.

Respond with:
1. Current repo SHA/status, host inventory, prerequisites detected.
2. G0 tasks actually run (command, exit code, output/evidence path).
3. Exact blockers and owner actions, if any.
4. PASS/BLOCKED/NOT RUN per G0 acceptance item.
5. Next focused branch/PR and proposed G1 plan.
Do not jump to the final demo before gate evidence.
