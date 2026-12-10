import os
import cv2
import numpy as np
import yaml
import random
from collections import defaultdict
from sklearn.model_selection import train_test_split


#pip install ultralytics opencv-python numpy pyyaml scikit-learn torch


class AutoLabeler:
    def __init__(self, input_path="database", output_path="labeled_dataset"):
        self.input_path = input_path
        self.output_path = output_path

        # Папка -> ID класса для YOLO
        self.classes_map = {
            "A": 0,
            "B": 1,
            "V": 2,
            "reject": 3,
        }
        self.class_names = ["object_A", "object_B", "object_V", "defect"]

        # Создаём структуру YOLO
        for folder in ["images/train", "images/val", "labels/train", "labels/val"]:
            os.makedirs(os.path.join(self.output_path, folder), exist_ok=True)

    def detect_objects(self, image):
        """
        Ищем ОДИН главный объект на изображении.
        Возвращает список из одного bbox [x, y, w, h] или пустой список.
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        edges = cv2.Canny(blurred, 50, 150)

        kernel = np.ones((5, 5), np.uint8)
        edges = cv2.dilate(edges, kernel, iterations=1)

        contours, _ = cv2.findContours(
            edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        h_img, w_img = image.shape[:2]
        img_area = h_img * w_img

        candidates = []
        for cnt in contours:
            area = cv2.contourArea(cnt)
            # отсекаем совсем мелкий шум и контуры на весь кадр
            if 0.005 * img_area < area < 0.9 * img_area:
                x, y, w, h = cv2.boundingRect(cnt)
                candidates.append((area, [x, y, w, h]))

        if not candidates:
            return []

        # Берём самый крупный контур как главный объект
        candidates.sort(key=lambda t: t[0], reverse=True)
        return [candidates[0][1]]

    def _collect_images(self):
        all_images = []  # (путь, class_id, имя_папки)
        for folder_name, class_id in self.classes_map.items():
            folder_path = os.path.join(self.input_path, folder_name)
            if not os.path.exists(folder_path):
                print(f"ПРЕДУПРЕЖДЕНИЕ: Папка {folder_path} не найдена. Пропускаем.")
                continue

            files = [
                f
                for f in os.listdir(folder_path)
                if f.lower().endswith((".jpg", ".png", ".jpeg"))
            ]
            print(f"Найдено {len(files)} фото в папке {folder_name} (класс {class_id})")

            for f in files:
                all_images.append(
                    (os.path.join(folder_path, f), class_id, folder_name)
                )
        return all_images

    def process_dataset(self):
        print("Начинаем авторазметку...")

        all_images = self._collect_images()
        if not all_images:
            print("ОШИБКА: Не найдено ни одного фото в папках A, B, V, reject!")
            return

        # Стратифицированный split по class_id
        labels = [cid for _, cid, _ in all_images]
        indices = list(range(len(all_images)))

        # если какого-то класса всего 1 объект — train_test_split со stratify упадёт
        label_counts = defaultdict(int)
        for cid in labels:
            label_counts[cid] += 1

        can_stratify = all(count >= 2 for count in label_counts.values())

        try:
            train_idx, val_idx = train_test_split(
                indices,
                test_size=0.2,
                random_state=42,
                stratify=labels if can_stratify else None,
            )
        except ValueError:
            train_idx, val_idx = train_test_split(
                indices, test_size=0.2, random_state=42
            )

        split_map = {i: "train" for i in train_idx}
        split_map.update({i: "val" for i in val_idx})

        # Перемешаем порядок обработки для равномерного лога
        random.shuffle(indices)

        for n, idx in enumerate(indices, start=1):
            img_path, class_id, folder_name = all_images[idx]
            image = cv2.imread(img_path)
            if image is None:
                print(f"ПРЕДУПРЕЖДЕНИЕ: не удалось прочитать {img_path}")
                continue

            h_img, w_img = image.shape[:2]
            split = split_map[idx]

            # Префикс папки, чтобы файлы из A/ и B/ не перезаписывали друг друга
            base = os.path.basename(img_path)
            filename = f"{folder_name}_{base}"

            # 1. Сохраняем картинку
            out_img_path = os.path.join(
                self.output_path, "images", split, filename
            )
            cv2.imwrite(out_img_path, image)

            # 2. Ищем объекты и пишем txt
            bboxes = self.detect_objects(image)
            label_name = os.path.splitext(filename)[0] + ".txt"
            label_path = os.path.join(
                self.output_path, "labels", split, label_name
            )

            with open(label_path, "w") as f:
                for bbox in bboxes:
                    x, y, w, h = bbox
                    x_center = (x + w / 2) / w_img
                    y_center = (y + h / 2) / h_img
                    w_norm = w / w_img
                    h_norm = h / h_img
                    f.write(
                        f"{class_id} {x_center:.6f} {y_center:.6f} "
                        f"{w_norm:.6f} {h_norm:.6f}\n"
                    )

            if n % 10 == 0 or n == len(indices):
                print(f"Обработано {n}/{len(indices)}")

        # 3. dataset.yaml
        config = {
            "path": os.path.abspath(self.output_path),
            "train": "images/train",
            "val": "images/val",
            "names": {i: name for i, name in enumerate(self.class_names)},
        }
        yaml_path = os.path.join(self.output_path, "dataset.yaml")
        with open(yaml_path, "w", encoding="utf-8") as f:
            yaml.dump(
                config, f, sort_keys=False, allow_unicode=True
            )

        print(f"\nГОТОВО! Датасет сохранён в {self.output_path}")
        print(f"Конфиг: {yaml_path}")


if __name__ == "__main__":
    labeler = AutoLabeler("database", "labeled_dataset")
    labeler.process_dataset()