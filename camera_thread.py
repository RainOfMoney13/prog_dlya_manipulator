# camera_thread.py
import cv2
import numpy as np
from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtGui import QImage

class VideoThread(QThread):
    # Сигнал: кадр, есть ли человек (от YOLO или SmartCamera), классы объектов
    change_pixmap_signal = pyqtSignal(np.ndarray, bool, list)
    def __init__(self, source=0):
        super().__init__()
        self._run_flag = True
        self.source = source # 0 для веб-камеры или "rtsp://..."

    def run(self):
        cap = cv2.VideoCapture(self.source)
        if not cap.isOpened():
            print(f"ОШИБКА: Не удалось открыть камеру {self.source}")
            return

        while self._run_flag:
            ret, frame = cap.read()
            if not ret:
                continue

            human_detected = False # Заглушка, если YOLO нет
            self.change_pixmap_signal.emit(frame, human_detected, [])
            self.msleep(30) 
        cap.release()

    def stop(self):
        self._run_flag = False
        self.wait()