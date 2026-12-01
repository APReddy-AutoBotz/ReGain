# Stage B mechanical authority

**T27 GO (HOST-ONLY).** All 20 reference transfers and all twenty passive transfers completed. The independent readback checked 166,400 scored substeps and all forty signed contrasts. [Solver readback](authority/readback.json)

| Movement | Commanded ankle | Opposite foot | High minus low peak resultant, N | T27 |
|---|---|---|---:|---|
| right-to-left | left | right | +39.5174 to +40.0542 | PASS |
| right-to-left | right | left | +41.5510 to +41.7706 | FAIL, support on 10/10 |
| left-to-right | left | right | +41.5510 to +41.7706 | FAIL, support on 10/10 |
| left-to-right | right | left | +39.5174 to +40.0542 | PASS |

The contrast sign was positive in all four cells. In the two failed cells the force-relieving pulse increased external support beyond the frozen limit. Each ankle qualified in one direction on the first plant. No alternative setting was used. The host study uses C's subtractive load adjustment only on the qualified ankle in each direction. [All pairs and individual trials](authority/results.json)

**T26 PASS on both transports.** Each reproduced the 35,200 G3 commands bit for bit, replayed all 140,800 substeps and matched all 130 final states. All 76 host tests passed. [SSH](t26-stdio/equivalence.json) / [TCP](t26-tcp/equivalence.json) / [Host tests](host-regression.log)

Measured branch `codex/v2-two-prosthesis` at `9cce43086f2c0593845317ec6de342a17453a272`. The owner confirmed heavy applications were closed. Commands, timestamps and exits are recorded for the [sweep](sweep-command.json) and [regression](commands.jsonl). Simulated transfers use a supported planar model and fixed hip and knee control. Stage C proceeds with the prospectively declared four arms and both directions.
