# Reproduce ReGain Research Studio

The G5 review ran on Windows x64 with CPython 3.12.9, the pinned MuJoCo environment, Ubuntu 24.04 on WSL2, a licensed QNX SDP 8.0 installation and a four-vCPU QSTI under QEMU/KVM. The clone contained only the public Git tree. The operating system, SDK and base VM image were installed prerequisites. The tested source revision, receipts and footage are in the [release review](../evidence/g5/20261129-release/report.md).

## Fresh Windows checkout

Use an empty destination. The SHA below identifies the reviewed workbench. The G5 review branch adds these instructions, evidence and the deployment utility.

```powershell
git clone --branch codex/g5-release-review https://github.com/APReddy-AutoBotz/ReGain.git F:\ReGain-G5-clean
cd F:\ReGain-G5-clean
py -3.12 -m venv .venv
New-Item -ItemType Directory -Force runs/g5 | Out-Null
.\.venv\Scripts\python.exe -I -m pip --isolated install --only-binary=:all: --index-url https://pypi.org/simple --report runs/g5/deps.json -r sim/requirements-win-py312.txt
.\.venv\Scripts\python.exe -B -m pip check
```

The historical clean-clone test selected `codex/g4-workbench` at `bc74f5df0721acc37793c53a18b4251cbbc28d66`. Python's user-site packages were disabled. The dependency receipt records the nine wheel filenames, versions, SHA-256 hashes and license metadata. [Wheel inventory](../evidence/g5/20261129-release/wheels.json)

## Native build and guest

In Ubuntu, run the following from the same clone. Set the SDK path to the licensed installation. G5 built both executables with the installed QNX GCC 12.2.0 toolchain. [Build record](../evidence/g5/20261129-release/native-build.json)

```sh
cd /mnt/f/ReGain-G5-clean
. ~/qnx800/qnxsdp-env.sh
sh scripts/build-qnx.sh
sh scripts/build-qnx-paced.sh
sha256sum build/qnx/regain-loop build/qnx/regain-loop-paced
```

The tested guest route uses Ubuntu's private `~/.local/state/regain/qsti-20261128-a` runtime and the loopback forward `127.0.0.1:45222`. A cold installation first needs the QNX Software Center packages, an unpacked QSTI, permitted KVM access and an owner-operated guest login. Follow the QNX worksheet's extraction, VM launch and serial-console steps with **qsti-20261128-a** as the runtime name. Its `my-qsti` example demonstrates a different run directory. Use a fresh directory for a new overlay. G5 resumed the existing licensed overlay and tested bringing the project back after a reboot. Fresh SDK installation, registration and first boot are historical setup procedures. [Target worksheet](qnx8-api-ref.md) · [QNX setup](https://qnx.software/en/developers/get-started/qnx-everywhere)

Before opening the temporary SSH master, verify the guest's Ed25519 host-key fingerprint against its serial console and keep the matched public pin owner-only. With the verified key at `session-host-key.known_hosts` in the runtime directory, run the following from the clone in an interactive Ubuntu terminal.

```sh
python3 -B -m studio.guest login
python3 scripts/deploy-frozen-controllers.py --paced
python3 -B -m studio.guest check
```

The password prompt belongs to the local VM's `qnxuser`. The deployment utility sends only the rebuilt ReGain executables whose complete SHA-256 digests match the G3 freeze. It checks the target's identity and received bytes. The guest stores these copies under `/tmp/regain-20261128`. After a reboot, repeat deployment if the files are missing. Running the command again verifies existing copies. Omit `--paced` for the production controller alone.

## Start, verify and stop

From the Windows clone, run `.\regain.cmd`. G5 used `.\regain.cmd --port 8775 --no-browser` so G4 could remain on port 8765. Open the printed loopback URL. Choose **C · Bilateral coordination**, **Restricted**, and **0 m/s**, then **Run experiment**. The completed transfer has 260 native approvals and 1,040 physics steps. Download the native ZIP before resetting. **G3 comparison** opens the measured six-arm study. The clean-clone readback verified the complete matched and paced evidence independently. [Operator guide](g4-workbench.md) · [Frozen protocol](../experiments/g3-protocol.md)

The host regression suite also exercises two native Windows test DLLs. Build them in the clone using the installed Clang/LLD pair. The tested installation used Android NDK 28.2.13676358, targeting Windows x64. Set `ANDROID_NDK_HOME` for this shell to that installation's root, or place a compatible `clang++.exe` and `ld.lld.exe` on PATH.

```powershell
.\.venv\Scripts\python.exe -B -m controller.core.build_policy policy
.\.venv\Scripts\python.exe -B -m controller.core.build_policy guard
.\.venv\Scripts\python.exe -B -m unittest discover -v
.\.venv\Scripts\python.exe -B -m studio.audit_exports evidence/g5/20261129-release
```

For the online public-source and rights checks, run `.\.venv\Scripts\python.exe -I evidence/g5/20261129-release/review-candidate.py` from the clean checkout after installing with the report option above. It writes the current revision’s inventory to the ignored `runs/g5` directory. The reviewed commit must already be accessible on GitHub for the anonymous comparison.

Use `.\regain.cmd --port 8775 --stop` to stop the G5 instance, or omit the port when using the default. The QNX guest is independently managed. Full timing quantiles and the mechanical comparison can be checked on the host from the recorded native inputs. [Recomputed audits](../evidence/g5/20261129-release/g3-readback.json)
