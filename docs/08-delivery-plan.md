# Delivery plan — QNX Global Hackathon 2026

Baseline: Nov 28, 2026 IST. Official cutoff Dec 16 00:30 IST. Internal target Dec 15 18:00 IST. Owner handles license/registration, scope approvals, human review and final submission. Codex implements and tests locally. No paid services/hardware without approval. The schedule is a proposed plan, not completed work or a guarantee.

| Milestone / dates (IST) | Deliverables | Exit gate |
|---|---|---|
| G0 Nov 28–29 | Host inventory, license/SDP setup, QEMU boot, native build, IPC/transport smoke, minimal physics command loop | T01 plus command-to-physics evidence; otherwise BLOCKED |
| G1 Nov 30–Dec 2 | Model and provenance, separate biological driver, sensor extraction, transfer scenario, local baseline | T02/T03; M1–M5 documented; realistic scope decision |
| G2 Dec 3–5 | Three native policies, phase estimator, profiles, independent supervisor, bounded protocol | T04/T05/T07/T08; target commands affect actual physics |
| G3 Dec 6–8 | Matched scenario runner, lockstep reproducibility, target and host latency measurement, fault/stress trials | T06/T09/T10 and raw evidence; no fake metrics |
| G4 Dec 9–11 | Minimal engineering UI, comparisons, run export, optional short gait or disturbance after P0 | T11; live telemetry and honest limitations |
| G5 Dec 12–13 | Clean clone build guide, test matrix, evidence and review; optional QNX trace/codelab | T12 and complete judge checklist; verified reproduction |
| G6 Dec 14–15 | Capture real demo, finalize narrative, public repository/licensing, submission and buffer | Owner reviews/actually submits; archive release SHA and receipt |

## Work breakdown
- RG-001 G0: inventory and environment; RG-002 native hello/IPC; RG-003 host guest physics roundtrip.
- RG-004 G1: model/asset licenses; RG-005 contact and units validation; RG-006 baseline transfer; RG-007 model assumptions freeze.
- RG-008 G2: typed protocol; RG-009 gait estimation; RG-010 local/mirroring policies; RG-011 bilateral constrained policy; RG-012 independent supervisor and stop latch.
- RG-013 G3: paired scenario runner; RG-014 safety fault tests; RG-015 timing and CPU stress; RG-016 compare/report full trial set.
- RG-017 G4: local visualization; RG-018 export and accessibility; RG-019 optional multistep/perturbation (only after G3).
- RG-020 G5: target build guide/clean reproduction; RG-021 licenses/evidence/claims audit; RG-022 optional QNX codelab/trace.
- RG-023 G6: demo recording, description and review; RG-024 final submission receipt.

## Critical path and decision gates
G0 -> G1 -> G2 -> G3 -> G5 -> G6. UI may be developed after data schema is stable but never displace target integration. If no native QNX end-to-end by Dec 5, escalate to owner; reduce to validated single transfer or one supported stance-shift experiment, not a host-only submission disguised as QNX. If physics credibility is blocked by Dec 2, explicitly narrow to a supported articulated transfer with measured forces and clearly stated limits. If comparison shows no advantage, publish negative results and position as a research testbed, not a successful gait improvement. Drop P1 before any P0. No feature work after Dec 12 except fixes required for reproducibility/safety; protect video and submission buffer.

## Daily operating rhythm
Start with git status and highest-priority unpassed gate. End with commit/PR link, commands and outputs, updated traceability/status, actual remaining blockers and next actions. Record time budget and actual hours; owner reviews meaningful decisions. Use docs/13-decisions-and-status.md for dated entries. Never mark a milestone green on a plan alone.

## Cost and scope
Budget baseline: existing local computer, noncommercial QNX tools, open-source simulation/dependencies and existing Codex access; incremental planned cost zero, subject to license and local capability. No hardware purchase, new subscriptions, paid cloud or LLM API calls. If the host cannot run supported environment, owner decides on alternatives. Reserve compute/storage for QNX and headless physics before UI.
