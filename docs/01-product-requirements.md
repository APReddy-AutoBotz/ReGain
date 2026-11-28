# Product charter and requirements

Version 0.1 | 28 Nov 2026 | Planning proposal | Owner: project founder; engineering: Codex with human review

## Vision and problem

When a person has a unilateral lower-limb prosthesis, stability depends on the interaction of both limbs and the rest of the body. The opposite biological limb may be healthy, weak or restricted. A prosthesis reacting only to its own sensors may miss useful context; simply copying the opposite limb can propagate asymmetry or unsafe loading. ReGain investigates coordination, not equality: information from the biological side and whole-body state informs the prosthesis's next assistance action under explicit synthetic constraints.

Primary audience: prosthetic control researchers, rehabilitation engineering labs and device developers. Secondary: prosthetists and physiotherapists as future reviewers, not users of this unvalidated prototype. Beneficiaries in the long term: unilateral lower-limb prosthesis users, including people with an affected opposite limb. No individual patient is modeled.

## Hypothesis
Under a fixed virtual human model and identical test conditions, constrained bilateral sensing can reduce simulated biological-limb load-limit violations and/or improve defined stability proxies relative to local-sensing and mirroring baselines, without sacrificing virtual safety invariants. Whether this is achieved is an empirical question, not a promised result.

## User journeys
- Researcher selects healthy or restricted synthetic profile, model, experiment seed and controller; reviews assumptions; runs a scenario.
- Researcher observes contact force traces, gait phase, body state, active constraints and actual accepted virtual actuator commands; pauses/restarts as needed.
- Researcher compares matched runs of three policies; examines unfavorable outcomes as well as successes.
- Judge injects a virtual fault or workload, sees supervision/timeout evidence, exports a reproducible run.
- Reviewer follows a clean build guide, sees QNX native evidence and understands limitations.

## Functional requirements (P0 mandatory, P1 after gates, P2 future)

| ID | Priority | Requirement and acceptance |
|---|---|---|
| R-01 | P0 | Run native controller and supervisor on QNX 8.0 x86_64 target/QEMU; record uname, build target, process logs and native message exchange. |
| R-02 | P0 | Physics-driven articulated virtual human, single unilateral powered prosthetic configuration; contact loads derive from solver and commands affect subsequent state. Prove by perturbing command and comparing output. |
| R-03 | P0 | Acquire left/right normal ground force in N, contact state, joint state and torso/body state; declare units, validity, timestamps and model source. Distinguish force from pressure. |
| R-04 | P0 | Estimate stance, swing, double support/transfer and unknown states from observations; test both initial support sides and uncertain transitions. |
| R-05 | P0 | Support two synthetic capacity profiles; load bands are model constraints, never clinical targets. Record infeasibility; do not force equal bilateral loads. |
| R-06 | P0 | QNX selects bounded virtual prosthetic commands based on both limbs and body state. Commands affect only prosthetic DOFs; biological driver remains unchanged across controllers. |
| R-07 | P0 | Implement local-sensing, bounded mirroring and proposed constraint-aware bilateral policies with identical model, initial states, actuator bounds, perturbations and seeds. |
| R-08 | P0 | Independent QNX command supervisor rejects invalid, stale, out-of-range, wrong-session or late commands; simulation halts/pauses on missing approval. Explicit reset only. |
| R-09 | P0 | Separate deterministic physics experiments from paced timing experiments; record guest compute/service latency, host RTT, deadline misses and actual clock provenance. |
| R-10 | P0 | Repeatable scenario runner and honest evidence bundle: versions, seed, profile, raw samples, metrics, failures, test result and traceability. |
| R-11 | P0 | Basic accessible engineering view with real measured traces, controller selection before run, active constraints, faults and evidence export; clear SIMULATION ONLY marker. |
| R-12 | P0 | Public reproducible source and dependency/license manifest, target build/run steps, demo under 3 minutes, exact QNX code locations. |
| R-13 | P1 | Short multi-step level-ground sequence; report distances, falls/terminations and support constraints; no claim of free walking if externally stabilized. |
| R-14 | P1 | Disturbance and speed-change scenarios if baseline step transfer passes; paired trials and documented perturbation magnitudes in synthetic units. |
| R-15 | P1 | Kernel trace or QNX system profiler capture under CPU load, with disclosed instrumentation overhead; optional codelab. |
| R-16 | P2 | 3D free walking, other amputation configurations, aids, socket pressure and full-body musculoskeletal personalization; physical device design/clinical trials are separate regulated research. |

## Nonfunctional requirements
- NFR-01: bounded message sizes, validation and deterministic state resets; no unbounded work in target control path.
- NFR-02: target a 100 Hz experimental control loop (10 ms budget), subject to G0 profiling; report measured misses rather than assert hard guarantees. No global VM timing guarantee.
- NFR-03: reproducible pinned builds, seeds and artifact hashes; host-only vs QNX target clearly distinguished.
- NFR-04: local operation, no credentials or network dependency beyond setup; no LLM or cloud control.
- NFR-05: keyboard-accessible controls, labels beyond color, reduced motion option, visible units, uncertainty and failure states.
- NFR-06: public repo contains synthetic data only; no clinical claims, no physical device I/O.

## Explicit exclusions
Human testing, clinical rehabilitation recommendations, FES/control of biological limb, real actuator interfaces, automatic personalized treatment, implant interfaces, certification, clinical fall prediction, proprietary device reverse engineering, app stores, accounts, billing or SaaS backend. We are not building a universal retrofit for passive prostheses. A powered ankle model is the provisional MVP choice; verify feasibility, not suitability for any person.
