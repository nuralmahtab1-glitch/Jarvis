"""Build Jarvis: app bundle -> Uninstall.exe -> JarvisLiveSetup.exe. Made by Nur Al Mahtab.

    python installer/build.py            # everything (about 10 minutes)
    python installer/build.py app        # just dist/JarvisLive
    python installer/build.py installer  # just JarvisLiveSetup.exe (needs dist/JarvisLive)

Run it with a Python that has the app's requirements installed (see app/requirements.txt) plus pyinstaller and pillow.
"""
from __future__ import annotations
import shutil, subprocess, sys, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
APPSRC = ROOT / "app"
DIST, WORK = ROOT / "dist", ROOT / "build"
ICON = ROOT / "assets" / "jarvis.ico"


def run(cmd):
    print(">", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], check=True, cwd=APPSRC)


def pyi(*args):
    run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--distpath", DIST, "--workpath", WORK,
         "--specpath", WORK, *args])


def build_app():
    run([sys.executable, HERE / "make_art.py"])
    data = []
    for d in ("actions", "core", "providers", "plugins", "config", "memory", "dashboard"):
        data += ["--add-data", f"{APPSRC / d};{d}"]
    sub = []
    for m in ("actions", "core", "providers", "plugins"):
        sub += ["--collect-submodules", m]
    pyi("--windowed", "--onedir", "--name", "JarvisLive", "--icon", ICON, "--paths", APPSRC, *sub, *data,
        "--add-data", f"{ROOT / 'LICENSE'};.", "--add-data", f"{ROOT / 'NOTICE.md'};.", APPSRC / "main.py")
    # the user's own settings/keys are created on first run; never ship the author's
    for leftover in (DIST / "JarvisLive" / "_internal" / "config" / "api_keys.json",):
        leftover.unlink(missing_ok=True)


def build_wake():
    """The background "Hey Jarvis" listener. Needs a Python with openwakeword, PySide6, sounddevice, psutil
    (set JARVIS_WAKE_PYTHON to it; defaults to the Python running this script)."""
    import os
    py = os.environ.get("JARVIS_WAKE_PYTHON", sys.executable)
    subprocess.run([py, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed", "--name", "JarvisLiveWake",
                    "--icon", str(ICON), "--distpath", str(DIST), "--workpath", str(WORK), "--specpath", str(WORK),
                    "--collect-data", "openwakeword", "--collect-submodules", "openwakeword", "--collect-binaries", "onnxruntime",
                    "--hidden-import", "onnxruntime", "--exclude-module", "tkinter", str(HERE / "wake_app.py")], check=True, cwd=ROOT)


def build_installer():
    app = DIST / "JarvisLive"
    assert (app / "JarvisLive.exe").exists(), "build the app first"
    build_wake()
    shutil.copy2(DIST / "JarvisLiveWake.exe", app / "JarvisLiveWake.exe")
    pyi("--onefile", "--windowed", "--name", "Uninstall", "--icon", ICON, "--paths", HERE, HERE / "uninstall_app.py")
    shutil.copy2(DIST / "Uninstall.exe", app / "Uninstall.exe")
    payload = HERE / "payload.zip"
    print("zipping payload...", flush=True)
    with zipfile.ZipFile(payload, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in app.rglob("*"):
            if f.is_file():
                z.write(f, f.relative_to(app))
    pyi("--onefile", "--windowed", "--name", "JarvisLiveSetup", "--icon", ICON, "--paths", HERE,
        "--add-data", f"{payload};.", "--add-data", f"{ROOT / 'LICENSE'};.", "--add-data", f"{ICON};.", HERE / "setup_app.py")
    payload.unlink(missing_ok=True)
    out = DIST / "JarvisLiveSetup.exe"
    print("\nInstaller:", out, f"({out.stat().st_size / 1e6:.0f} MB)")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("all", "app"):
        build_app()
    if what in ("all", "installer"):
        build_installer()
