# Clean-host session 3

On 5 December 2026 the owner authorized a third clean-host session after reducing host CPU load. The [protocol at `b959991`](../../../experiments/clean-host-rerun-protocol.md) applies. Use `evidence/final/20261205-clean-host-03/` as this session's output root. The [first gate](../20261204-clean-host/report.md) and [second gate](../20261204-clean-host-02/report.md) remain in PR #23.

Run the [original admission check](../20261204-clean-host/host-A-command.md) once with the new output root. Launch the frozen T26 SSH stdio matrix once, immediately and in isolation, only on a complete passing receipt. Preserve a failed or incomplete gate and stop. Capture any pre-READY failure before analysis, as specified in the protocol.
