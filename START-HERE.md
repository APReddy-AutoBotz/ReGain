# Start here — v0.2 local kickoff

Repository https://github.com/APReddy-AutoBotz/ReGain; intended workspace D:\ReGain. Deadline Dec 16 00:30 IST; internal Dec 15 18:00 IST. Planning only.

## Safe local synchronization (PowerShell)
Run on your Windows machine (not cloud sandbox).
```powershell
$repo = 'https://github.com/APReddy-AutoBotz/ReGain.git'
$dest = 'D:\ReGain'
if (-not (Test-Path $dest)) {
  git clone $repo $dest
  if ($LASTEXITCODE -ne 0) { throw 'Clone failed' }
} elseif (Test-Path (Join-Path $dest '.git')) {
  $origin = git -C $dest remote get-url origin
  if ($origin -notin @($repo, 'https://github.com/APReddy-AutoBotz/ReGain', 'git@github.com:APReddy-AutoBotz/ReGain.git')) { throw 'Unexpected origin' }
  $changes = git -C $dest status --porcelain
  if ($LASTEXITCODE -ne 0 -or $changes) { throw 'Inspect and preserve local changes' }
  git -C $dest fetch origin
  if ($LASTEXITCODE -ne 0) { throw 'Fetch failed' }
  git -C $dest switch main
  if ($LASTEXITCODE -ne 0) { throw 'Cannot switch to main' }
  git -C $dest pull --ff-only origin main
  if ($LASTEXITCODE -ne 0) { throw 'Pull failed; inspect divergence' }
} elseif (-not (Get-ChildItem -Force $dest | Select-Object -First 1)) {
  git clone $repo $dest
  if ($LASTEXITCODE -ne 0) { throw 'Clone failed' }
} else { throw 'Nonempty non-git folder; do not overwrite' }
Set-Location $dest
git log -1 --oneline
git status --short
```
Open folder in local Codex. Use docs/12-codex-kickoff.md.

## Start two feasibility tracks together (Nov 28–30)
Shared minimal versioned schema/units/golden observation fixture first. Separate worktrees if useful; stagger heavy VM/physics runs.
- G0-A: inventory host; owner accepts QNX noncommercial license and approves installs. Choose viable documented VM route. Boot actual QNX 8.0, native compile/run hello, MsgSend/MsgReceive/MsgReply plus bounded timeout; target-host fixture roundtrip. Probe short kernel trace and priority permissions. Record exact compiler flags, version, exit codes and logs in QNX API worksheet. Trace unavailability documented, not P0 blocker.
- G0-B: independently select pinned licensed dm_control Walker candidate or Gymnasium Walker2D, validate solver-derived force/contact, standing equilibrium with disclosed supports and genuine virtual command response. Begin control-authority sweep; model provenance worksheet.
- Early thin vertical slice: QNX approved command changes subsequent physical observation. Do not wait until Dec 5 for first integration. Replay supports native testing, not physics proof. Host-only cannot pass G0-A. Guest and host clocks separately.
- Assess Nov 29; hard escalate Nov 30 with actual errors, alternatives and owner action. Continue independent authorized work, no destructive changes.
## G1 by Dec 2
Supported transfer and mandatory control-authority experiment before C tuning. Predeclare sweep, threshold and window; fixed driver/support, force outcome, transfer and support tradeoffs. Freeze primary metrics and comparison protocol before final trials. If no meaningful influence, timebox alternate model/DOF or narrow experiment; no fabricated improvement. Single step P1, continuous walking stretch.
