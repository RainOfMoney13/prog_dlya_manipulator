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
        self.classes_to_detect = {"А": False, "Б": False, "В": False}
        self.detect_human = False

        try:
            self.model = YOLO("runs/detect/defect_model/weights/best.pt")
            self.human_model = YOLO("yolov8n.pt")
            print("YOLO загружено. Классы модели:", self.model.names)
        except Exception as e:
            print("Ошибка YOLO:", e)
            self.model = None

    def run(self):
        cap = cv2.VideoCapture("video.mp4")
        while self._run_flag:
            ret, frame = cap.read()
            if not ret: break
            
            if self.detect_enabled and self.model:
                # Тот же поиск контуров, что и в авторазметке
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                blurred = cv2.GaussianBlur(gray, (15, 15), 0)
                thresh = cv2.adaptiveThreshold(blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 2)
                kernel = np.ones((5,5), np.uint8)
                thresh = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel, iterations=2)
                contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

                for cnt in contours:
                    area = cv2.contourArea(cnt)
                    if 1500 < area < 30000:
                        x, y, w_box, h_box = cv2.boundingRect(cnt)
                        roi = frame[y:y+h_box, x:x+w_box]
                        if roi.size == 0: continue
                        
                        # Отдаем в YOLO только вырезанный объект
                        results = self.model(roi, conf=0.15, verbose=False)
                        for r in results:
                            for box in r.boxes:
                                cls_id = int(box.cls[0])
                                class_name = self.model.names[cls_id]
                                
                                # Превращаем object_A в А
                                name_map = {"object_A": "А", "object_B": "Б", "object_V": "В", "defect": "Брак"}
                                ru_name = name_map.get(class_name, class_name)
                                
                                if ru_name in ["А", "Б", "В"] and not self.classes_to_detect.get(ru_name, False): continue
                                if ru_name == "Брак" and not self.detect_defect: continue

                                cv2.rectangle(frame, (x, y), (x+w_box, y+h_box), (0, 255, 0), 2)
                                label = f"{ru_name} ({float(box.conf[0]):.2f})"
                                cv2.putText(frame, label, (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

            self.change_pixmap_signal.emit(frame, False, [])
            self.msleep(30)
        cap.release()

    def stop(self):
        self._run_flag = False
        self.wait()