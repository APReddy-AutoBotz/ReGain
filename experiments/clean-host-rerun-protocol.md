# Clean-host video-path rerun

Frozen before measurement on 2026-12-04. Base `42fc2072989ba59aebd900e721148ea433c82392` includes `eb8348f`. All new receipts go in `evidence/final/20261204-clean-host/`. Compare with the last-polish attempts in place. This is a reliability check of the existing simulation.

## Order and admission

One gate immediately before each of A, B and C, then that block alone. For B, arrange the owner's reader first so that registration does not separate the gate from the fixture. Reserve the workstation and QNX guest for the active block. No builds, browser checks, host regression, other trials or background measurement jobs. An observer may retain the current runner's output and collect its failure evidence. Each block and each numbered trial is attempted at most once. A failed host gate ends this session, including later blocks. Report blocked or unattempted slots separately from failed trials. No retries, replacement runs or threshold changes.

Record UTC time and local offset, active Windows power scheme and effective mode, WSL VM working set and Linux memory counters, and QNX uptime through the existing authenticated local guest connection. Use guest-reported uptime or boot and current time, retaining the raw reply. Before sampling, finish those queries. Measure at least 30 elapsed seconds of Windows CPU using successive one-second deltas of GetSystemTimes. Average busy percentage is 100 × (kernel + user − idle) / (kernel + user), using the totals of those deltas. At the end record available and total physical bytes from GlobalMemoryStatusEx and the 15 largest process working sets with name, PID and bytes. Gate on the unrounded values: mean CPU **< 20%** and **available physical memory ≥ 30%**. Missing required telemetry blocks admission; record any error verbatim and disclose what could not be measured. Preserve the first gate record even when it rejects admission. Leave unrelated processes under owner control.

## A · T26 over SSH stdio

Run the frozen one-prosthesis matrix once, in its native order, using the last-polish invocation with the new evidence destination and this session's host-condition description:

```powershell
D:\ReGain\.venv\Scripts\python.exe -B -m experiments.role_equivalence evidence/final/20261204-clean-host/A/t26-stdio --transport stdio --owner-condition "Clean-host block A. See host-A.json. No other project measurements scheduled."
```

The frozen matrix has 10 conditioning and 120 scored sessions. Preserve the runner's startup deadline, abort behavior, stderr, session receipts, exit and offline equivalence readback. PASS requires a complete matrix, a successful command and physics readback (35,200 approvals, 140,800 substeps and all 130 final states), and exit 0. Record the failed slot and unstarted remainder on interruption. A measured block failure does not authorize a second attempt.

## B · T34 paired diagnostics

The owner registers the digest-verified paired reader (SHA-256 `297899947bf93b4651c10373823567c37856a3b9227c3b3d6a8014ecfe6fd400`) under the new session `final-t34-clean` from the QNX root console. Record registration and verify the expected session. Credentials stay in the owner's console. After gate B passes run once:

```powershell
D:\ReGain\.venv\Scripts\python.exe -B evidence/final/20261204-diagnostics/t34.py pair final-t34-clean evidence/final/20261204-clean-host/B/t34-pair
```

Use the frozen fixture's checks and timing. PASS requires both ankles ACTIVE for the eighth approved cycle, both STALE after the fixture stops its own identified supervisor, an age over 500 ms for each stale record, and exit 0. Keep the initial read even if already stale.

## C · Video-path workbench soak

Use the existing live workbench session lifecycle (`studio.two_live.WorkbenchRuns`), original pacing and the [P1.1 soak rules](soak-protocol.md). Fixed order:

| Slots | Count | Required path | Fault |
| --- | ---: | --- | --- |
| C01–C30 | 30 | Two-prosthesis X2 over TCP | Degraded off, no injection |
| C31–C40 | 10 | Two-prosthesis X2 over TCP | Degraded on, request the left policy stop after step 160 and before observation 41 |
| C41–C60 | 20 | Two-prosthesis X2 over SSH stdio | Degraded off, no injection |

Use right-to-left, zero initial velocity offset, restricted profile and the fixed 50 ms budget. Each executed slot starts a new workbench instance and native session ID, with the P1.1 90 s outer limit. Require actual transport evidence, READY, 260 paired approved intervals, 1,040 steps, completed status, clean native exit and zero unapproved steps. Fault slots must also show the workbench kill receipt before sequence 41 and 220 left degraded decisions while the right stays approved, following 40 bilateral ordinary approvals. Save launch, timestamps, config, native/host stderr, decision counts, terminal state, transport and failure class per slot. Continue to the next scheduled slot after preserving a failed slot.

The frozen paired workbench records `transport="stdio"` in its manifest; `protocol.two_guest.open_pair` launches a private SSH stdio process and accepts no TCP transport option. TCP in the one-prosthesis workbench is a different path. If C is admitted, report C01–C40 BLOCKED with zero launches. Run C41–C60 on the supported paired SSH path. Do not count substituted transports or alter source. If a preceding gate ends the session, report C as NOT RUN and disclose this separate limitation.

## Failure collection and close-out

On a startup failure before READY, immediately capture the current Windows process list and memory, guest `slog2info` and `pidin` process list, runner stderr and the latest host and guest message timestamps available from the logs. Collect these before sign-in checks, analysis, advancing to another slot or other diagnostics. Preserve each command, time, exit and capture error. Identify the clock and precision for each timestamp. If the frozen path did not emit a guest message time, record it as unavailable. Never equate a host file modification time with a guest timestamp.

