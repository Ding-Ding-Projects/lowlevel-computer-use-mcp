"""Bounded real-process acknowledgment for hidden desktop lifecycle tests."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import sys
import subprocess
import time
from ctypes import wintypes

import psutil

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32")
user32.GetProcessWindowStation.restype = wintypes.HANDLE
user32.GetThreadDesktop.argtypes = [wintypes.DWORD]
user32.GetThreadDesktop.restype = wintypes.HANDLE
user32.GetUserObjectInformationW.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]


def name(handle):
    value = ctypes.create_unicode_buffer(256)
    needed = wintypes.DWORD()
    if not user32.GetUserObjectInformationW(handle, 2, value, ctypes.sizeof(value), ctypes.byref(needed)):
        raise ctypes.WinError(ctypes.get_last_error())
    return value.value


receipt = {
    "pid": os.getpid(),
    "parent_pid": os.getppid(),
    "creation_time": psutil.Process().create_time(),
    "executable": sys.executable,
    "executable_sha256": hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest(),
    "station": name(user32.GetProcessWindowStation()),
    "desktop": name(user32.GetThreadDesktop(kernel32.GetCurrentThreadId())),
    "start_ack": True,
    "output": "child reached Python code on its assigned desktop",
}
output = Path(sys.argv[1])
if len(sys.argv) > 3 and sys.argv[3] == "descendant":
    child = subprocess.Popen([sys.executable, __file__, str(output.with_suffix(".descendant.json")), "30"], creationflags=0x08000000)
    receipt["descendant_pid"] = child.pid
temporary = output.with_suffix(".pending")
temporary.write_text(json.dumps(receipt), encoding="utf-8")
temporary.replace(output)
time.sleep(min(float(sys.argv[2]), 30))
receipt["completed"] = True
temporary.write_text(json.dumps(receipt), encoding="utf-8")
temporary.replace(output)
