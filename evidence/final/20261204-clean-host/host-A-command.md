# Gate A measurement command

This is the PowerShell command used on 4 December from the checkout. It exited 1 after writing the admission result. The exclusive file creation preserves the first sample. [Measurement receipt](host-A.json)

```powershell
@'
import ctypes as ct
from ctypes import wintypes as wt
from datetime import datetime, timezone
from pathlib import Path
import json, re, subprocess, time, uuid
block = "A"
root = Path("evidence/final/20261204-clean-host")
root.mkdir(parents=True, exist_ok=True)
destination = root / ("host-"+block+".json")
# An exclusive creation reserves the only sample for this block, even if interrupted.
with destination.open("x",encoding="utf-8") as f:
    json.dump({"block":block,"status":"STARTED","host_time":datetime.now().astimezone().isoformat()},f)
def now(): return datetime.now(timezone.utc).isoformat()
def cmd(args,timeout=25):
    start=now()
    try:
        out=subprocess.run(args,capture_output=True,text=True,errors="replace",timeout=timeout)
        return dict(command=args,started_utc=start,ended_utc=now(),exit=out.returncode,stdout=out.stdout.strip(),stderr=out.stderr.strip())
    except (OSError,subprocess.TimeoutExpired) as exc:
        return dict(command=args,started_utc=start,ended_utc=now(),exit=None,stdout="",stderr=str(exc))
record=dict(block=block,protocol_commit="b9599919ae712bfceaf30bd67e7edf0714936d3c",started_utc=now(),local_time=datetime.now().astimezone().isoformat(),timezone_note="Local time from Windows; UTC independently included.")
try:
    wsld=["wsl.exe","-d","Ubuntu","--exec"]
    record["linux_memory"]=cmd(wsld+["awk","/^(MemTotal|MemFree|MemAvailable|SwapTotal|SwapFree):/ {print}","/proc/meminfo"])
    linux=dict((k,int(v)*1024) for k,v in re.findall(r"^(\w+):\s+(\d+)\s+kB",record["linux_memory"]["stdout"],re.M))
    if "MemAvailable" in linux and "MemTotal" in linux:
        record["linux_used_excluding_available_bytes"]=linux["MemTotal"]-linux["MemAvailable"]
    remote="""if command -v uptime >/dev/null 2>&1; then uptime; else pidin info; bash -c 'printf "guest_current_epoch=%(%s)T\\n" -1'; fi"""
    ss="exec ssh -F /dev/null -T -S \"$HOME/.local/state/regain/qsti-20261128-a/session-ssh.sock\" -o ControlMaster=no -o BatchMode=yes -o ProxyCommand=/bin/false -o ClearAllForwardings=yes -p 45222 qnxuser@127.0.0.1 \"$1\""
    record["guest_uptime"]=cmd(wsld+["sh","-c",ss,"sh",remote])
    record["power_scheme"]=cmd(["powercfg.exe","/getactivescheme"])
    guid=(ct.c_ubyte*16)()
    power_result=ct.windll.powrprof.PowerGetEffectiveOverlayScheme(ct.byref(guid))
    record["effective_power_overlay"]={"windows_return":power_result,"guid":str(uuid.UUID(bytes_le=bytes(guid))) if power_result==0 else None}
    ps=["powershell.exe","-NoLogo","-NoProfile","-NonInteractive","-Command"]
    pscmd="$p = @(Get-Process); [pscustomobject]@{wsl=@($p | Where-Object { $_.ProcessName -match '^vmmem(WSL)?$' } | Select-Object ProcessName,Id,WorkingSet64); top=@($p | Sort-Object WorkingSet64 -Descending | Select-Object -First 15 ProcessName,Id,WorkingSet64)} | ConvertTo-Json -Depth 4 -Compress"
    kernel=ct.windll.kernel32
    kernel.GetSystemTimes.argtypes=[ct.POINTER(wt.FILETIME)]*3
    def counter():
        st=[wt.FILETIME() for _ in range(3)]
        if not kernel.GetSystemTimes(*(ct.byref(t) for t in st)): raise ct.WinError()
        return [(t.dwHighDateTime<<32)|t.dwLowDateTime for t in st]
    class Memory(ct.Structure):
        _fields_=[("length",wt.DWORD),("load",wt.DWORD)]+[(k,ct.c_uint64) for k in ("total","avail","total_page","avail_page","total_virt","avail_virt","ext")]
    m=Memory(); m.length=ct.sizeof(m)
    record["cpu_start_utc"]=now()
    start=time.monotonic()
    before=counter()
    samples=[]
    for i in range(30):
        time.sleep(max(0,start+i+1-time.monotonic()))
        after=counter()
        deltas=[b-a for a,b in zip(before,after)]
        total=sum(deltas[1:])
        samples.append(dict(elapsed_s=time.monotonic()-start,idle_ticks=deltas[0],kernel_ticks=deltas[1],user_ticks=deltas[2],busy_pct=100*(total-deltas[0])/total))
        before=after
    record["cpu_end_utc"]=now()
    record["cpu_elapsed_s"]=time.monotonic()-start
    tot=sum(s["kernel_ticks"]+s["user_ticks"] for s in samples)
    idle=sum(s["idle_ticks"] for s in samples)
    record["cpu_busy_percent"]=100*(tot-idle)/tot
    record["cpu_samples"]=samples
    if not kernel.GlobalMemoryStatusEx(ct.byref(m)): raise ct.WinError()
    record["physical_memory"]={"timestamp_utc":now(),"available_bytes":m.avail,"total_bytes":m.total,"available_percent":100*m.avail/m.total}
    processes=cmd(ps+[pscmd])
    record["process_snapshot"]={k:v for k,v in processes.items() if k!="stdout"}
    if processes["exit"]==0:
        sets=json.loads(processes["stdout"]); record["wsl_vm_processes"]=sets["wsl"];record["top_15_working_sets"]=sets["top"]
    guest=record["guest_uptime"]
    raw=guest["stdout"]
    uptime_available=bool(re.search(r"\bup\s+|up\s*time\s*:",raw,re.I) or (re.search(r"boot\s*time",raw,re.I) and re.search(r"\bnow\b|current\s*time|guest_current_epoch=\d+",raw,re.I)))
    record["checks"]={"cpu_under_20_percent":record["cpu_busy_percent"]<20,"physical_memory_at_least_30_percent_available":m.avail*100>=30*m.total,
        "thirty_seconds":record["cpu_elapsed_s"]>=30,"top_15":len(record.get("top_15_working_sets",[]))==15,
        "power":record["power_scheme"]["exit"]==0 and power_result==0,"wsl_memory":"linux_used_excluding_available_bytes" in record,
        "guest_uptime":guest["exit"]==0 and uptime_available}
    record["status"]="FAIL" if not all(list(record["checks"].values())[:2]) else ("PASS" if all(record["checks"].values()) else "BLOCKED")
except Exception as exc:
    record["status"]="BLOCKED";record["instrument_error"]=type(exc).__name__+": "+str(exc)
record["ended_utc"]=now()
destination.write_text(json.dumps(record,indent=2)+"\n",encoding="utf-8")
print(json.dumps({k:record.get(k) for k in ("status","checks","cpu_busy_percent","cpu_elapsed_s","physical_memory","guest_uptime","effective_power_overlay","top_15_working_sets","instrument_error")},indent=2))
raise SystemExit(0 if record["status"]=="PASS" else (1 if record["status"]=="FAIL" else 2))
'@ | D:\ReGain\.venv\Scripts\python.exe -X utf8 -B -
```
