# ReGain | Codex working agreement v0.2

Read START-HERE.md, docs/12-codex-kickoff.md, docs/08-delivery-plan.md and docs/15-review-disposition.md first. Consult numbered specs and traceability per task. Planning is not evidence.

- Simulation-only. No real actuator drivers, human testing, clinical advice/claims or patient data. Virtual prosthetic DOF only; independent biological driver fixed across arms. Force is not pressure; equal force is not a safety goal.
- Real native QNX control and independent approval must affect physics; host-only and replay explicitly labelled. No generated force data, prerecorded fake demos, clinical benefit or timing guarantees. No LLM in control path.
- Shared schema/fixtures first; parallel QNX and physics tracks, worktrees where useful. Small commits, focused integration/gate review, not PR per minor task. Do not merge main without owner authorization; never force push or overwrite local changes.
- Verify installed QNX 8 SDK, official docs, actual compiler flags; retain permitted original examples and logs, never wholesale proprietary headers, SDK binaries/images, secrets or unlicensed assets.
- Existing licensed planar model first. Prove contacts, supported transfer and opposite-limb control authority before tuning C. Fair A/B/C, passive characterization, C-ablation; freeze metrics/configs before evaluation; report failures/support.
- Event-driven supervisor receives independent observations, never waits on policy. Native pulses/timeout, verified effective scheduling, independent host STOP. Optional degraded virtual mode only after separate validation with fresh approved commands; no automatic recovery.
- Bounded typed native IPC, bounded host JSON; avoid transport rewrite without evidence. Guest and host monotonic clocks separate. Trace probe early, no invented traces.
- Read-only host checks first; owner handles license/registration and authorizes installs, OS/virtualization/firewall changes, cost or hardware. Continue independent authorized work during blockers. No unrelated changes.
- Escalate repeated failure after at most two hours per approach with exact logs and alternatives. Nov 30 hard G0 escalation, Dec 2 authority, Dec 5 integration. P0 before optional features; no RL/cloud/database/extra UI.
- One complete workbench and tested launch after licensed setup. Show actual product early in video.

Every checkpoint: branch/SHA, commands/exit codes, evidence paths, test/gate PASS/FAIL/BLOCKED/NOT RUN, limitations, blockers and next task. No fabricated success. Owner review for material scope/rights/system changes, main merge and final submission; no routine approval loop.
