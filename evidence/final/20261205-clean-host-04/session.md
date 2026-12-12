# Clean-host session 4 · host preparation

On 5 December the owner requested closing unnecessary applications to make resources available for the gated test. This session uses `evidence/final/20261205-clean-host-04/` and the [protocol committed at `b959991`](../../../experiments/clean-host-rerun-protocol.md). The [three earlier gates](../20261205-clean-host-03/report.md) remain recorded in PR #23.

Before admission, identify idle local ReGain workbenches and static preview servers by their launch command, listener and workbench state. Preserve terminal workbench runs before closing their servers. Document the closures and the distinction between prep measurements and the official gate. Keep the guest, its authenticated SSH connection, the active Codex process tree and Windows services running.

Take the [preregistered gate](../20261204-clean-host/host-A-command.md) once with this session's evidence root. Only a complete passing receipt starts the frozen T26 SSH stdio matrix. If either threshold fails or telemetry is incomplete, preserve the single gate receipt and stop. Preserve any native failure and collect pre-READY failure evidence before analysis. No retries.
