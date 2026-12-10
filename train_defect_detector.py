from pathlib import Path

import torch
import yaml
from ultralytics import YOLO


def train_model():
    print("=" * 60)
    print("ЗАПУСК ОБУЧЕНИЯ МОДЕЛИ YOLO")
    print("=" * 60)

    dataset_yaml = Path("labeled_dataset/dataset.yaml")
    if not dataset_yaml.exists():
        print(f"ОШИБКА: Файл {dataset_yaml} не найден!")
        print("Сначала запустите auto_labeling.py, чтобы создать датасет.")
        return

    try:
        with open(dataset_yaml, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        for key in ("path", "train", "val", "names"):
            if key not in cfg:
                print(f"ОШИБКА: в {dataset_yaml} отсутствует ключ '{key}'")
                return
    except Exception as e:
        print(f"ОШИБКА чтения {dataset_yaml}: {e}")
        return

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Обучение будет проходить на: {device.upper()}")

    print("Загрузка базовой модели yolov8n.pt...")
    model = YOLO("yolov8n.pt")

    print("Начинаем обучение (это может занять время)...")
    try:
        model.train(
            data=str(dataset_yaml),
            epochs=50,
            imgsz=640,
            batch=8,
            device=device,
            name="defect_model",
            exist_ok=True,
            patience=15,
            verbose=True,
        )
    except Exception as e:
        print(f"ОШИБКА ПРИ ОБУЧЕНИИ: {e}")
        return

    best_model_path = Path("runs/detect/defect_model/weights/best.pt")

    if best_model_path.exists():
        print("\n" + "=" * 60)
        print("ОБУЧЕНИЕ ЗАВЕРШЕНО УСПЕШНО!")
        print(f"Лучшая модель сохранена по пути: {best_model_path.resolve()}")
        print("=" * 60)
    else:
        print(f"ВНИМАНИЕ: best.pt не найден по пути {best_model_path}")


if __name__ == "__main__":
    train_model()







# В GUI должно быть ТАК (кириллица):
self.video_thread.classes_to_detect["А"] = checkbox_A.isChecked()
self.video_thread.classes_to_detect["Б"] = checkbox_B.isChecked()
self.video_thread.classes_to_detect["В"] = checkbox_V.isChecked()
self.video_thread.detect_defect = checkbox_defect.isChecked()