from ultralytics import YOLO
import cv2
import os

# Проверяем, что файл есть
model_path = "best_defect_model.pt"
if not os.path.exists(model_path):
    print(f"❌ Ошибка: {model_path} не найден!")
    exit()

model = YOLO(model_path)
img_path = "database/A/1.jpg" # Укажите вашу картинку
img = cv2.imread(img_path)

# Запускаем с очень низким порогом уверенности (0.01)
results = model(img, conf=0.01)

for r in results:
    print(f"Найдено объектов: {len(r.boxes)}")
    for box in r.boxes:
        print(f"Класс: {model.names[int(box.cls[0])]}, Уверенность: {float(box.conf[0]):.3f}")
    
    # Сохраняем результат
    cv2.imwrite("test_result.jpg", r.plot())
    print("Результат сохранен в test_result.jpg")