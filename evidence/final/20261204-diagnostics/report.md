# Guest diagnostic freshness

Branch `codex/final-sprint`, source base `c64fe1f6d9f238ba928fffc48aedf69e66e56b84`. The single and paired diagnostic readers now check the stored publication time against the guest's current monotonic clock when a read starts. Partial reads continue the same bounded response. At exactly 500 ms a snapshot is still fresh. Beyond that limit the device returns `STALE` and the measured age in nanoseconds. The paired reader reports both ages if either page expires, including when a supervisor stops between page publications. An invalid timestamp or an incoherent fresh pair returns a retryable read error. [QNX 8 clock_gettime](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/clock_gettime.html)

The previous readers' source paths and both original build scripts are pinned by the study manifests. The sprint readers live alongside them under `controller/qnx/diagnostics-v2/`. The published supervisor page, controller and frozen validation inputs retain their original digests. [Reader SHA-256 manifest](readers.json)

## Native build and deployment

From the sprint checkout in the previously licensed Ubuntu WSL environment, the following commands each exited 0. The compiler reported GCC 12.2.0. Both outputs were x86-64 ELF executables with the QNX loader `/usr/lib/ldqnx-64.so.2`.

```sh
. ~/qnx800/qnxsdp-env.sh
q++ --version
mkdir -p build/qnx/diagnostics-v2
q++ -Vgcc_ntox86_64_cxx -std=c++17 -D_QNX_SOURCE -O2 -Wall -Wextra -Werror controller/qnx/diagnostics-v2/regain_diag.cpp controller/qnx/diag_snapshot.cpp -o build/qnx/diagnostics-v2/regain-diag
q++ -Vgcc_ntox86_64_cxx -std=c++17 -D_QNX_SOURCE -O2 -Wall -Wextra -Werror controller/qnx/diagnostics-v2/regain_pair_diag.cpp controller/qnx/diag_snapshot.cpp -o build/qnx/diagnostics-v2/regain-two-diag
file build/qnx/diagnostics-v2/regain*
sha256sum build/qnx/diagnostics-v2/regain*
python3 -B -m studio.guest check
python3 -B evidence/final/20261204-diagnostics/provision.py
```

The read-only target check reported QNX 8.0.0 and production controller SHA-256 `cf126f7f5da7f77c9169ccc5b5e92fbebf4bdbf36fff336b1bd59671e2542264`. The provisioning command installed two new digest-named files. The guest verified all four deployments with `openssl dgst -sha256` (exit 0).

| Reader | Guest filename under `/tmp/regain-20261128` | Guest SHA-256 |
|---|---|---|
| Single, frozen | `regain-diag-80c2bcecf361a6b2` | `80c2bcecf361a6b2db0c506876e2664b2d25e4f58bbd5fc3206f31de95ac1d5b` |
| Paired, frozen | `regain-two-diag-2dfb839d3ca14416` | `2dfb839d3ca14416e1dba0de0ed88e149da3e4e46d63bcb64acca3bb7f27fabc` |
| Single, sprint | `regain-diag-4e8b5cfe853bf982` | `4e8b5cfe853bf982faf4d025b54891bb424d129b86238b46eca943ebb6035b4a` |
| Paired, sprint | `regain-two-diag-297899947bf93b46` | `297899947bf93b4651c10373823567c37856a3b9227c3b3d6a8014ecfe6fd400` |

## Reproduce T34

The owner registers one reader at a time on the guest root console. Stop the previous diagnostic reader serving `/dev/regain/status` after verifying its PID and executable. Copy the desired digest-named binary into a fresh private root-owned directory, hash the copy against the table, then execute the verified copy with a fresh session argument, for example `final-t34-pair`. Registration drops to the simulation account. The paired and single readers use the same device path.

For this guest, the corrected registration helper is staged under its digest name. The owner copies it into the root-owned home directory, verifies the digest and starts it on the QNX root console. It checks the target OS, UID, reader digest and previous process identity before registering the new reader in the foreground. [Paired reader registration helper](register-pair.sh)

```sh
s=/root/t34-9df27657cd85.sh; umask 077; cp /tmp/regain-20261128/t34-9df27657cd85.sh "$s"
r=$(openssl dgst -sha256 "$s"); echo "${r##* }"
test "${r##* }" = 9df27657cd859613c214006d5ef06828951eef24f4fca30d8bc57c1382405e8f && /bin/sh "$s"
```

The first registration block failed on the owner's console with `-bash: date: command not found`. The corrected helper creates an exclusive private directory using its shell PID. On the installed guest, `/bin/sh -n` and `openssl dgst -sha256` on the staged script both exited 0. The original diagnostic manager was still serving the node after the initial failure.

Run the matching test from the checkout using the prepared Windows Python environment, the existing authenticated loopback session and a new output directory.

```powershell
python -B evidence/final/20261204-diagnostics/t34.py pair final-t34-pair runs/t34-pair
python -B evidence/final/20261204-diagnostics/t34.py single final-t34-single runs/t34-single
```

The fixture opens a native session with diagnostics, advances the existing supported transfer on approved commands and reads the character device. It identifies that session's supervisor through its executable, session argument and forked children, checks the identity again, sends it SIGKILL and reopens the device. The two reads and signal result are retained. A forced exit can leave session-specific shared-memory names behind. Use a fresh session argument when repeating the test.

## T26 on SSH stdio

**PASS**, exit 0. The ten conditioning and 120 scored sessions reproduced all 35,200 approved commands bit for bit. Independent readback matched 140,800 MuJoCo substeps and 130 final states. The captures include native stderr for each session. [Equivalence receipt](t26-stdio/equivalence.json) · [Input and artifact hashes](t26-stdio/manifest.json)

```powershell
python -B -m experiments.role_equivalence evidence/final/20261204-diagnostics/t26-stdio --transport stdio --owner-condition "Owner opened the QNX sign-in. Native checks run serially during sprint development. Other host load unmeasured."
```

An earlier invocation exited 1 during input verification, before creating its output directory, while the live viewport work was in progress. Its final error was `ValueError: frozen source digest changed: studio/live.py`. The live preview adapter moved outside that pinned file before the successful run.

## T26 on authenticated loopback TCP

**PASS**, exit 0. A second set of ten conditioning and 120 scored sessions reproduced all 35,200 approved commands. Independent readback matched 140,800 substeps and 130 final states. [Equivalence receipt](t26-tcp/equivalence.json) · [Input and artifact hashes](t26-tcp/manifest.json)

```powershell
python -B -m experiments.role_equivalence evidence/final/20261204-diagnostics/t26-tcp --transport tcp --owner-condition "Owner opened the QNX sign-in. Native checks run serially during sprint development. Other host load unmeasured."
```

## T34 on the paired QNX reader

**PASS**, exit 0. The owner registered reader PID 9568289 with session `final-t34-pair` on the QNX root console. From the regular simulation account, the fixture observed eight approved command pairs and 32 MuJoCo substeps. At cycle 8, `/dev/regain/status` reported `left_state=ACTIVE` and `right_state=ACTIVE`. The fixture verified and killed its own native supervisor PID 9670686 (signal command exit 0). Reopening the same endpoint produced `state=STALE left_age_ns=1614849578 right_age_ns=1614849578`. [Raw guest observations and supervisor identity](t34-pair/results.json)

```powershell
python -B evidence/final/20261204-diagnostics/t34.py pair final-t34-pair evidence/final/20261204-diagnostics/t34-pair
```

The single-ankle sprint reader was cross-built, provisioned and verified by digest. Its separate device-node freshness test was not run at this checkpoint.
