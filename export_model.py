import urllib.request
import torch
import torchvision.models as models
import torchvision.transforms as transforms
from torch.jit import trace
import os


def export_mobilenet_model():
    """Експорт MobileNetV2 моделі у TorchScript формат"""
    
    print("🚀 Завантаження MobileNetV2 моделі...")
    
    # Завантаження попередньо навченої MobileNetV2 моделі
    model = models.mobilenet_v2(pretrained=True)
    
    # Встановлення режиму evaluation (важливо для inference)
    model.eval()
    
    print("✅ Модель завантажена успішно")
    
    # Створення dummy input для трасування моделі
    # MobileNetV2 очікує вхід розміром (batch_size, channels, height, width)
    dummy_input = torch.randn(1, 3, 224, 224)
    
    print("🔄 Конвертування моделі в TorchScript формат...")
    
    try:
        # Трасування моделі для створення TorchScript
        traced_model = trace(model, dummy_input)
        
        # Збереження моделі
        model_path = "model.pt"
        traced_model.save(model_path)
        
        print(f"✅ Модель успішно збережена як {model_path}")
        
        # Перевірка розміру файлу
        file_size = os.path.getsize(model_path) / (1024 * 1024)  # MB
        print(f"📊 Розмір файлу моделі: {file_size:.2f} MB")
        
        # Тест завантаження збереженої моделі
        print("🧪 Тестування завантаженої моделі...")
        loaded_model = torch.jit.load(model_path)
        
        # Тест inference з dummy input
        with torch.no_grad():
            output = loaded_model(dummy_input)
            print(f"✅ Тест пройшов успішно. Форма виходу: {output.shape}")
            print(f"📈 Кількість класів: {output.shape[1]}")
        
        return model_path
        
    except Exception as e:
        print(f"❌ Помилка при експорті моделі: {str(e)}")
        raise


def create_class_labels_file():
    """Створення файлу з мітками класів ImageNet"""
    print("📝 Створення файлу з мітками класів...")

    labels_file = "imagenet_classes.txt"
    gist_url = "https://gist.githubusercontent.com/yrevar/942d3a0ac09ec9e5eb3a/raw/imagenet1000_clsidx_to_labels.txt"

    try:
        # Завантажуємо gist з класами
        with urllib.request.urlopen(gist_url) as response:
            text = response.read().decode("utf-8").strip()

        # Видаляємо фігурні дужки на початку і в кінці, якщо вони є
        if text.startswith("{"):
            text = text[1:]
        if text.endswith("}"):
            text = text[:-1]

        # Розбиваємо на рядки по комі
        lines = text.split(",\n")

        # Перетворюємо gist у формат "idx: label"
        with open(labels_file, "w") as f:
            for line in lines:
                # рядок вигляду: '0: "tench",'
                parts = line.strip().split(":")
                if len(parts) == 2:
                    idx = parts[0].strip()
                    label = parts[1].strip().strip('",')
                    label = label.strip('"')
                    f.write(f"{idx}: {label}\n")

        print(f"✅ Файл з мітками класів створено: {labels_file}")
        print(f"📊 Кількість класів у файлі: {len(lines)}")

    except Exception as e:
        print(f"❌ Помилка при створенні файлу міток: {str(e)}")


def print_model_info():
    """Виведення інформації про модель"""
    
    print("\n" + "="*50)
    print("📋 ІНФОРМАЦІЯ ПРО МОДЕЛЬ")
    print("="*50)
    print("🏷️  Назва: MobileNetV2")
    print("🎯 Призначення: Класифікація зображень (ImageNet)")
    print("📏 Вхід: RGB зображення 224x224 пікселів")
    print("📊 Вихід: 1000 класів (ймовірності)")
    print("🔄 Формат: TorchScript (.pt)")
    print("⚡ Оптимізація: Готова для production inference")
    print("="*50)


if __name__ == "__main__":
    try:
        print("🎯 Експорт MobileNetV2 моделі для ML inference сервісу")
        print("-" * 60)
        
        # Експорт моделі
        model_path = export_mobilenet_model()
        
        # Створення файлу з мітками
        create_class_labels_file()
        
        # Виведення інформації
        print_model_info()
        
        print("\n✨ Експорт завершено успішно!")
        print(f"📁 Файли створено:")
        print(f"   • {model_path}")
        print(f"   • imagenet_classes.txt")
        print("\n🚀 Тепер можна використовувати модель в inference.py")
        
    except Exception as e:
        print(f"\n❌ Критична помилка: {str(e)}")
        exit(1)
