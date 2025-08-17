import torch
import torchvision.transforms as transforms
from PIL import Image
import argparse
import json
import os
import sys
from pathlib import Path
import time


class ImageClassifier:
    """Клас для класифікації зображень за допомогою MobileNetV2"""
    
    def __init__(self, model_path="model.pt", device=None):
        """
        Ініціалізація класифікатора
        
        Args:
            model_path (str): Шлях до TorchScript моделі
            device (str): Пристрій для inference ('cpu', 'cuda')
        """
        self.model_path = model_path
        self.device = device if device else ("cuda" if torch.cuda.is_available() else "cpu")
        
        print(f"🚀 Ініціалізація класифікатора...")
        print(f"📱 Пристрій: {self.device}")
        
        # Завантаження моделі
        self.model = self._load_model()
        
        # Налаштування трансформацій для зображень
        self.transform = self._setup_transforms()
        
        # Завантаження міток класів
        self.class_labels = self._load_class_labels()
        
        print(f"✅ Класифікатор готовий до роботи!")
    
    def _load_model(self):
        """Завантаження TorchScript моделі"""
        try:
            if not os.path.exists(self.model_path):
                raise FileNotFoundError(f"Модель не знайдена: {self.model_path}")
            
            print(f"📂 Завантаження моделі з {self.model_path}...")
            model = torch.jit.load(self.model_path, map_location=self.device)
            model.eval()
            
            # Розмір моделі
            model_size = os.path.getsize(self.model_path) / (1024 * 1024)
            print(f"📊 Розмір моделі: {model_size:.2f} MB")
            
            return model
            
        except Exception as e:
            print(f"❌ Помилка завантаження моделі: {str(e)}")
            raise
    
    def _setup_transforms(self):
        """Налаштування трансформацій для preprocessing зображень"""
        return transforms.Compose([
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],  # ImageNet mean
                std=[0.229, 0.224, 0.225]   # ImageNet std
            )
        ])
    
    def _load_class_labels(self):
        """Завантаження міток класів ImageNet"""
        labels_file = "imagenet_classes.txt"
        
        if os.path.exists(labels_file):
            with open(labels_file, 'r') as f:
                labels = {}
                for line in f:
                    if ':' in line:
                        idx, label = line.strip().split(':', 1)
                        labels[int(idx)] = label.strip()
                return labels
        else:
            # Якщо файл не знайдено, створюємо базові мітки
            return {i: f"class_{i}" for i in range(1000)}
    
    def preprocess_image(self, image_path):
        """
        Preprocessing зображення для inference
        
        Args:
            image_path (str): Шлях до зображення
            
        Returns:
            torch.Tensor: Preprocessed тензор зображення
        """
        try:
            if not os.path.isabs(image_path):
                # Робимо шлях відносно директорії скрипта
                script_dir = os.path.dirname(os.path.abspath(__file__))
                image_path = os.path.join(script_dir, image_path)

            if not os.path.exists(image_path):
                raise FileNotFoundError(f"Зображення не знайдено: {image_path}")
            
            image = Image.open(image_path).convert('RGB')
            
            # Застосування трансформацій
            image_tensor = self.transform(image)
            
            # Додавання batch dimension
            image_tensor = image_tensor.unsqueeze(0)
            
            return image_tensor.to(self.device)
            
        except Exception as e:
            print(f"❌ Помилка обробки зображення: {str(e)}")
            raise
    
    def predict(self, image_path, top_k=3):
        """
        Виконання inference та отримання топ-K передбачень
        
        Args:
            image_path (str): Шлях до зображення
            top_k (int): Кількість топ класів для повернення
            
        Returns:
            list: Список словників з передбаченнями
        """
        try:
            print(f"🖼️  Обробка зображення: {image_path}")
            
            # Preprocessing
            start_time = time.time()
            image_tensor = self.preprocess_image(image_path)
            preprocess_time = time.time() - start_time
            
            # Inference
            start_time = time.time()
            with torch.no_grad():
                outputs = self.model(image_tensor)
                probabilities = torch.nn.functional.softmax(outputs[0], dim=0)
            
            inference_time = time.time() - start_time
            
            # Отримання топ-K результатів
            top_probs, top_indices = torch.topk(probabilities, top_k)
            
            # Формування результатів
            results = []
            for i in range(top_k):
                class_idx = top_indices[i].item()
                probability = top_probs[i].item()
                class_name = self.class_labels.get(class_idx, f"unknown_class_{class_idx}")
                
                results.append({
                    "rank": i + 1,
                    "class_id": class_idx,
                    "class_name": class_name,
                    "probability": probability,
                    "confidence_percent": f"{probability * 100:.2f}%"
                })
            
            # Статистика виконання
            total_time = preprocess_time + inference_time
            
            print(f"⏱️  Час preprocessing: {preprocess_time*1000:.2f} ms")
            print(f"⏱️  Час inference: {inference_time*1000:.2f} ms")
            print(f"⏱️  Загальний час: {total_time*1000:.2f} ms")
            
            return results
            
        except Exception as e:
            print(f"❌ Помилка inference: {str(e)}")
            raise
    
    def predict_and_display(self, image_path, top_k=3):
        """Виконання передбачення та виведення результатів у зручному форматі"""
        
        print(f"\n{'='*60}")
        print(f"🎯 КЛАСИФІКАЦІЯ ЗОБРАЖЕННЯ")
        print(f"{'='*60}")
        
        try:
            results = self.predict(image_path, top_k)
            
            print(f"\n🏆 ТОП-{top_k} ПЕРЕДБАЧЕНИХ КЛАСІВ:")
            print(f"{'-'*60}")
            
            for result in results:
                rank = result["rank"]
                class_name = result["class_name"]
                confidence = result["confidence_percent"]
                
                print(f"{rank}. {class_name:<30} {confidence:>10}")
            
            print(f"{'-'*60}")
            
            return results
            
        except Exception as e:
            print(f"❌ Помилка: {str(e)}")
            return None


