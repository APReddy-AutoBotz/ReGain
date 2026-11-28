# Evidence and reproducibility

No measurements or executed tests exist yet. This directory contains templates, not results. Keep raw working runs in ignored runs/; selectively publish reviewed synthetic evidence here. Do not commit patient data, licenses, target images, credentials or large binary captures.

For each gate and trial, record exact commands, exit codes, stdout/stderr, environment, QNX target identity, commit SHA, source/model/profile hashes, seed, controller, scenario, physics mode, clock domains, declared constraints, sample counts, run outcome, metric definitions, failures and limitations. Use run-manifest.template.json and test-result.template.md. Add actual reviewed results by run ID; preserve unfavorable outcomes. No synthetic charts presented as actual measurements. Lockstep experiments and paced timing runs must be separately labelled.

Recommended layout: evidence/g0-a/ (native boot/build/IPC/timeout/replay/trace), evidence/g0-b/ (model provenance, force/contact and command response), evidence/g1/ (predeclared authority sweep, transfer, thresholds), evidence/g2/ (native supervision/races/priorities and causal bridge), evidence/g3/ (all trials incl. passive/ablation, timing and optional trace), evidence/g4/ (UX), evidence/g5/ (clean reproduction and license review). Do not create empty success reports. Use actual git SHA and tested commands in submission.

Use manifest fields for model support, force definition, protocol/config hashes, authority or final comparison, frozen threshold, applied command provenance, termination/degraded state and clock domains. Replay/host-only evidence is not integrated target proof.
