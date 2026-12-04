# Clean-host session 2

The owner authorized a new session on 4 December 2026 after freeing host memory. Its evidence root is `evidence/final/20261204-clean-host-02/`. The [original protocol](../../../experiments/clean-host-rerun-protocol.md) at `b959991` applies, with this directory substituted for the first session's output root. The [first gate and report](../20261204-clean-host/report.md) remain under their original path and commit `d806d09`.

Use the [original gate command](../20261204-clean-host/host-A-command.md) once with the new output root. If all admission checks pass, start the frozen T26 SSH stdio matrix immediately and run it once in isolation. Retain all output and collect any pre-READY failure diagnostics before classifying the failure. If the gate fails or lacks required telemetry, stop before launching T26. Later blocks retain their order and require their own admission gates.