def create_sample_image():
    """Створення тестового зображення якщо його немає"""
    
    sample_path = "sample_image.jpg"
    
    if not os.path.exists(sample_path):
        try:
            from PIL import Image, ImageDraw, ImageFont
            
            # Створення простого тестового зображення
            img = Image.new('RGB', (224, 224), color='lightblue')
            draw = ImageDraw.Draw(img)
            
            # Малюємо прості фігури
            draw.rectangle([50, 50, 174, 174], fill='red', outline='black', width=2)
            draw.ellipse([75, 75, 149, 149], fill='yellow', outline='black', width=2)
            
            # Намагаємося додати текст
            try:
                draw.text((112, 200), "TEST", fill='black', anchor='mm')
            except:
                pass  # Якщо шрифт недоступний
            
            img.save(sample_path, 'JPEG')
            print(f"✅ Створено тестове зображення: {sample_path}")
            
        except ImportError:
            print("⚠️  Не вдалося створити тестове зображення (PIL недоступний)")
            return None
    
    return sample_path


def main():
    """Основна функція для CLI інтерфейсу"""
    
    parser = argparse.ArgumentParser(
        description="🖼️  ML Inference сервіс для класифікації зображень",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Приклади використання:
    python inference.py --image photo.jpg
    python inference.py --image photo.jpg --top-k 5
    python inference.py --create-sample
        """
    )
    
    parser.add_argument(
        "--image", "-i",
        type=str,
        help="Шлях до зображення для класифікації"
    )
    
    parser.add_argument(
        "--top-k", "-k",
        type=int,
        default=3,
        help="Кількість топ класів для виведення (за замовчуванням: 3)"
    )
    
    parser.add_argument(
        "--model", "-m",
        type=str,
        default="model.pt",
        help="Шлях до моделі (за замовчуванням: model.pt)"
    )
    
    parser.add_argument(
        "--device", "-d",
        type=str,
        choices=["cpu", "cuda"],
        help="Пристрій для inference (auto-detect за замовчуванням)"
    )
    
    parser.add_argument(
        "--create-sample",
        action="store_true",
        help="Створити тестове зображення для демонстрації"
    )
    
    parser.add_argument(
        "--json",
        action="store_true",
        help="Вивести результат у JSON форматі"
    )
    
    args = parser.parse_args()
    
    # Створення тестового зображення якщо потрібно
    if args.create_sample:
        sample_path = create_sample_image()
        if sample_path and not args.image:
            args.image = sample_path
    
    # Перевірка наявності зображення
    if not args.image:
        print("❌ Необхідно вказати шлях до зображення (--image)")
        print("💡 Використовуйте --create-sample для створення тестового зображення")
        parser.print_help()
        sys.exit(1)
    
    try:
        # Ініціалізація класифікатора
        classifier = ImageClassifier(
            model_path=args.model,
            device=args.device
        )
        
        # Виконання класифікації
        if args.json:
            results = classifier.predict(args.image, args.top_k)
            print(json.dumps(results, indent=2, ensure_ascii=False))
        else:
            classifier.predict_and_display(args.image, args.top_k)
        
    except Exception as e:
        print(f"\n❌ Критична помилка: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
