# Host <-> QNX protocol and telemetry

Draft v1, revised v0.2; freeze minimal schema, units and golden fixture before parallel work; version subsequent changes. Document any version changes and add matching fixtures.

## Transport
Use a private local VM networking path verified from host to guest; explicit bind address and configurable port (example 46180, not an assumed available port). Prefer simple length-prefixed TCP request/reply with one in-flight request and bounded reads/writes; if transport overhead is unacceptable evaluate fixed bounded datagrams with sequence validation. No public listeners, internet service, real device endpoints or credentials. Reject oversized frames before allocation (initial 16 KiB max). Use bounded versioned UTF-8 JSON host-to-guest initially; change only after measured bottleneck. Native IPC uses bounded typed initialized records with explicit version/size, alignment/encoding and validation, no pointers. No raw native struct across OS boundaries. Validate schema/types/finite numbers and reject unknown critical fields; document noncritical extensions. The network is not the real-time guarantee.

## Messages
HELLO / HELLO_ACK: version, session_id, mode (LOCKSTEP or PACED), capabilities, target build id, target OS; negotiate version or refuse.
RESET / RESET_ACK: new run/session identity, immutable synthetic profile identifier/hash, model hash, policy, period; reset estimator and supervisor. Do not update limits mid-run.
OBSERVATION: version, session_id, monotonically increasing seq, sim_time_s, host_sent_monotonic_ns (opaque echoed token only; avoid precision loss using decimal string), validity flags, left/right normal_force_n, resultant_force_n (nullable if unavailable), contact and optional world ground_force_vector_n, left/right joint position_rad and velocity_rad_s, torso_pitch_rad and pitch_rate_rad_s, COM x/z and velocity, optional support force and CoP. Document coordinate convention; invalid values null plus flags.
REGISTER (native internal): independently validated observation, model/profile, session/seq/generation, target receipt and deadline; supervisor owns pending receive ID. Independent bounded dispatch after confirmed registration. PROPOSAL (native internal): session/seq/generation, authorized sender, phase, candidate prosthetic virtual command, proposed constraint reason, target receipt/compute timestamps.
RESPONSE: version, session_id, seq, status APPROVED/REJECTED/STOP (optional DEGRADED_APPROVED only after T18), approved virtual command (nullable; only APPROVED or validated DEGRADED_APPROVED), reason enum, phase, active constraints, QNX receipt/compute/approval monotonic timestamps, build id.
STOP / ACK: explicit termination; no further commands until new RESET. ERROR: versioned reason and bounded diagnostic.

Use one chosen virtual command quantity (e.g., model-specific dimensionless control input or virtual torque in N*m, explicitly declared in model manifest). Never label dimensionless ctrl as measured physical torque. Range, rate and mapping defined only for the model; never emit real actuator commands.

## Guard invariants
- One active session; monotonic sequence; reject repeated, skipped (unless explicitly reset), out-of-order or wrong-session commands.
- Finite values only; invalid observation flags cause rejection or documented simulation stop.
- On target, freshness/deadline assessed using target receipt age and target monotonic time; host RTT/watchdog using host clock. No host-vs-guest epoch subtraction.
- Supervisor never synchronously waits on policy. One logical terminal outcome per request, not guaranteed delivery. Handle timer/pulse stale generation, delayed/missing pulse (recheck monotonic deadline), disconnect/unblock, canceled sender, failed reply, duplicate/late proposal and receive-ID lifecycle. STOP latch prohibits all commands until explicit reset/new session. DEGRADED is a separate latched state entered before terminal STOP only with fresh valid observations and separately validated pre-run configuration; never return to ACTIVE automatically.
- Candidate never exposed as approved by ingress. Supervisor identity/provenance and status are required.
- Host validates response version, sequence, session, validity, status and watchdog before advancing physics. Apply virtual command only for APPROVED or explicitly enabled validated DEGRADED_APPROVED; on timeout/disconnect/STOP/REJECTED pause, label run terminated and discard in-flight response.
- Immutable requested policy/profile per run; separately authorized degraded supervisor state is not a user policy change; explicit reset for new experiment.

## Telemetry
One row per request including run_id, seq, mode, sim_time_s, host_elapsed_ns, host_rtt_ns, guest_service_ns, guest_policy_ns, guest_supervisor_ns, guest_effective_priority if available, result/status, reason, actual applied ctrl, observation and subsequent state. Write asynchronously or outside timed path; log dropped records, never silently fill gaps. Metadata records clock domains, tool versions, model/config hashes, test ID, seed, platform and timing mode. Store raw measured values, not rendered chart values. Use JSONL or CSV with explicit schema version, separate metadata JSON and summarized metrics. Avoid PII entirely.

## Acceptance
Golden roundtrip fixture, wrong version, truncated/oversized input, malformed JSON, NaN/Inf, replay, cross-session, latency, timeout, supervisor death, disconnect and reset tests. Test cancel/disconnect/unblock, timeout/proposal race, stale pulses, effective priorities and one logical terminal outcome. Verify no physics step occurs from an unapproved message; DEGRADED_APPROVED only for separately enabled validated mode. Portable tests do not replace QNX IPC integration evidence.
