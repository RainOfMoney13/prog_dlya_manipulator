import os
import cv2
import numpy as np
import yaml
import random
from collections import defaultdict
from sklearn.model_selection import train_test_split


class AutoLabeler:
    def __init__(self, input_path="database", output_path="labeled_dataset"):
        self.input_path = input_path
        self.output_path = output_path

        self.classes_map = {
            "A": 0,
            "B": 1,
            "V": 2,
            "reject": 3,
        }
        self.class_names = ["object_A", "object_B", "object_V", "defect"]

        for folder in ["images/train", "images/val", "labels/train", "labels/val"]:
            os.makedirs(os.path.join(self.output_path, folder), exist_ok=True)

    def detect_objects(self, image):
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
            # ИЗМЕНЕНО: верхняя граница 0.9 -> 0.98, чтобы не отсечь крупный объект
            if 0.005 * img_area < area < 0.98 * img_area:
                x, y, w, h = cv2.boundingRect(cnt)
                candidates.append((area, [x, y, w, h]))

        if not candidates:
            return []

        candidates.sort(key=lambda t: t[0], reverse=True)
        return [candidates[0][1]]

    def _collect_images(self):
        all_images = []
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

        labels = [cid for _, cid, _ in all_images]
        indices = list(range(len(all_images)))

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

        random.shuffle(indices)

        # ИЗМЕНЕНО: счётчик пустых разметок
        empty_labels = 0

        for n, idx in enumerate(indices, start=1):
            img_path, class_id, folder_name = all_images[idx]
            image = cv2.imread(img_path)
            if image is None:
                print(f"ПРЕДУПРЕЖДЕНИЕ: не удалось прочитать {img_path}")
                continue

            h_img, w_img = image.shape[:2]
            split = split_map[idx]

            base = os.path.basename(img_path)
            filename = f"{folder_name}_{base}"

            out_img_path = os.path.join(
                self.output_path, "images", split, filename
            )
            cv2.imwrite(out_img_path, image)

            bboxes = self.detect_objects(image)
            label_name = os.path.splitext(filename)[0] + ".txt"
            label_path = os.path.join(
                self.output_path, "labels", split, label_name
            )

            # ИЗМЕНЕНО: предупреждение о пустых разметках
            if not bboxes:
                empty_labels += 1
                print(f"  ⚠️  {filename}: объект не найден, пустой label")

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

        # ИЗМЕНЕНО: итоговая статистика по пустым разметкам
        print(f"\nПустых разметок: {empty_labels}/{len(indices)}")
        if empty_labels > 0.3 * len(indices):
            print(
                "⚠️  Больше 30% пустых меток — модель будет плохо учиться!\n"
                "    Проверьте фильтр площади в detect_objects() "
                "(сейчас 0.005 * img_area)."
            )

        config = {
            "path": os.path.abspath(self.output_path),
            "train": "images/train",
            "val": "images/val",
            "names": {i: name for i, name in enumerate(self.class_names)},
        }
        yaml_path = os.path.join(self.output_path, "dataset.yaml")
        with open(yaml_path, "w", encoding="utf-8") as f:
            yaml.dump(config, f, sort_keys=False, allow_unicode=True)

        print(f"\nГОТОВО! Датасет сохранён в {self.output_path}")
        print(f"Конфиг: {yaml_path}")


if __name__ == "__main__":
    labeler = AutoLabeler("database", "labeled_dataset")
    labeler.process_dataset()