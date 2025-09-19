import os
import logging
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
from sklearn.datasets import make_classification
from datetime import datetime
import json

# Налаштування логування
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelTrainer:
    def __init__(self):
        self.model = None
        self.model_version = self.generate_version()
        self.metrics = {}
        
    def generate_version(self):
        """Генерує версію моделі"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"v{timestamp}"
    
    def load_data(self):
        """Завантажує або генерує тренувальні дані"""
        try:
            data_path = os.getenv('TRAINING_DATA_PATH', '/app/data/training_data.csv')
            
            if os.path.exists(data_path):
                logger.info(f"Завантаження даних з {data_path}")
                df = pd.read_csv(data_path)
                X = df.drop('target', axis=1).values
                y = df['target'].values
            else:
                logger.info("Генерація синтетичних даних для тренування")
                X, y = make_classification(
                    n_samples=2000,
                    n_features=4,
                    n_informative=3,
                    n_redundant=1,
                    n_classes=2,
                    random_state=42
                )
                
                # Зберігаємо згенеровані дані
                os.makedirs('/app/data', exist_ok=True)
                df = pd.DataFrame(X, columns=[f'feature_{i}' for i in range(X.shape[1])])
                df['target'] = y
                df.to_csv('/app/data/training_data.csv', index=False)
                
            logger.info(f"Завантажено {X.shape[0]} зразків з {X.shape[1]} ознаками")
            return X, y
            
        except Exception as e:
            logger.error(f"Помилка завантаження даних: {e}")
            raise
    
    def train_model(self, X, y):
        """Тренує модель"""
        try:
            logger.info("Початок тренування моделі...")
            
            # Розділяємо на тренувальну та тестову вибірки
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y
            )
            
            # Створюємо та тренуємо модель
            self.model = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                random_state=42,
                n_jobs=-1
            )
            
            self.model.fit(X_train, y_train)
            
            # Оцінюємо модель
            y_pred = self.model.predict(X_test)
            accuracy = accuracy_score(y_test, y_pred)
            
            self.metrics = {
                'accuracy': float(accuracy),
                'n_samples': int(X.shape[0]),
                'n_features': int(X.shape[1]),
                'training_time': datetime.now().isoformat(),
                'model_version': self.model_version
            }
            
            logger.info(f"Модель натренована! Точність: {accuracy:.4f}")
            logger.info(f"Звіт класифікації:\n{classification_report(y_test, y_pred)}")
            
        except Exception as e:
            logger.error(f"Помилка тренування: {e}")
            raise
    
    def save_model(self):
        """Зберігає модель та метрики"""
        try:
            models_dir = '/app/models'
            os.makedirs(models_dir, exist_ok=True)
            
            # Зберігаємо модель
            model_path = os.path.join(models_dir, 'model.pkl')
            joblib.dump(self.model, model_path)
            logger.info(f"Модель збережена: {model_path}")
            
            # Зберігаємо версійну копію
            versioned_path = os.path.join(models_dir, f'model_{self.model_version}.pkl')
            joblib.dump(self.model, versioned_path)
            logger.info(f"Версійна копія збережена: {versioned_path}")
            
            # Зберігаємо метрики
            metrics_path = os.path.join(models_dir, 'metrics.json')
            with open(metrics_path, 'w') as f:
                json.dump(self.metrics, f, indent=2)
            logger.info(f"Метрики збережені: {metrics_path}")
            
            # Зберігаємо інформацію про версію
            version_info = {
                'current_version': self.model_version,
                'model_path': model_path,
                'metrics': self.metrics
            }
            
            version_path = os.path.join(models_dir, 'version.json')
            with open(version_path, 'w') as f:
                json.dump(version_info, f, indent=2)
            logger.info(f"Інформація про версію збережена: {version_path}")
            
        except Exception as e:
            logger.error(f"Помилка збереження: {e}")
            raise
    
    def validate_model(self):
        """Валідує якість моделі"""
        try:
            min_accuracy = float(os.getenv('MIN_ACCURACY_THRESHOLD', '0.7'))
            
            if self.metrics['accuracy'] < min_accuracy:
                raise ValueError(f"Точність моделі {self.metrics['accuracy']:.4f} менша за поріг {min_accuracy}")
                
            logger.info(f"Модель пройшла валідацію. Точність: {self.metrics['accuracy']:.4f}")
            return True
            
        except Exception as e:
            logger.error(f"Модель не пройшла валідацію: {e}")
            raise

def main():
    """Основна функція тренування"""
    logger.info("=== Початок процесу тренування моделі ===")
    
    try:
        trainer = ModelTrainer()
        
        # Завантажуємо дані
        X, y = trainer.load_data()
        
        # Тренуємо модель
        trainer.train_model(X, y)
        
        # Валідуємо модель
        trainer.validate_model()
        
        # Зберігаємо модель
        trainer.save_model()
        
        logger.info("=== Тренування завершено успішно ===")
        logger.info(f"Нова версія моделі: {trainer.model_version}")
        logger.info(f"Точність моделі: {trainer.metrics['accuracy']:.4f}")
        
        # Повертаємо інформацію для CI/CD
        return {
            'status': 'success',
            'version': trainer.model_version,
            'metrics': trainer.metrics
        }
        
    except Exception as e:
        logger.error(f"Критична помилка: {e}")
        return {
            'status': 'failed',
            'error': str(e)
        }

if __name__ == "__main__":
    result = main()
    
    # Виводимо результат для парсингу в CI/CD
    print(f"TRAINING_RESULT={json.dumps(result)}")
    
    # Виходимо з кодом помилки якщо тренування не вдалось
    if result['status'] != 'success':
        exit(1)
