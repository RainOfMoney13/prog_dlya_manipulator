import cv2
import numpy as np
from PyQt5.QtCore import QThread, pyqtSignal
from ultralytics import YOLO


class VideoThread(QThread):
    change_pixmap_signal = pyqtSignal(np.ndarray, bool, list)

    def __init__(self):
        super().__init__()
        self._run_flag = True
        self.detect_enabled = False
        self.detect_defect = False
        # ИЗМЕНЕНО: ключи — кириллица, как в GUI-файле. Убедитесь, что в GUI
        # используются именно эти символы (А U+0410, Б U+0411, В U+0412).
        self.classes_to_detect = {"А": False, "Б": False, "В": False}
        self.detect_human = False
        # ИЗМЕНЕНО: флаг — блокировать ли детали при найденном человеке
        self.block_on_human = True

        try:
            self.model = YOLO("runs/detect/defect_model/weights/best.pt")
            self.human_model = YOLO("yolov8n.pt")
            print("Модели YOLO успешно загружены!")
        except Exception as e:
            print(f"Ошибка загрузки YOLO: {e}")
            self.model = None
            self.human_model = None

    def run(self):
        cap = cv2.VideoCapture(0)

        if not cap.isOpened():
            print("Камера не найдена!")
            return

        while self._run_flag:
            ret, frame = cap.read()
            if not ret:
                continue

            human_detected = False
            detected_classes = []

            if self.detect_enabled:
                # === 1. ДЕТЕКЦИЯ ЧЕЛОВЕКА ===
                if self.detect_human and self.human_model:
                    human_results = self.human_model(
                        frame, classes=[0], conf=0.25, verbose=False
                    )
                    if len(human_results[0].boxes) > 0:
                        human_detected = True
                        for box in human_results[0].boxes:
                            x1, y1, x2, y2 = map(int, box.xyxy[0])
                            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                            cv2.putText(
                                frame, "HUMAN", (x1, y1 - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2,
                            )

                # === 2. ДЕТЕКЦИЯ ДЕТАЛЕЙ ===
                # ИЗМЕНЕНО: conf 0.5 -> 0.25 (стабильнее на слабой nano-модели)
                # ИЗМЕНЕНО: добавлен self.block_on_human
                if self.model and (not human_detected or not self.block_on_human):
                    results = self.model(frame, conf=0.25, verbose=False)

                    name_map = {
                        "object_A": "А",
                        "object_B": "Б",
                        "object_V": "В",
                        "defect": "Брак",
                    }

                    for r in results:
                        for box in r.boxes:
                            cls_id = int(box.cls[0])
                            conf = float(box.conf[0])
                            class_name = self.model.names[cls_id]
                            ru_name = name_map.get(class_name, class_name)

                            # Фильтр по чекбоксам
                            if ru_name in ["А", "Б", "В"] and not self.classes_to_detect.get(ru_name, False):
                                continue
                            if ru_name == "Брак" and not self.detect_defect:
                                continue

                            x1, y1, x2, y2 = map(int, box.xyxy[0])
                            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                            label = f"{ru_name} ({conf:.2f})"
                            cv2.putText(
                                frame, label, (x1, y1 - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2,
                            )
                            detected_classes.append(ru_name)

            self.change_pixmap_signal.emit(frame, human_detected, detected_classes)
            # ИЗМЕНЕНО: комментарий был неверным (30 мс ≠ 30 FPS)
            self.msleep(10)

        cap.release()

    def stop(self):
        self._run_flag = False
        # ИЗМЕНЕНО: таймаут, чтобы GUI не завис на долгом инференсе
        if not self.wait(3000):
            print("Поток не завершился за 3 сек — принудительное завершение")
            self.terminate()