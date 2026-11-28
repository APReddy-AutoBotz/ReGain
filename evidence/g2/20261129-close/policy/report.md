# Native estimator, policy and command validation

The QNX 8.0.0 guest passed 59 estimator and policy checks against the fixed synthetic fixtures. Both cold starts, debounce, noisy transitions, invalid observations and recovery produced their expected states. The fixture calls the production estimator directly. The normal control response reports phase as `UNREPORTED`. [Fixed inputs and criteria](protocol.md) · [Native readings and 59 checks](phase-native-01.txt) · [Executable identity](phase-deploy.txt)

For the same 25 N left and 85 N right normal forces, the bilateral controller's 36th candidate was 0 at a 1.0-model-weight envelope and −0.22028694 at a 0.8 envelope. With 79 N right normal force, adding 60 N of shear changed the right resultant to 99.20 N and the restricted candidate from 0 to −0.05521089. The ablated controller gave the same candidate at 75 and 85 N of continuous right load. These are policy responses to fixed inputs. G3 measures comparative outcomes. [Native series](phase-native-01.txt)

| T07 test | Observed outcome |
|---|---|
| Native wire suite, 17 cases | Eleven invalid submissions produced READY only. A duplicate after an accepted request produced zero additional decisions. The supervisor rejected four test-only candidates with null commands. A fresh valid input was approved. |
| End-to-end host gate, 12 sessions | Seven invalid observation cases and four invalid candidates each stopped on the first request and on retry. All 22 attempts took zero MuJoCo steps and preserved time and state. The fresh session advanced four steps on its approved command. |

The independent audits compare the raw framed decisions, READY, the actual guest process exit, the host STOP reason and step counts. The 12 sessions used distinct identities and identical starting state. [Raw wire transcript](wire-native-final.txt) · [Wire audit](wire-audit-final.json) · [Host summary and per-case directories](host-gate-verified/summary.json) · [Example host rejection](host-gate-verified/excess_slew/result.json)

The first wire run passed its guest assertions, but interleaved diagnostic output prevented independent parsing. Unbuffered output in the fixture allowed the repeat to be audited. An earlier host version trial expired before READY and provides no rejection evidence. The verified series waited for the shared console before starting. The first phase build also retained a shell line-ending error after compilation. [First wire run](wire-native-01.txt) · [First audit failure](wire-audit-01.txt) · [Earlier host trial](host-gate-final/version/result.json) · [Phase build attempts](phase-build-01.txt) · [Successful build](phase-build-02.txt)

Build the three dedicated fixtures from the licensed SDK shell with `sh scripts/build-policy-acceptance.sh phase`, `bounds` and `wire` respectively. Upload each ELF with `scripts/qnx-guest-probe.py`. Each host test is available via `python -B -m experiments.native_t07_gate CASE NEW_RESULT_JSON --runtime RUNTIME`. From the checkout root, the two offline audits use the commands below. Both exited 0.

```powershell
$folder = 'evidence/g2/20261129-close/policy'
.\.venv\Scripts\python.exe -B "$folder/audit_wire.py" "$folder/wire-native-final.txt"
.\.venv\Scripts\python.exe -B "$folder/audit_host.py" "$folder/host-gate-verified"
```
