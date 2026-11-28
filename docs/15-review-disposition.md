# v0.2 review consolidation and scope decisions

2026-11-28. Basis: two independent LLM reviews supplied by owner and ChatGPT's adjudication. Documentation only. Raw external reviews not copied into public repository. v0.1 baseline retained in history at 839b8912d42951adb963cf401913d025d0814ba1.

| Recommendation | Disposition | Action / rationale |
|---|---|---|
| Parallel native and physics tracks | Adopt | G0-A/B, shared contract first, early integration, Dec 5 complete loop |
| Independent supervisor server | Adopt | R-08/R-18/T16, never synchronously calls policy, independently registered observation |
| SCHED_FIFO, inheritance, timer/pulse, timeout | Adopt with testing | Verify effective priority, race/cancel, bounded work and host stop; no latency guarantees |
| Kernel trace | Adopt competitive P1 | G0 probe, G3 capture if supported; P0 application timing |
| /dev/regain | Conditional P1 | Read-only diagnostics, no control bypass or live policy selection |
| Custom boot image | Defer P2 | Tested launch P0; avoid image complexity |
| Passive damping continuation | Conditional P1 | T18 only, fresh valid input, supervisor approves, STOP default, no clinical inference |
| Control-authority sweep | Adopt P0 | T15 before C tuning; force sensitivity with support and completion checks |
| Existing planar walker | Adopt provisionally | Pin source/license and verify model; not validated human gait |
| Peak opposite-limb force | Adopt candidate metric | Freeze resultant or normal definition after G1 and before comparison; not clinical target |
| Fair baselines, passive and ablation | Adopt P0 | Same plant/driver/support/guard; report all results |
| Product framing | Adopt P0 | One finished research workbench, real A/B/C, export, tested launch |
| Windows host choice | Adopt with alternatives | Existing WSL2 Ubuntu candidate, Windows-native generated VM route, approved Ubuntu fallback; hard escalation Nov 30 |
| Simplify Codex/Git process | Adopt | Short AGENTS, worktrees if useful, focused gate review; no destructive sync/unauthorized main merge |
| Binary protocol | Partial | Native bounded typed messages, host bounded JSON initially, change only with evidence |
| QNX local references | Adopt | Tested compiler/API and logs, no proprietary header dumps |
| Demo immediately | Adopt | Actual working product within 15 sec; no fabricated outcome |
| $17K ceiling / both cash bonuses | Reject/correct | Official section 8 permits one overall and one bonus; max $13,500; community award noncash |
| Guaranteed sub-ms fault containment | Reject | VM limits; report measured p99/max/misses, not WCET |
| Hardware-in-the-loop label | Correct | Virtual-target closed-loop/software-in-the-loop, no physical hardware |
| Assumptions about competitor quality/winning odds | Reject | Unknown actual submissions |
| Portable core and swappable plant | Adopt | Future models/ARM need adaptation, recompilation and validation |
| Future hardware, commercialization and funding | Conditional | Separate qualified bench/clinical research, commercial QNX license, no regulatory compliance or funding guarantee |

P0 supported transfer, control authority, native loop and supervision, fair comparative evidence, independent STOP and one complete product. P1 trace, single step, separately validated degraded mode, read-only diagnostics, tutorial, disturbance. P2 boot customization, continuous walking, 3D, extra configurations, physical/clinical translation. No cloud/chatbot/RL. Dates/gates in docs/08-delivery-plan.md supersede earlier schedule. All NOT RUN.
