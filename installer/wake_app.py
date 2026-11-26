"""Jarvis wake listener. Made by Nur Al Mahtab.

A tiny background app that sits in the system tray, listens on this PC for "Hey Jarvis" (nothing is recorded or sent
anywhere) and opens Jarvis when it hears it. While Jarvis is open it stays quiet so the two never fight over the mic.
Right-click the tray icon: Open Jarvis now / Quit.
"""
import subprocess, sys, threading, time
from pathlib import Path

import psutil
import sounddevice as sd
from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

NAME = "Jarvis"
HERE = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
APP_EXE = HERE / "JarvisLive.exe"
FRAME = 1280                       # 80 ms at 16 kHz
THRESHOLD = 0.5


def app_running() -> bool:
    return any((p.info["name"] or "").lower() == APP_EXE.name.lower() for p in psutil.process_iter(["name"]))


def open_app() -> bool:
    if app_running():
        return True
    if not APP_EXE.exists():
        return False
    subprocess.Popen([str(APP_EXE)], cwd=str(APP_EXE.parent), creationflags=0x00000008 | 0x00000200, close_fds=True)
    return True


class Waker(QObject):
    heard = Signal()
    problem = Signal(str)

    def __init__(self):
        super().__init__()
        self._stop = threading.Event()

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def stop(self):
        self._stop.set()

    def _run(self):
        try:
            from openwakeword.model import Model
            name = "hey_jarvis"
            model = Model(wakeword_models=[name], inference_framework="onnx")
            last = 0.0
            with sd.InputStream(samplerate=16000, channels=1, dtype="int16", blocksize=FRAME) as st:
                while not self._stop.is_set():
                    data, _ = st.read(FRAME)
                    if app_running():                       # Jarvis has the floor: do not listen
                        continue
                    score = float(model.predict(data[:, 0]).get(name, 0.0))
                    if score >= THRESHOLD and time.monotonic() - last > 3.0:
                        last = time.monotonic()
                        model.reset()
                        self.heard.emit()
        except Exception as e:
            self.problem.emit(f"Could not listen: {e}")


def _icon() -> QIcon:
    pm = QPixmap(64, 64)
    pm.fill(QColor(0, 0, 0, 0))
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor(5, 9, 15)); p.setPen(QColor(0, 200, 255)); p.drawEllipse(4, 4, 56, 56)
    p.setBrush(QColor(0, 200, 255)); p.drawEllipse(22, 22, 20, 20)
    p.end()
    return QIcon(pm)


def main() -> int:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    tray = QSystemTrayIcon(_icon())
    tray.setToolTip('Jarvis is listening for "Hey Jarvis"')
    menu = QMenu()
    a_open = QAction("Open Jarvis now"); menu.addAction(a_open)
    menu.addSeparator()
    a_quit = QAction("Quit wake listener"); menu.addAction(a_quit)
    tray.setContextMenu(menu); tray.show()

    def launch():
        if not open_app():
            tray.showMessage(NAME, f"Could not find Jarvis:\n{APP_EXE}")
    w = Waker()
    w.heard.connect(launch)
    w.problem.connect(lambda m: tray.showMessage(NAME, m))
    a_open.triggered.connect(launch)
    a_quit.triggered.connect(lambda: (w.stop(), app.quit()))
    tray.activated.connect(lambda r: launch() if r == QSystemTrayIcon.ActivationReason.DoubleClick else None)
    w.start()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
