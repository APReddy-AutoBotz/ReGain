# Beyond the hackathon — research and responsible translation

This is an aspirational roadmap, not a funded or approved product development commitment.

Phase A: ReGain Studio (virtual verification workbench), ReGain Motion (bilateral assistance research) and possible portable ReGain Core. Publish repeatable simulation study, compare prior art, obtain qualified prosthetics and biomechanics feedback, document negative findings. Expand model validity with properly licensed representative data only under appropriate approvals; investigate whether constraints on opposite-limb capacity can be modeled more accurately.

Phase B: independent engineering research into compatible virtual powered joint configurations, 3D dynamics, lateral stability, variable terrain and diverse synthetic profiles. Explore how real pressure/force sensors differ from simulated ground forces, sensing uncertainty and body motion. Evaluate power, computational budget and hardware interfaces only in a separate approved bench research project. QNX release notes describe Raspberry Pi 5 target packages (https://qnx.com/developers/docs/qnxeverywhere/rel_notes.html); x86_64 binaries require recompilation/porting for ARM and target availability does not establish Open Source Leg compatibility. New dynamics, sensing and hardware require adaptation and separate validation.

Phase C: partner with biomedical engineers, prosthetists, physiotherapists, research institutions and manufacturers. Define intended use and regulatory jurisdiction; establish formal design controls and risk management, bench/physical verification and clinical evaluation plan before any person-connected testing. No assumption that a passive prosthesis can be actively controlled by a software retrofit.

Phase D: if evidence and permissions support it, evaluate accessible commercial research tooling or OEM integration with transparent costs, maintenance, usability and regulatory obligations. Do not market an unvalidated controller as a patient product. Noncommercial QNX license requires appropriate commercial arrangements before commercial use. Original MIT code remains reusable. Traceability does not establish IEC 62304/ISO 14971 compliance. Funding, partnerships and publication are aspirations, not commitments.

Human-centered objective: study how coordinated assistance could eventually support mobility confidence and independence, especially for people whose opposite limb is not fully able to compensate. Research findings, safety and patient choice take precedence over feature count or prizes.

## Interrupted-transfer decision, 3 December 2026

The host probe held the four hip and knee references at two cue times and measured both feet, external support and torso motion over 400 more steps. All 60 simulated transfers completed, 40 settled, and the right-foot peak at the late cue was zero under every controller. The team dropped the native scenario because the prespecified settling and force-contrast requirements failed. [Signed support impulse and both cue comparisons](../evidence/sprint/20261203-interrupt/report.md)
