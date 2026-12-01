# Four-arm matched transfers (NATIVE-QNX)

Branch `codex/v2-two-prosthesis`, measured revision `d47fe92c889d20a85154700c72b9548adea7522f`. Both ankles were commanded in all arms. Hips and knees used the same model driver. Each foot's envelope was 0.80 model weight. Passive conditioning was host-only. [Run manifest](matched/manifest.json)

| Movement | Arm | Completed | Window peak on initially loaded foot, N |
|---|---|---:|---:|
| right-to-left | L2 | 10/10 | 258.222 to 258.896 |
| right-to-left | X2 | 10/10 | 234.707 to 235.009 |
| right-to-left | X2-ablation | 10/10 | 258.211 to 258.873 |
| right-to-left | Passive | 10/10 | 270.287 to 270.364 |
| left-to-right | L2 | 10/10 | 258.222 to 258.896 |
| left-to-right | X2 | 10/10 | 234.707 to 235.009 |
| left-to-right | X2-ablation | 10/10 | 258.211 to 258.873 |
| left-to-right | Passive | 10/10 | 270.287 to 270.364 |

The following ranges are signed X2 minus baseline over the ten matched contrasts in each column. In every pair, the primary peak fell by more than 2% of model weight. All forty combined comparisons failed on external support. See the individual outcomes for the direction and magnitude of every trade-off. [All pairs and guard outcomes](matched/results.json)

| Metric | Right to left vs L2 | Right to left vs ablation | Left to right vs L2 | Left to right vs ablation |
|---|---:|---:|---:|---:|
| Loaded foot peak resultant (N) | -23.8872 to -23.5153 | -23.8643 to -23.5041 | -23.8872 to -23.5153 | -23.8643 to -23.5041 |
| Loaded foot peak normal (N) | -23.8976 to -23.5181 | -23.8745 to -23.5067 | -23.8976 to -23.5181 | -23.8745 to -23.5067 |
| Left peak resultant (N) | 1.5495 to 1.58857 | 1.53474 to 1.58796 | -23.8872 to -23.5153 | -23.8643 to -23.5041 |
| Right peak resultant (N) | -23.8872 to -23.5153 | -23.8643 to -23.5041 | 1.5495 to 1.58857 | 1.53474 to 1.58796 |
| Peak normal excess (N) | -23.8976 to -23.5181 | -23.8745 to -23.5067 | -23.8976 to -23.5181 | -23.8745 to -23.5067 |
| Excess duration (s) | -0.0075 to -0.005 | -0.0075 to -0.005 | -0.0075 to -0.005 | -0.0075 to -0.005 |
| Integrated normal excess (N s) | -9.07937 to -8.94769 | -9.07275 to -8.94543 | -9.07937 to -8.94769 | -9.07275 to -8.94543 |
| Peak horizontal support (N) | -0.102548 to -0.0572119 | -0.119572 to -0.0580319 | -0.102548 to -0.0572119 | -0.119572 to -0.0580319 |
| RMS horizontal support (N) | 0.0200043 to 0.0311335 | 0.0132322 to 0.0256099 | 0.0200043 to 0.0311335 | 0.0132322 to 0.0256099 |
| Peak vertical support (N) | 0 to 0 | 0 to 0 | 0 to 0 | 0 to 0 |
| RMS vertical support (N) | 0 to 0 | 0 to 0 | 0 to 0 | 0 to 0 |
| Peak support moment (N m) | 0 to 0 | 0 to 0 | 0 to 0 | 0 to 0 |
| RMS support moment (N m) | 0 to 0 | 0 to 0 | 0 to 0 | 0 to 0 |
| Peak pitch (rad) | -0.000383848 to -0.00031822 | -0.000399785 to -0.000358859 | -0.000383848 to -0.00031822 | -0.000399785 to -0.000358859 |
| Peak pitch rate (rad/s) | 0.00163441 to 0.00302251 | 0.0015474 to 0.0029214 | 0.00163441 to 0.00302251 | 0.0015474 to 0.0029214 |
| Minimum COM height (m) | 0.000416096 to 0.000418079 | 0.000416215 to 0.000417111 | 0.000416096 to 0.000418079 | 0.000416215 to 0.000417111 |
| Left command variation | 0.340326 to 0.384281 | 0.34031 to 0.381401 | -0.0286521 to -0.0256834 | -0.0262942 to -0.0248628 |
| Left peak absolute command | 0.134284 to 0.134842 | 0.134278 to 0.134835 | -0.0139361 to -0.0136498 | -0.0139418 to -0.013609 |
| Left peak slew (1/s) | 1.77636e-15 to 1.77636e-15 | 1.77636e-15 to 1.77636e-15 | -0.168374 to 0 | 0 to 0 |
| Right command variation | -0.0286521 to -0.0256834 | -0.0262942 to -0.0248628 | 0.340326 to 0.384281 | 0.34031 to 0.381401 |
| Right peak absolute command | -0.0139361 to -0.0136498 | -0.0139418 to -0.013609 | 0.134284 to 0.134842 | 0.134278 to 0.134835 |
| Right peak slew (1/s) | -0.168374 to 0 | 0 to 0 | 1.77636e-15 to 1.77636e-15 | 1.77636e-15 to 1.77636e-15 |

Matched starting states and repeated outcomes passed. The simulation used one supported planar plant, two prescribed movements and five velocity offsets. The two repeats test deterministic execution. They do not measure biological variability. [Protocol](../../../experiments/v2-matched-protocol.md) / [Original requests and replies](matched/cycles.jsonl.gz) / [Measured solver rows](matched/substeps.csv.gz)
