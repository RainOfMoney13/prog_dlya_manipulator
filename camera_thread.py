# camera_thread.py
import cv2
import numpy as np
from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtGui import QImage

class VideoThread(QThread):
    change_pixmap_signal = pyqtSignal(np.ndarray, bool, list)
    
    def __init__(self, source=0):
        super().__init__()
        self._run_flag = True
        self.source = source
        self.is_running = True 

    def run(self):
        cap = cv2.VideoCapture(self.source)
        if not cap.isOpened():
            print(f"ОШИБКА: Не удалось открыть камеру {self.source}")
            self.is_running = False
            return

        while self._run_flag:
            ret, frame = cap.read()
            if not ret:
                continue

            human_detected = False
            self.change_pixmap_signal.emit(frame, human_detected, [])
            self.msleep(30) 
        cap.release()
        self.is_running = False

    def stop(self):
        self._run_flag = False
        self.wait()