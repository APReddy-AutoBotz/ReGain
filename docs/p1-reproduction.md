# Reproduce P1 on the local QNX simulation guest

Use the licensed SDK, preconfigured QSTI, pinned Windows Python environment and host library build procedure in [G5 reproduction](g5-reproduction.md). Check out the release to be reproduced in an empty directory. The original P1 studies use revision `b5b2c11`. The P1.1 follow-up uses its separately committed runtime freeze. The P1 timing configuration also needs the owner-approved loopback forward from host port 45223 to guest port 45223. The existing SSH forward uses port 45222.

From Ubuntu in that checkout, build and provision the committed freeze.

```sh
. ~/qnx800/qnxsdp-env.sh
sh scripts/build-qnx.sh
sh scripts/build-qnx-paced.sh
python3 -B -m studio.guest login
python3 -B scripts/deploy-frozen-controllers.py --p1-1 --paced --diag
python3 -B -m studio.guest check
```

For the original P1 revision, select `--p1` in the deployment command. In the P1.1 checkout, use `--p1-1` as shown above. The deployment command compares each rebuild with its committed SHA-256 digest and verifies the guest copy. The G3 and P1 controllers have distinct digest names. To reprovision G3, use the G5 revision, its own rebuilds and the G5 command. Create a fresh output directory for each study. Run these examples from Windows in the P1 checkout using its project Python.

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -v
.\.venv\Scripts\python.exe -B scripts/run-p1-checkpoint.py runs/p1-stdio
.\.venv\Scripts\python.exe -B scripts/run-p1-checkpoint.py runs/p1-tcp --transport tcp
.\regain.cmd --no-browser
```

T22 requires 130 complete native sessions, 35,200 command-bit comparisons, a host regression pass and an independent physics readback. Open the loopback URL printed by the launcher for the live phase and fault controls. The default pre-run fault action is STOP. Selecting **Ramp to passive under supervision** enables the guard fallback for a policy fault. The interface allows this choice only before starting a session. [T18 protocol](../experiments/degraded-protocol.md) · [T09 protocol](../experiments/paced-v2-protocol.md)

## P1.1 timing and workbench soak

After the host regression and both T22 matrices pass, run the following commands one at a time. Each writes to a new directory. The nine timing sessions and 120 workbench sessions require the local QNX sign-in and the approved TCP forward. [Timing rules](../experiments/paced-v3-protocol.md) · [Soak rules](../experiments/soak-protocol.md)

```powershell
.\.venv\Scripts\python.exe -B -m experiments.paced_native runs/p1-1-t25 --v3
.\.venv\Scripts\python.exe -B -m experiments.soak_native runs/p1-1-soak
```

## Read-only diagnostics

The unprivileged probe and the owner-authorized registration result are recorded in the [T19 report](../evidence/p1/20261201-diagnostics/report.md). At the guest console, the owner copied the pinned manager into a new private root-owned directory, checked its full digest against the freeze, and started it with the single session argument `p1-diag-study`. The live test checks the identity of the process printed on registration before stopping it.

```powershell
.\.venv\Scripts\python.exe -B -m experiments.diagnostics_native --diag-pid PID runs/t19-result.json
```

## Owner-armed kernel trace

Choose a fresh lowercase alphanumeric label for each capture. Use the same label in both commands. After the owner signs in on the guest root console and approves the capture, this shell block waits up to 30 minutes for the fixture. Only `tracelogger` needs elevated tracing privileges. The final trace is readable by the simulation account.

```sh
(
  set -e
  umask 077
  label=example01
  d=/tmp/regain-t14-$label
  start=/tmp/regain-20261128/t14-start-$label
  test ! -e "$start"
  mkdir "$d"
  chmod 711 "$d"
  : > "$d/armed"
  echo 'T14 armed'
  i=0
  while test ! -f "$start"; do i=$((i+1)); test "$i" -le 1800; sleep 1; done
  tracelogger -s 4 -S 12M -F2 -f "$d/capture.kev" > "$d/logger.log" 2>&1 &
  logger=$!
  while test ! -s "$d/capture.kev" && kill -0 "$logger" 2>/dev/null; do sleep 0.02; done
  : > "$d/running"
  rc=0
  wait "$logger" || rc=$?
  test ! -f "$d/capture.kev" || chown qnxuser "$d/capture.kev"
  echo "$rc" > "$d/exit"
  chmod 644 "$d/exit"
  echo "T14 logger exit $rc"
) &
```

```powershell
.\.venv\Scripts\python.exe -B -m experiments.trace_native example01 runs/p1-trace
```

The restricted C fixture requests the trace before cycle 36 and stops its policy immediately before cycle 41. The ordinary supervisor emits markers at the actual guard transition, timer pulse and selected IPC operations. The SDK decoder reads the binary capture with `traceprinter -f runs/p1-trace/capture.kev`. Traced runs are excluded from T09. [QNX tracelogger](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/t/tracelogger.html) · [QNX traceprinter](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/t/traceprinter.html)
