import ctypes
import os
import subprocess
import sys
import time
from pathlib import Path


def wait_for_process(pid):
    if not pid:
        return True
    kernel = ctypes.windll.kernel32
    kernel.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    kernel.WaitForSingleObject.restype = ctypes.c_ulong
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    kernel.CloseHandle.restype = ctypes.c_int
    handle = kernel.OpenProcess(0x00100000, False, int(pid))
    if handle:
        result = kernel.WaitForSingleObject(handle, 120000)
        kernel.CloseHandle(handle)
        return result == 0
    return True


def main():
    if len(sys.argv) != 5:
        return 2
    python_pid, launcher_pid = map(int, sys.argv[1:3])
    launcher, staged = map(lambda value: Path(value).resolve(), sys.argv[3:5])
    if launcher.suffix.lower() != '.exe' or not launcher.is_file() or not staged.is_file():
        return 3
    if not wait_for_process(python_pid) or not wait_for_process(launcher_pid):
        return 5
    replacement = launcher.with_suffix(launcher.suffix + '.new')
    backup = launcher.with_suffix(launcher.suffix + '.backup')
    try:
        if backup.exists():
            backup.unlink()
        os.replace(staged, replacement)
        os.replace(launcher, backup)
        os.replace(replacement, launcher)
        process = subprocess.Popen([str(launcher)], cwd=str(launcher.parent), creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        time.sleep(8)
        if process.poll() is not None:
            raise RuntimeError('La nueva versión no inició.')
        backup.unlink(missing_ok=True)
        return 0
    except Exception:
        replacement.unlink(missing_ok=True)
        if backup.exists() and not launcher.exists():
            os.replace(backup, launcher)
            try:
                subprocess.Popen([str(launcher)], cwd=str(launcher.parent), creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            except OSError:
                pass
        return 4


if __name__ == '__main__':
    raise SystemExit(main())
