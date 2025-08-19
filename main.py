import sys
import time
import threading
from pathlib import Path

from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton, QLabel, QFileDialog
from PySide6.QtCore import Qt

import mss
import imageio

class Recorder:
    def __init__(self):
        self._running = False
        self.frames = []
        self.fps = 10

    def start(self):
        self._running = True
        self.frames = []
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if hasattr(self, "_thread"):
            self._thread.join()

    def _capture_loop(self):
        sct = mss.mss()
        monitor = sct.monitors[1]  # primary monitor
        frame_interval = 1.0 / self.fps
        while self._running:
            img = sct.grab(monitor)
            # mss returns BGRA raw; imageio expects RGB. Convert via PIL inside imageio by providing numpy array in RGB
            import numpy as np
            frame = np.array(img)[:, :, :3][:, :, ::-1]  # BGRA->BGR->RGB
            self.frames.append(frame)
            time.sleep(frame_interval)

    def save_gif(self, path: str):
        if not self.frames:
            return False
        imageio.mimsave(path, self.frames, fps=self.fps)
        return True

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Screen2GIF+ (MVP)")
        layout = QVBoxLayout()
        self.label = QLabel("Нажмите Start для начала записи экрана")
        self.label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.label)

        self.btn_start = QPushButton("Start")
        self.btn_stop = QPushButton("Stop & Save")
        self.btn_stop.setEnabled(False)
        layout.addWidget(self.btn_start)
        layout.addWidget(self.btn_stop)

        self.setLayout(layout)

        self.rec = Recorder()

        self.btn_start.clicked.connect(self.on_start)
        self.btn_stop.clicked.connect(self.on_stop)

    def on_start(self):
        self.rec.start()
        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.label.setText("Идёт запись... Нажмите Stop для сохранения GIF")

    def on_stop(self):
        self.rec.stop()
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)

        default = str(Path.home() / "recording.gif")
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить GIF", default, "GIF Files (*.gif)")
        if path:
            ok = self.rec.save_gif(path)
            self.label.setText("GIF сохранён: " + (path if ok else "ничего не записано"))
        else:
            self.label.setText("Сохранение отменено")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = MainWindow()
    w.resize(360, 200)
    w.show()
    sys.exit(app.exec())
