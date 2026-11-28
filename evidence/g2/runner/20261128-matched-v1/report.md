# Matched portable controller results

**HOST-ONLY. All 120 transfers completed.** In the restricted-envelope profile, C reduced peak right-foot resultant by 22.03–22.28 N relative to local active control A. The time integral and duration above the envelope also fell. C used more horizontal support and more total command movement. The prespecified multi-metric rule therefore failed against A and C-ablation in every restricted pair. It passed against B and the phase reference in both profiles. [Frozen decision rules](../../../../experiments/matched-host-protocol.md) · [All trial outcomes and signed contrasts](results.json)

Branch `codex/g2-portable`, freeze and executed source `096ce9abb8bd01bc395fd6139e4ce545ab83a215`. Freeze November 28, 2026 at 22:43:39 IST. The run finished at 17:16:55 UTC / 22:46:55 IST. The review covers host portions of T06, T10 and T17 for R-07, R-10 and R-19. Native QNX supervision, IPC and comparative timing remain NOT RUN. [Environment, input and library digests](manifest.json)

## Central initial condition

The tables give the declared 0 m/s root-velocity offset. Each repeat met the 1e−8 reproducibility tolerance. The right-foot peak is the norm of the summed world-frame ground reaction in the 0.4–1.2 s window. Duration and integral use the positive right **normal** force excess over the configured envelope. RMS support and total command variation cover the entire scored run.

| Nominal 279.98 N envelope | Peak right resultant (N) | Excess duration (s) | Excess integral (N·s) | RMS horizontal support (N) | Total command variation |
|---|---:|---:|---:|---:|---:|
| A · local active | 257.68 | 0 | 0 | 9.092 | 0.390 |
| B · mirroring | 265.36 | 0 | 0 | 16.364 | 0.323 |
| C · bilateral | 256.95 | 0 | 0 | 9.093 | 0.390 |
| C-ablation | 257.67 | 0 | 0 | 9.093 | 0.390 |
| Phase reference | 270.24 | 0 | 0 | 11.516 | 0.280 |
| Passive reference | 270.24 | 0 | 0 | 11.675 | 0 |

| Restricted 223.98 N envelope | Peak right resultant (N) | Excess duration (s) | Excess integral (N·s) | RMS horizontal support (N) | Total command variation |
|---|---:|---:|---:|---:|---:|
| A · local active | 257.68 | 0.4200 | 10.463 | 9.092 | 0.390 |
| B · mirroring | 265.36 | 0.4175 | 16.797 | 16.364 | 0.323 |
| C · bilateral | 235.40 | 0.4100 | 1.914 | 9.147 | 0.775 |
| C-ablation | 257.67 | 0.4200 | 10.462 | 9.093 | 0.390 |
| Phase reference | 270.24 | 0.4175 | 18.540 | 11.516 | 0.280 |
| Passive reference | 270.24 | 0.4175 | 18.540 | 11.675 | 0 |

## Paired outcomes across the five velocities

Entries are signed C minus baseline ranges. Each cell spans five fixed perturbations with two deterministic repeats. Improvement passes count comparisons meeting the complete frozen rule for peak, exposure, body state, support and command bounds. Finite changes in command variation are reported even when slew stayed within bounds.

| Envelope | Baseline | Δ peak (N) | Δ duration (s) | Δ integral (N·s) | Δ RMS horizontal support (N) | Improvement passes |
|---|---|---:|---:|---:|---:|---:|
| Nominal | A | −0.77 to −0.70 | 0 | 0 | −0.001 to +0.030 | 0/10 |
| Nominal | B | −8.54 to −8.28 | 0 | 0 | −7.281 to −7.240 | 10/10 |
| Nominal | C-ablation | −0.76 to −0.69 | 0 | 0 | −0.002 to +0.001 | 0/10 |
| Nominal | Phase | −13.43 to −13.17 | 0 | 0 | −2.516 to −2.397 | 10/10 |
| Restricted | A | −22.28 to −22.03 | −0.0100 to −0.0050 | −8.585 to −8.452 | +0.041 to +0.084 | 0/10 |
| Restricted | B | −29.96 to −29.76 | −0.0075 to −0.0025 | −14.904 to −14.795 | −7.231 to −7.198 | 10/10 |
| Restricted | C-ablation | −22.28 to −22.03 | −0.0100 to −0.0050 | −8.581 to −8.452 | +0.039 to +0.054 | 0/10 |
| Restricted | Phase | −34.85 to −34.66 | −0.0075 to −0.0025 | −16.652 to −16.537 | −2.466 to −2.355 | 10/10 |

At the central restricted condition, C increased peak horizontal support from 13.68 to 13.79 N relative to A. Across all 120 trials, applied vertical support and external pitch moment were zero, maximum absolute torso pitch was 0.0642 rad and minimum COM height was 0.7633 m. All terminal dwells completed. C's total command variation increased by 0.376–0.415 relative to A under the restricted envelope. The two profiles differed only in the right-side normal force threshold. Biological motor capability and reference motion were identical.

## Reproduction and readback

From the repository root, use the pinned G0 Python environment, and build the host policy and supervisor libraries following the [portable controller instructions](../../../../controller/policy-methods.md). Use a fresh directory on each run. Substitute that directory in both the runner and audit commands below.

```powershell
.\.venv\Scripts\python.exe -m unittest -v experiments.test_matched_host
.\.venv\Scripts\python.exe -m experiments.matched_host runs/my-matched-run
.\.venv\Scripts\python.exe -m experiments.audit_matched_host runs/my-matched-run
```

All three commands exited 0. The first ran four unit tests, including a development-only passive run at 0.007 m/s and an exact comparison between gated conditioning and the accepted G1 integration state. An earlier development launch stopped before physics because the policy constructor required a built-in float for model weight. The runner converts that value at the adapter boundary.

The comparison printed `HOST-ONLY matrix PASS: 120/120 completed`. Readback counted 124,920 physics rows, 31,200 approved scored requests, zero stopped requests and 4,000 separate zero-input conditioning approvals. It checked each recorded scored substep against the corresponding approval, command and slew, reconstructed all 120 primary peaks directly from the XYZ components, and recomputed each trial's envelope duration and integral. Source and output are available for independent inspection. [Raw physics](physics.csv.gz) · [Per-request observations and approvals](requests.jsonl.gz) · [Conditioning approvals](conditioning.jsonl.gz)

A clean checkout at the public source freeze `4d3c2ebd500f1f2dfebc7cb78e17f72bcfb07731` independently rebuilt both host libraries, passed all 36 tests present at that freeze, completed all 120 transfers, and passed the evidence audit. Both freeze commits have Git tree `9ddda1c5229c938d3aea85e628cbae8f340bfef6`. The two runs produced identical SHA-256 digests for the full results JSON (`494dd4d4730b5081ae2a02b46b91fcc6f1d18c2f24214fd425e8847d38e32f99`) and decompressed physics CSV (`54bb8c96b07b19ca11f851e13e097f2bac05af377b2846029f7a3a7b8dda8df9`). Host monotonic tokens are specific to each run. [Second execution manifest](reproduction-manifest.json)

The results JSON digest above uses the Windows runner's CRLF line endings. Git stores JSON with LF endings per the repository attributes. The LF file's SHA-256 is `e8113197753eba1ec14d59ee5a21539a2d75786242e3eced412268bf5cc61235`.

This is one sagittal supported transfer on one synthetic plant. The fixed initial velocities describe within-model variability. The 1 s host watchdog protected a lockstep experiment, and this run provides no native QNX latency measurements. Final integrated comparison and owner review are pending.
