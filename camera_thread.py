import cv2
import numpy as np
from PyQt5.QtCore import QThread, pyqtSignal
from ultralytics import YOLO
import os

class VideoThread(QThread):
    change_pixmap_signal = pyqtSignal(np.ndarray, bool, list)

    def __init__(self):
        super().__init__()
        self._run_flag = True
        self.detect_enabled = False
        self.detect_defect = False
        self.classes_to_detect = {"А": False, "Б": False, "В": False}
        self.detect_human = False

        try:
            self.model = YOLO("best.pt") 
            self.human_model = YOLO("yolov8n.pt")
            print("Модели YOLO успешно загружены!")
        except Exception as e:
            print(f"Ошибка загрузки YOLO: {e}")
            self.model = None
            self.human_model = None

    def run(self):
        # Указываем video.webm
        video_path = "video.webm"
        
        if not os.path.exists(video_path):
            print(f"Файл {video_path} не найден!")
            return

        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            print(f"Не удалось открыть {video_path}. Возможно, файл поврежден.")
            return
            
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        if fps <= 0 or fps > 120:
            fps = 25.0

        # УБРАЛИ VideoWriter, чтобы не ломать файлы и не вызывать ошибку (-215)

        while self._run_flag:
            ret, frame = cap.read()
            if not ret or frame is None:
                # Если видео закончилось или кадр битый
                break 
            
            human_detected = False
            detected_classes = []

            if self.detect_enabled and self.model:
                # Принудительно 3 канала (на всякий случай)
                if len(frame.shape) == 2:
                    frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
                elif frame.shape[2] == 4:
                    frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)

                if self.detect_human and self.human_model:
                    human_results = self.human_model(frame, classes=[0], verbose=False) 
                    if len(human_results[0].boxes) > 0:
                        human_detected = True
                        for box in human_results[0].boxes:
                            x1, y1, x2, y2 = map(int, box.xyxy[0])
                            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                            cv2.putText(frame, "HUMAN", (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
                
                if not human_detected:
                    results = self.model(frame, conf=0.15, verbose=False)
                    for r in results:
                        for box in r.boxes:
                            cls_id = int(box.cls[0])
                            conf = float(box.conf[0])
                            class_name = self.model.names[cls_id]
                            
                            # Словарь для сопоставления
                            name_map = {"object_A": "А", "object_B": "Б", "object_V": "В", "defect": "Брак"}
                            ru_name = name_map.get(class_name, class_name)
                            
                            if ru_name in ["А", "Б", "В"] and not self.classes_to_detect.get(ru_name, False):
                                continue
                            if ru_name == "Брак" and not self.detect_defect:
                                continue
                                
                            x1, y1, x2, y2 = map(int, box.xyxy[0])
                            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                            label = f"{ru_name} ({conf:.2f})"
                            cv2.putText(frame, label, (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                            detected_classes.append(ru_name)

            # Отправляем кадр в PyQt (обязательно .copy(), так как буфер перезаписывается)
            self.change_pixmap_signal.emit(frame.copy(), human_detected, detected_classes)
            
            # Задержка для соответствия FPS
            self.msleep(int(1000 / fps))
            
        cap.release()
        print("Поток видео завершен.")

    def stop(self):
        self._run_flag = False
        self.wait(2000)