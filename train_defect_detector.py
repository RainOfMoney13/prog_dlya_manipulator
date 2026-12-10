import os
import shutil
from pathlib import Path

import torch
import yaml
from ultralytics import YOLO


def train_model():
    print("=" * 60)
    print("ЗАПУСК ОБУЧЕНИЯ МОДЕЛИ YOLO")
    print("=" * 60)

    # 1. Проверяем конфиг датасета
    dataset_yaml = Path("labeled_dataset/dataset.yaml")
    if not dataset_yaml.exists():
        print(f"ОШИБКА: Файл {dataset_yaml} не найден!")
        print("Сначала запустите auto_labeling.py, чтобы создать датасет.")
        return

    # Проверим, что в yaml есть нужные ключи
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

    # 2. Устройство
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Обучение будет проходить на: {device.upper()}")

    # 3. Базовая модель
    print("Загрузка базовой модели yolov8n.pt...")
    model = YOLO("yolov8n.pt")

    # 4. Обучение
    print("Начинаем обучение (это может занять время)...")
    try:
        results = model.train(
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

    # 5. Копируем лучшую модель (путь берём из results.save_dir)
    save_dir = Path(getattr(results, "save_dir", "runs/detect/defect_model"))
    best_model_path = save_dir / "weights" / "best.pt"

    if best_model_path.exists():
        os.makedirs("trained_models", exist_ok=True)
        final_path = Path("trained_models/best_defect_model.pt")
        shutil.copy(best_model_path, final_path)
        print("\n" + "=" * 60)
        print("ОБУЧЕНИЕ ЗАВЕРШЕНО УСПЕШНО!")
        print(f"Лучшая модель сохранена по пути: {final_path.resolve()}")
        print("=" * 60)
    else:
        print(f"ВНИМАНИЕ: best.pt не найден по пути {best_model_path}")


if __name__ == "__main__":
    train_model()