# Evidence and reproducibility

The [G0-A inventory](g0-a/result.md) records the native setup blocker. The [G0-B results](g0-b/) contain the host solver measurements. Files named `*.template.*` are blank evidence forms. Keep raw working runs in ignored runs/ and publish selected synthetic evidence here. Exclude patient data, licenses, target images, credentials and large binary captures.

G1 includes the [original failed support check](g1/20261128-ankle-v1/report.md) and the [free-pitch alternate](g1/20261128-free-pitch/report.md), each with its freeze commit, compressed solver samples, per-trial results and manifest.

The [WSL2/QEMU setup record](g0-a/20261128-wsl-qemu/report.md) covers KVM permissions, acceleration, software emulation and the licensed target setup checkpoint. G2 includes [portable guard checks](g2/guard/host-tests.txt) and the [matched HOST-ONLY controller study](g2/runner/20261128-matched-v1/report.md) with per-request and per-physics-step evidence.

The [November 29 native checkpoint](g0-a/20261129-native/checkpoint.md) connects the guest identity, deployment receipts, IPC, timeout and priority trials, host fixture exchange, trace permission result and the paired QNX-to-MuJoCo feedback tests. Raw failed attempts remain accessible from that checkpoint.

For each gate and trial, record exact commands, exit codes, stdout/stderr, environment, QNX target identity, commit SHA, source/model/profile hashes, seed, controller, scenario, physics mode, clock domains, declared constraints, sample counts, run outcome, metric definitions, failures and limitations. Use run-manifest.template.json and test-result.template.md. Add actual reviewed results by run ID; preserve unfavorable outcomes. No synthetic charts presented as actual measurements. Lockstep experiments and paced timing runs must be separately labelled.

Recommended layout: evidence/g0-a/ (native boot/build/IPC/timeout/replay/trace), evidence/g0-b/ (model provenance, force/contact and command response), evidence/g1/ (predeclared authority sweep, transfer, thresholds), evidence/g2/ (native supervision/races/priorities and causal bridge), evidence/g3/ (all trials incl. passive/ablation, timing and optional trace), evidence/g4/ (UX), evidence/g5/ (clean reproduction and license review). Do not create empty success reports. Use actual git SHA and tested commands in submission.

Use manifest fields for model support, force definition, protocol/config hashes, authority or final comparison, frozen threshold, applied command provenance, termination/degraded state and clock domains. Replay/host-only evidence is not integrated target proof.

The [G2 gate report](g2/20261129-close/report.md) links the native scheduling matrix, fault races, pending-request STOP and restart tests, estimator, policy, wire and host-gate audits, including unsuccessful attempts.

The [G3 native evaluation](g3/20261129-native/report.md) links the frozen 100 Hz timing protocol, native matched comparison, controls and physics rows, missed releases and independent audits.
