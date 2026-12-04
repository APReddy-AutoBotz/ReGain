# Visual-polish native checks

Branch `codex/visual-polish` began at `5f3925d50f4543d2d6a2022514d4a0e6b4d25069`. The guest reported QNX 8.0.0. Its production executable SHA-256 was `cf126f7f5da7f77c9169ccc5b5e92fbebf4bdbf36fff336b1bd59671e2542264`. The host used Python 3.12.9, MuJoCo 3.3.7 and NumPy 2.5.5. The existing one- and two-prosthesis source-freeze checks both exited 0.

## T26 SSH stdio

**PASS**, exit 0. Ten conditioning and 120 scored native sessions reproduced 35,200 original G3 commands bit for bit. Independent host readback verified 35,200 observations, 140,800 solver substeps and 130 final states. The verification command took 440.646 s on this host. [SSH equivalence result](t26-stdio/equivalence.json) · [SSH input and output hashes](t26-stdio/manifest.json)

## T26 authenticated TCP

**PASS**, exit 0. A second matrix over authenticated loopback TCP reproduced all 35,200 original commands. Independent host readback verified 35,200 observations, 140,800 solver substeps and 130 final states. The verification command took 469.899 s. The logged durations include the host-side physics readback and other host load was unmeasured. [TCP equivalence result](t26-tcp/equivalence.json) · [TCP input and output hashes](t26-tcp/manifest.json) · [Both commands, UTC times and exit codes](commands.jsonl)

## Retained paired T34

**Checksum PASS**, exit 0. The receipt's SHA-256 in `eda336dd1cb62fa7ae9195037f3a2198d82b3c44`, the visual-polish base, and the working checkout was `123e1c661562e7212d55e68fdca58ad70e1e3ee708cb2909279e0efe4b962219`. The original device test recorded both ankles ACTIVE at cycle 8, then STALE with both ages at 1,614,849,578 ns after its supervisor was killed. This sprint checked the retained receipt and its native log. [Checksum results](t34-checksums.json) · [Original paired T34 observations](../../20261204-diagnostics/t34-pair/results.json)

For each original artifact, the check hashed the bytes returned by `git cat-file blob eda336d:<path>` and `git cat-file blob HEAD:<path>` with SHA-256. It also compared `git hash-object --path=<path> <path>` to the original Git object. The result JSON matched byte for byte on disk. Git's Windows checkout converted the stderr log's line endings to CRLF, and its canonical Git bytes matched the original exactly.

## Guest preflight

`wsl.exe -d Ubuntu --cd /mnt/d/ReGain/final-sprint --exec python3 -B -m studio.guest check` initially exited 1 with `QNX session unavailable`. The SSH and TCP loopback ports were listening, and `ssh -O check` reported that the master socket did not exist. The owner renewed the existing sign-in. Repeating the same check exited 0 and verified the OS and production executable digest above.
