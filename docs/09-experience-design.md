# Experience design — ReGain Research Studio

Brand working name: ReGain. Tagline: Two legs. One rhythm. Renewed confidence. Human-centered, calm, accessible, not hospital alarm aesthetics or claims of medical readiness. Prefer navy/teal, restrained neutral palette, readable sans serif; color plus text/icons for statuses. No third-party logos without rights.

## Screen 1 — Experiment setup
Show the purpose in one sentence, SIMULATION ONLY banner, model type and declared support constraints. Select synthetic profile, policy (local, mirroring, bilateral), scenario and seed before starting. Show target connection/build/version from real handshake; HOST-ONLY and QNX TARGET mode unmistakable. Run, pause, reset; changes locked during run. No clinical values or personal profile entry.

## Screen 2 — Live experiment
Center: actual physics model render or recorded frames from the active run, with biological side and virtual prosthesis distinguished. Overlay ground contacts, support constraints and phase; if plane constrained, show it. Side panel: left/right normal force in N and optional normalized body-weight ratio, valid contact flags, body pitch/rate, active model envelope, approved virtual command and supervisor decision. Timeline: force and synthetic limit, phase and command changes, telemetry gap markers, guest timing vs host RTT (separate units/clock). If disconnected or invalid, pause, show reason and last valid sample time; never display missing values as zero. Real run ID visible.

## Screen 3 — Comparison/evidence
Select matched run group; display all three arms with identical conditions and raw sample counts, completion status, primary proxy, support forces, saturation, failures and timing statistics. No winner badge unless data supports it; show trade-offs/negative outcomes. Export CSV/JSON evidence and reproducibility manifest; link requirement/test IDs and git SHA. No fabricated placeholder scores or hard-coded performance gains.

## Screen 4 — Fault demonstration (P0 simple controls)
Inject only synthetic invalid sensor/disconnect/delay through scenario runner; show independent supervisor decision, host pause and explicit reset. No physical safety action claims. More advanced disturbance controls P1.

## UX acceptance
Keyboard navigation, visible focus, readable font and units, reduced motion/offscreen render, legends not relying only on red/green, plain-language error reasons. Target one reliable local screen plus comparison pane if time tight. Do not create multi-tenant auth, dashboard backend, chatbot, marketing page or unrelated feature. Use real telemetry; clearly mark illustrative mockups.
