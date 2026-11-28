# Start here — first working session

Repository: https://github.com/APReddy-AutoBotz/ReGain
Intended Windows workspace: D:\ReGain
Deadline: 2026-12-16 00:30 IST; internal freeze 2026-12-15 18:00 IST.

This repository contains the planning package, not an installed or tested implementation. Do not start with UI work.

## 1. Synchronize locally (PowerShell)

Run only on your Windows machine, not a cloud sandbox. If the folder already has unrelated content or an uncommitted working tree, stop and inspect rather than overwrite.

```powershell
$repo = 'https://github.com/APReddy-AutoBotz/ReGain.git'
$dest = 'D:\ReGain'
if (-not (Test-Path $dest)) {
  git clone $repo $dest
  if ($LASTEXITCODE -ne 0) { throw 'Clone failed' }
} elseif (Test-Path (Join-Path $dest '.git')) {
  git -C $dest status --short
  if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect repository' }
  $origin = (git -C $dest remote get-url origin)
  if ($origin -notin @($repo, 'https://github.com/APReddy-AutoBotz/ReGain', 'git@github.com:APReddy-AutoBotz/ReGain.git')) {
    throw 'Unexpected origin; inspect before continuing'
  }
  if (git -C $dest status --porcelain) { throw 'Local changes exist; preserve them' }
  git -C $dest switch main
  if ($LASTEXITCODE -ne 0) { throw 'Cannot switch to main' }
  git -C $dest pull --ff-only origin main
  if ($LASTEXITCODE -ne 0) { throw 'Pull failed; inspect divergence' }
} elseif (-not (Get-ChildItem -Force $dest | Select-Object -First 1)) {
  git clone $repo $dest
  if ($LASTEXITCODE -ne 0) { throw 'Clone failed' }
} else { throw 'Nonempty non-git directory; do not overwrite' }
Set-Location $dest
git log -1 --oneline
```

Open the folder in Codex Desktop (local) or start Codex CLI from this directory. Paste the prompt in docs/12-codex-kickoff.md.

## 2. G0 — prove the toolchain and data loop (Nov 28–29)
- Inventory OS, CPU, RAM, disk, virtualization and Git/Python/CMake tools (read-only checks). Identify Windows vs supported Ubuntu environment. Follow docs/11-environment-setup.md.
- User obtains QNX noncommercial license and installs QNX Software Center and SDP 8.0. User accepts terms, never shares password or activation secrets.
- Launch supported QEMU target, capture guest OS version (uname -a), compiler target and package version. Compile/deploy a native hello program; run it in the guest.
- Create native minimal controller echo: host sends session ID + sequence + synthetic sample; QNX validates, returns distinct computed result and sequence via a real transport. Include a genuine QNX MsgSend/MsgReceive/MsgReply exchange and timeout evidence, even in the small smoke test.
- Host creates a minimal MuJoCo articulated scene and demonstrates a target command affects a simulated joint and therefore changes the next observation. This is a feasibility probe, not the final gait controller.
- Measure sample round-trip times using one clock and target compute times using a separate QNX clock. Stop/pause on missing target response. Save commands, logs and version manifest.
- PASS only if target boot, native compile/run, bidirectional communication and command-to-physics feedback all work; otherwise BLOCKED with evidence and remediation. A host stub does not pass this gate.

If G0 is blocked, immediately notify owner with exact errors; spend time on the portable model/tests, not polished UI. Do not buy hardware or attempt unsupported Windows virtualization changes without approval.

## 3. G1 — physical credibility before polish
Use a reduced planar articulated model, explicitly disclose support constraints, and prove controlled stance-to-stance transfer with non-scripted contact forces. A short walking sequence is a stretch until step transfer works. Follow docs/04-simulation-design.md. Compare baselines before investing in visuals.
