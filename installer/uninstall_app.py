"""Uninstall Jarvis. Made by Nur Al Mahtab.

Removes the program, shortcuts, the start-with-Windows entry and the Add/Remove Programs entry.
Run it from the install folder (Uninstall.exe) or from Settings > Apps. Add /S to run without questions.
"""
import ctypes, subprocess, sys, tempfile, winreg
from pathlib import Path

from common import APP, CREDIT, EXE, NO_WINDOW, RUN_KEY, RUN_NAME, UNINSTALL_KEY, WAKE_RUN_NAME, desktop_link, kill_running, start_menu_link


def ask(title, text) -> bool:
    return ctypes.windll.user32.MessageBoxW(0, text, title, 0x24) == 6


def main() -> int:
    silent = any(a.upper() in ("/S", "--SILENT") for a in sys.argv[1:])
    target = Path(sys.executable).resolve().parent
    if not (target / EXE).exists():
        ctypes.windll.user32.MessageBoxW(0, f"{EXE} was not found next to the uninstaller, so nothing was removed.", APP, 0x10)
        return 2
    if not silent and not ask(f"Uninstall {APP}", f"Remove {APP} from this PC?"):
        return 1
    kill_running()
    for link in (start_menu_link(), desktop_link()):
        try:
            link.unlink()
        except OSError:
            pass
    for value in (RUN_NAME, WAKE_RUN_NAME):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, value)
        except OSError:
            pass
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY)
    except OSError:
        pass
    bat = Path(tempfile.gettempdir()) / "jarvislive-uninstall.bat"
    bat.write_text("\r\n".join([
        "@echo off", "set /a n=0", ":retry", "ping 127.0.0.1 -n 3 >nul", f'rmdir /s /q "{target}" 2>nul',
        f'if not exist "{target}" goto done', "set /a n+=1", "if %n% lss 8 goto retry", ":done",
        '(goto) 2>nul & del "%~f0"']) + "\r\n", encoding="utf-8")
    subprocess.Popen(["cmd", "/c", str(bat)], creationflags=NO_WINDOW | 0x00000008, close_fds=True)
    if not silent:
        ctypes.windll.user32.MessageBoxW(0, f"{APP} was removed.\n\n{CREDIT}", APP, 0x40)
    return 0


if __name__ == "__main__":
    sys.exit(main())
