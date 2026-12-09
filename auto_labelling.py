import os
import cv2
import numpy as np
import yaml
import random

class AutoLabeler:
    def __init__(self, input_path="database", output_path="labeled_dataset"):
        self.input_path = input_path
        self.output_path = output_path
        self.classes_map = {"A": 0, "B": 1, "V": 2, "reject": 3}
        self.class_names = ["object_A", "object_B", "object_V", "defect"]
        
        for folder in ["images/train", "images/val", "labels/train", "labels/val"]:
            os.makedirs(os.path.join(self.output_path, folder), exist_ok=True)

    def detect_objects(self, image):
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (15, 15), 0)
        thresh = cv2.adaptiveThreshold(blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 2)
        kernel = np.ones((5,5), np.uint8)
        thresh = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel, iterations=2)
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        bboxes = []
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if 1500 < area < 30000: 
                x, y, w, h = cv2.boundingRect(cnt)
                if 0.3 < float(w)/h < 3.0:
                    bboxes.append([x, y, w, h])
        return bboxes

    def process_dataset(self):
        print("Начинаем авторазметку...")
        all_images = []
        for folder_name, class_id in self.classes_map.items():
            folder_path = os.path.join(self.input_path, folder_name)
            if not os.path.exists(folder_path): continue
            for f in os.listdir(folder_path):
                if f.lower().endswith(('.jpg', '.png', '.jpeg')):
                    all_images.append((os.path.join(folder_path, f), class_id))
                
        if not all_images:
            print("ОШИБКА: Нет картинок в папке database!")
            return

        random.shuffle(all_images)
        split_idx = int(len(all_images) * 0.8)
        
        for idx, (img_path, class_id) in enumerate(all_images):
            image = cv2.imread(img_path)
            if image is None: continue
            
            h_img, w_img = image.shape[:2]
            split = "train" if idx < split_idx else "val"
            filename = os.path.basename(img_path)
            
            cv2.imwrite(os.path.join(self.output_path, "images", split, filename), image)
            
            bboxes = self.detect_objects(image)
            label_path = os.path.join(self.output_path, "labels", split, os.path.splitext(filename)[0] + ".txt")
            
            with open(label_path, 'w') as f:
                for x, y, w, h in bboxes:
                    # Нормализация координат (обязательно для YOLO)
                    x_c = (x + w/2) / w_img
                    y_c = (y + h/2) / h_img
                    w_n = w / w_img
                    h_n = h / h_img
                    f.write(f"{class_id} {x_c:.6f} {y_c:.6f} {w_n:.6f} {h_n:.6f}\n")

        config = {
            'path': os.path.abspath(self.output_path),
            'train': 'images/train',
            'val': 'images/val',
            'names': {0: 'object_A', 1: 'object_B', 2: 'object_V', 3: 'defect'}
        }
        with open(os.path.join(self.output_path, "dataset.yaml"), 'w') as f:
            yaml.dump(config, f)
        print("Датасет готов. Теперь запускайте train_defect_detector.py")

if __name__ == "__main__":
    labeler = AutoLabeler()
    labeler.process_dataset()