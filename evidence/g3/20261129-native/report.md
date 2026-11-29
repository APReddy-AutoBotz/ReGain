# G3 native evaluation results

**The native comparison completed 120/120 transfers. The paced system missed its 10 ms target in both load conditions.** These results come from the QNX 8.0.0 x86_64 guest and the Windows MuJoCo 3.3.7 free-pitch Walker. The design was committed at 07:40:16 IST in `3c3fc064ca308fadbb346ee3ffe369e91b7cd826` and the implementation froze at 07:49:30 IST in `3052f67b32bbcea60a1c24a1dfe699a529c991f4` on `codex/g3-native-evaluation`. The timing study started at 07:49:49 IST and the matched study at 07:50:38 IST. [Frozen design](../../../experiments/g3-protocol.md) · [Runtime and model hashes](../../../experiments/g3-runtime-v1.json) · [Guest verification](target.json)

## Paced 100 Hz results

| Guest condition | Scheduled | Attempted | Late attempts | Skipped releases | Completed on time | QNX service p99 (ms) | End-to-end p99 (ms) | Hard timeouts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No added load | 780 | 749 | 25 | 31 | 724 / 780 | 0.794 | 11.626 | 0 |
| Added CPU load | 780 | 645 | 120 | 135 | 525 / 780 | 4.747 | 13.170 | 0 |

Each scheduled release had 10 ms to receive approval and finish four physics substeps. The three loaded trials consumed 42.3–44.2% of one guest vCPU. All 1,394 attempted requests received a valid approval and had all four native stage timings. Skipped releases advanced zero physics steps. The 250 ms hard watchdog stayed clear. Host completion uses the Windows performance counter. Native service and the load worker use separate QNX clocks. [Six trials, stage quantiles and maxima](paced/report.md) · [All 1,560 slots and independent audit](paced/audit.json)

## Matched controller comparison

Ten native passive conditioning sessions produced the initial states for six arms, two synthetic loading envelopes, five velocity offsets and two repeats. The native supervisor approved 31,200 scored requests and 4,000 conditioning requests. [Matched trial results](matched/report.md) · [All signed contrasts](matched/results.json)

Each cell below counts pairs in which C met all frozen force, support, posture and command criteria. A profile-wide improvement required 10/10.

| Envelope | Local active A | Mirroring B | Phase reference | C-ablation |
|---|---:|---:|---:|---:|
| nominal | 0/10 | 10/10 | 10/10 | 0/10 |
| restricted | 0/10 | 10/10 | 10/10 | 0/10 |

Under the restricted envelope, C reduced peak opposite-foot resultant force by 22.03–22.28 N versus A. At zero initial velocity offset, the normal-force excess integral went from 10.463 to 1.914 N·s. RMS horizontal support went from 9.092 to 9.147 N, and total command variation went from 0.390 to 0.775. The restricted pairs failed the horizontal support criterion. In the nominal profile the peak reduction versus A was only 0.70–0.77 N, below the frozen 5.60 N effect threshold. The matched report includes the separate passive and ablation outcomes. [Matched trial results](matched/report.md) · [All signed contrasts](matched/results.json)

Both repeats matched within the frozen 1e−8 tolerance. An offline readback independently reintegrated 140,800 substeps from the live native decisions, reproduced 35,200 recorded observations and checked the final state of all 130 sessions. [Decision and metric audit](matched/audit.json) · [Physics readback](matched/physics-readback.json)

The first offline metric audit stopped while restoring a saved state because the MuJoCo binding requires a writable array. The corrected reader copied the same state values and audited the original run files. All 60 repeat pairs had bit-identical command sequences and numerical physics rows. [First audit diagnostic](matched/audit-01.txt) · [Corrected audit](matched/audit.json)

## Disposition and reproduction

T06, T10 and T17 passed for the matched matrix, repeatability and passive/ablation characterization. T09 measurement coverage passed. The NFR-02 target of on-time completion in every scheduled slot failed on this setup. T14 kernel tracing remains blocked by guest privilege as documented in G2. The results apply to this supported simulated maneuver, these envelopes, and this VM and host. [T14 capability result](../../g0-a/20261129-native/checkpoint.md)

With the frozen artifacts deployed on the licensed guest and the private SSH session open, run the commands below from the checkout using a new output directory. Both original experiment commands returned 0. The two timing verdicts are recorded separately in the summary. [Paced command](paced-command.txt) · [Matched command](matched-command.txt) · [All 58 host regression tests](host-regression-final.txt) · [Pacing unit tests](paced-build/host-tests.txt)

```powershell
.\.venv\Scripts\python.exe -B -m experiments.paced_native runs/g3-paced-new
.\.venv\Scripts\python.exe -B -m experiments.matched_native runs/g3-matched-new --freeze experiments/g3-protocol.md
.\.venv\Scripts\python.exe -B evidence/g3/20261129-native/audit_paced.py runs/g3-paced-new
.\.venv\Scripts\python.exe -B -m experiments.audit_matched_native runs/g3-matched-new
.\.venv\Scripts\python.exe -B -m experiments.readback_matched_native runs/g3-matched-new
```

Review the native tradeoffs and the missed timing target before the G4 workbench gate.
