"""Resolve only the dedicated ReGain app window for the recorder."""
import ctypes as c
from ctypes import wintypes as w
import sys

user = c.windll.user32
terminal = sys.argv[1] == "--terminal"
pid = 0 if terminal else int(sys.argv[1])
matches = []
@c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
def visit(hwnd, param):
    owner = w.DWORD()
    user.GetWindowThreadProcessId(hwnd, c.byref(owner))
    if not user.IsWindowVisible(hwnd) or pid and owner.value != pid:
        return True
    title = c.create_unicode_buffer(256)
    cls = c.create_unicode_buffer(80)
    user.GetWindowTextW(hwnd, title, len(title))
    user.GetClassNameW(hwnd, cls, len(cls))
    if terminal and cls.value in ("CASCADIA_HOSTING_WINDOW_CLASS", "ConsoleWindowClass") and (
            "ReGain guest console "+sys.argv[2]) in title.value:
        matches.append(hwnd)
    elif not terminal and cls.value == "Chrome_WidgetWin_1" and title.value.startswith("ReGain · Research Studio"):
        matches.append(hwnd)
    return True
user.EnumWindows(visit, 0)
if len(matches) != 1:
    raise SystemExit(f"Expected one ReGain app window, found {len(matches)}")
print(matches[0])
