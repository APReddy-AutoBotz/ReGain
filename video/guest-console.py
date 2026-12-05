"""Show the real guest command and its stdout in a private capture console."""
import ctypes
import json
from pathlib import Path
import subprocess
import sys
import time
import os

folder = Path(sys.argv[1]).resolve()
(folder/"raw-console-start.txt").write_text(str(os.getpid()))
kernel = ctypes.windll.kernel32
kernel.SetConsoleTitleW("ReGain guest console " + folder.name)
kernel.GetConsoleWindow.restype = ctypes.c_void_p
command = ["wsl.exe", "-d", "Ubuntu", "--", "sh", "-c",
           'exec ssh -F /dev/null -T -S "$HOME/.local/state/regain/qsti-20261128-a/session-ssh.sock" '
           '-o BatchMode=yes -o ProxyCommand=/bin/false -o ClearAllForwardings=yes '
           "-p 45222 qnxuser@127.0.0.1 \"sh -xc 'uname -srm'\""]
p = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=30)
lines = p.stdout.splitlines()
if p.returncode or "QNX 8.0.0 x86pc" not in lines:
    (folder/"raw-console-error.txt").write_text(p.stdout)
    raise SystemExit("Guest identity check failed")
print(p.stdout, end="", flush=True)
(folder/"console.json").write_text(json.dumps({"command":"uname -srm", "exit":p.returncode,
    "stdout":lines, "hwnd":kernel.GetConsoleWindow(), "pid":os.getpid()}, indent=2))
time.sleep(100)
