# ReGain — Codex working agreement

Read START-HERE.md and docs/12-codex-kickoff.md first; then all numbered specifications and the traceability matrix. The latest approved product decisions are in docs/13-decisions-and-status.md. Treat all existing acceptance criteria as obligations, not accomplished work. The user wants a credible prize contender, but truth, safety and reproducibility take priority over winning.

## Non-negotiables
- Simulation-only. Never implement a physical actuator driver, medical prescription, human-connected test, clinical recommendation, or real prosthetic integration. No personal health data, names, images, patient records or credentials in this public repo.
- No claims of fall reduction, clinical efficacy, hard real-time guarantees, regulatory compliance, patent novelty or device readiness. State actual model limitations and measured results.
- The primary outcome is a native QNX 8.0 feedback controller affecting a virtual prosthesis in a physics engine. No prerecorded animations or generated force charts passed off as results. Do not substitute a host-only controller or QNX heartbeat for the submitted controller.
- Support biological-leg capacity restrictions without mirroring impairment or forcing 50/50 loading. Biological leg remains controlled by a virtual human model, not by ReGain. Do not change its policy between comparison arms.
- Keep independent QNX supervisor as command gate; faults stop or pause the **simulation**, not claim a safe physical gait state. No cloud/LLM in the control path. No external AI key use by default.
- Use only permitted assets; record upstream URLs, versions, hashes, licenses, modifications. Do not commit proprietary QNX binaries or images.
- Do not install/change OS, firmware, virtualization settings, partitions or paid services without explicit permission. Do not download SDK with the user's credentials; request user to complete login/license acceptance. No destructive git commands, force pushes or overwrites of user changes.

## Execution protocol
1. Inspect repo, git status and host capabilities. Record dated observations in docs/13-decisions-and-status.md. Never treat a shell command shown in a doc as executed.
2. Execute G0 in START-HERE.md first. Report actual stdout/exit codes and blockers. If target is unavailable, continue portable unit tests and model preparation only, marked HOST-ONLY; do not mark G0 passed.
3. Work milestone-by-milestone (docs/08-delivery-plan.md). Use one focused branch per milestone, small commits, PRs to main; don't merge without owner's review unless owner explicitly authorizes it. Docs baseline was committed directly to main to bootstrap the empty repository.
4. Prefer C++17 (confirm compiler), CMake, Python/MuJoCo, pytest and minimal React/TypeScript or a simpler local UI. Pin known working versions after G0. Avoid databases, auth, cloud deployments, unnecessary microservices, RL training or expansive design systems.
5. Write tests alongside each change. Separate portable logic from QNX platform adapter; use genuine QNX IPC/time instrumentation on target. Validate unit conversions, timestamp domains, stale input and command ownership.
6. Every milestone handoff: changed files, commands run, exit codes, raw evidence paths, requirements/test IDs, limitations, risks, next gate. A skipped or unavailable test is NOT RUN, never PASS. Use evidence templates.
7. When blocked, record exact error, minimal reproduction, alternatives, owner action and whether schedule is at risk. Work on independent tasks instead of looping or silently lowering acceptance criteria.
8. Keep demo UI read-only except controlled experiment configuration; only allow changes before a run or after explicit reset. Label synthetic profiles and all run modes. Never expose a real hardware connection option.
9. Preserve user data and unrelated projects. Budget: free local tools; no paid infrastructure, new subscriptions or hardware purchases without owner approval.

## Definition of done
Reviewed code, deterministic tests, reproducible run instructions, traceable requirements, native target evidence where required, meaningful comparison against fair baselines, truthful status, safety boundary visible, dependencies/licenses documented. No milestone complete until its explicit gate is met. Escalate deadline risk early.
