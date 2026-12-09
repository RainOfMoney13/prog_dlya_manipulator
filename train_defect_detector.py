import os
import yaml
from ultralytics import YOLO
import torch

def train_model():
    print("="*60)
    print("ЗАПУСК ОБУЧЕНИЯ МОДЕЛИ YOLO")
    print("="*60)

    dataset_yaml = "labeled_dataset/dataset.yaml"
    if not os.path.exists(dataset_yaml):
        print(f"ОШИБКА: Файл {dataset_yaml} не найден!")
        print("Сначала запустите auto_labeling.py, чтобы создать датасет.")
        return

    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    print(f"Обучение будет проходить на: {device.upper()}")

    print("Загрузка базовой модели yolov8n.pt...")
    model = YOLO('yolov8n.pt')

    print("Начинаем обучение (это может занять время)...")
    try:
        results = model.train(
            data=dataset_yaml,
            epochs=50,
            imgsz=640,
            batch=8,
            device=device,
            name="defect_model",
            exist_ok=True,
            patience=15,
            verbose=True
        )

        print("\n" + "="*60)
        print("ОБУЧЕНИЕ ЗАВЕРШЕНО")
        print(f"Результаты сохранены в: {os.path.abspath(str(results.save_dir))}")
        print("="*60)

    except Exception as e:
        print(f"ОШИБКА ПРИ ОБУЧЕНИИ: {e}")

if __name__ == "__main__":
    train_model()