Use the P1.1 failure classes: sign-in unavailable/expired, startup before READY, host deadline, guest-reported error, transport error, physics abort, other. Give counts and the observed symptom, distinguishing the class from its cause. For a blocked block keep the denominator at zero attempted. Report gate conditions, exits, passes, failure counts and limitations for A, B and C. Compare the initial last-polish SSH interruption and 0.602 s T34 first read with this session only where there is a measured outcome. Add one linked entry in the gate ledger and open one evidence-only PR for owner review.

## Amendment · recording-conditions T26 · 5 December 2026

The owner authorized one prospective T26 SSH stdio run on the recording workstation as currently configured. The four clean-host admissions above retain their original criteria and results. Store this run separately in `evidence/final/20261205-recording-t26/`. This amendment applies only to the new T26 run. It schedules no T34 or video-path soak.

Verify ordinary QNX sign-in and the pinned controller digest before the attempt. Leave the host as the owner configured it. Record the start and end time of one 30-second Windows CPU sample and the available and total physical bytes at its end, using the same GetSystemTimes and GlobalMemoryStatusEx definitions as the clean-host protocol. Record percentages at full precision. CPU and memory are descriptive observations with no admission thresholds. If sampling fails, preserve the error and proceed with the single native attempt. Do not add a synthetic recording workload or close other applications. Report whether active video capture was verified.

Run exactly once, in the frozen order, with no concurrent ReGain build, browser suite or host test:

```powershell
D:\ReGain\.venv\Scripts\python.exe -B -m experiments.role_equivalence evidence/final/20261205-recording-t26/A/t26-stdio --transport stdio --owner-condition "Recording workstation as configured by owner. CPU and available memory recorded in host-conditions.json. No resource admission thresholds."
```

Use the existing frozen native controller, startup and per-command deadlines, interruption behavior, and independent offline command and physics checks. PASS requires runner exit 0, all 10 conditioning and 120 scored sessions complete, both equivalence checks PASS, 35,200 matching approvals, 140,800 substeps and 130 matching final states. Preserve stdout, stderr, receipts, start/end times, exit and failure captures as specified above. On failure report the class, attempted and unstarted counts, and available timing evidence. No retry. One run describes this execution only. Publish the amendment and outcome on PR #23.

## Second amendment · recording video path · 5 December 2026

Run B then C on the workstation as configured by the owner. Evidence root: `evidence/final/20261205-recording-video-path/`. One attempt for B and for each ordered C slot, without replacement or retry. Before each block, record one 30-second aggregate Windows CPU sample and the final available and total physical bytes using the T26 amendment's definitions. These values are descriptive. Record any missing measurement. No admission threshold, synthetic workload or change to other applications. Verify the absence of other ReGain native sessions, workbench and preview servers, builds, browser suites and host tests before beginning. Check again at close-out. Record whether active video capture was verified.

**B · paired diagnostics.** Through the existing ordinary guest sign-in verify the deployed controller identity and the staged paired reader digest `297899947bf93b4651c10373823567c37856a3b9227c3b3d6a8014ecfe6fd400`. The owner registers the reader from their root console under the new name `final-t34-recording`. Confirm the reader's identity and session and that no other paired controller is active immediately before the run. The reader is distinct from a paired controller. Invoke the frozen fixture exactly once:

```powershell
D:\ReGain\.venv\Scripts\python.exe -B evidence/final/20261204-diagnostics/t34.py pair final-t34-recording evidence/final/20261205-recording-video-path/B/t34-pair
```

The fixture requires both ankles ACTIVE at approved cycle 8, then STALE beyond 500 ms on both ankles after stopping its own verified supervisor, and exit 0. Preserve its raw device reads, timing, runner/native logs and exit.

**C · 20 paired SSH workbench transfers.** Use the production `studio.two_live.WorkbenchRuns` lifecycle, X2, two prostheses, right-to-left, zero offset, restricted profile and 50 ms policy budget. R01–R10 have degraded mode off and no fault. R11–R20 have degraded mode on. Request the left stop through the workbench after step 160 and before observation 41. Preserve the actual request step and acknowledged boundary. Each slot gets its own workbench instance and native session ID. Apply the 90-second outer limit and close the instance after its slot. Launch no HTTP server. Keep native and runner stderr, host timestamps, configuration, READY, interval receipts, terminal status and closure for each slot.

Require READY, 260 ordered and freshly approved paired intervals, four authorized substeps per interval, 1,040 total steps, completed status, native exit 0 and zero unapproved steps. Check both joint decisions, the session/sequence and echoed host timestamp against the corresponding observation, and the applied controls against the native pair. R01–R10 require bilateral ordinary approval throughout and zero kill events. R11–R20 require a left kill request at step 160 and acknowledgement before sequence 41, 40 ordinary left approvals followed by 220 left degraded decisions and 260 ordinary right approvals. Never adjust a delayed injection retrospectively.

On a startup failure before READY, perform the failure collection above immediately, including Windows process and memory snapshot, guest `slog2info` and process list, runner stderr, and the last available host and guest message timestamps with clock labels. Preserve unavailable timestamps and capture errors explicitly. Complete capture before advancing to the next slot. Use P1.1 failure classes, keeping failures outside those named classes in `other` with the observed reason. Report attempted, passed and failed counts by class for each block, measured host conditions, and final server/process checks. Publish one evidence-only PR and one ledger entry.
