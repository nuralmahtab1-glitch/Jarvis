"""Shared bits for the Jarvis installer and uninstaller. Made by Nur Al Mahtab."""
import os, subprocess
from pathlib import Path

APP = "Jarvis"
AUTHOR = "Nur Al Mahtab"
CREDIT = f"Made by {AUTHOR}"
VERSION = "1.0.0"
FOLDER = "Jarvis Live"          # install folder and shortcut name: kept apart from the separate notch app called Jarvis
EXE = "JarvisLive.exe"
RUN_NAME = "JarvisLive"
WAKE_EXE = "JarvisLiveWake.exe"      # background "Hey Jarvis" listener that opens the app
WAKE_RUN_NAME = "JarvisLiveWake"
UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\JarvisLive"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
DEFAULT_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Programs" / FOLDER
NO_WINDOW = 0x08000000


def start_menu_link() -> Path:
    return Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / f"{FOLDER}.lnk"


def desktop_link() -> Path:
    return Path.home() / "Desktop" / f"{FOLDER}.lnk"


def kill_running() -> None:
    for name in (EXE, WAKE_EXE):
        subprocess.run(["taskkill", "/F", "/IM", name], capture_output=True, creationflags=NO_WINDOW)
