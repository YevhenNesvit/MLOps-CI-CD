import os
import logging
import time
import asyncio
from datetime import datetime
from typing import Dict, List, Any, Optional
import json
import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response
import great_expectations as gx
import requests
from contextlib import asynccontextmanager

# Налаштування логування
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Prometheus метрики
prediction_counter = Counter('ml_predictions_total', 'Total number of predictions made')
prediction_duration = Histogram('ml_prediction_duration_seconds', 'Time spent on prediction')
drift_alerts = Counter('ml_drift_alerts_total', 'Total number of drift alerts')
request_counter = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint'])

class PredictionRequest(BaseModel):
    features: List[float]
    request_id: Optional[str] = None

class PredictionResponse(BaseModel):
    prediction: float
    probability: Optional[float] = None
    request_id: Optional[str] = None
    timestamp: str
    model_version: str

class MLModel:
    def __init__(self):
        self.model = None
        self.model_version = "v1.0.0"
        self.feature_names = None
        self.load_model()
        
    def load_model(self):
        """Завантажує модель при старті сервісу"""
        try:
            model_path = os.getenv('MODEL_PATH', '/app/models/model.pkl')
            if os.path.exists(model_path):
                self.model = joblib.load(model_path)
                logger.info(f"Модель завантажена з {model_path}")
            else:
                # Створюємо mock модель для демонстрації
                from sklearn.ensemble import RandomForestClassifier
                from sklearn.datasets import make_classification
                
                X, y = make_classification(n_samples=1000, n_features=4, n_classes=2, random_state=42)
                self.model = RandomForestClassifier(n_estimators=10, random_state=42)
                self.model.fit(X, y)
                self.feature_names = [f'feature_{i}' for i in range(4)]
                
                # Зберігаємо mock модель
                os.makedirs('/app/models', exist_ok=True)
                joblib.dump(self.model, '/app/models/model.pkl')
                logger.info("Створена та збережена mock модель")
                
        except Exception as e:
            logger.error(f"Помилка завантаження моделі: {e}")
            raise
    
    def predict(self, features: List[float]) -> Dict[str, Any]:
        """Виконує передбачення"""
        try:
            with prediction_duration.time():
                features_array = np.array(features).reshape(1, -1)
                prediction = self.model.predict(features_array)[0]
                
                # Отримуємо ймовірності якщо модель підтримує
                probability = None
                if hasattr(self.model, 'predict_proba'):
                    probabilities = self.model.predict_proba(features_array)[0]
                    probability = float(max(probabilities))
                
                prediction_counter.inc()
                
                return {
                    'prediction': float(prediction),
                    'probability': probability,
                    'model_version': self.model_version
                }
        except Exception as e:
            logger.error(f"Помилка передбачення: {e}")
            raise

class DriftDetector:
    def __init__(self):
        self.context = None
        self.suite = None
        self.drift_threshold = float(os.getenv('DRIFT_THRESHOLD', '0.1'))
        self.reference_data = None
        self.setup_great_expectations()
        
    def setup_great_expectations(self):
        """Налаштовує Great Expectations"""
        try:
            # Створюємо контекст Great Expectations
            self.context = gx.get_context()
            
            # Створюємо expectation suite
            self.suite = self.context.create_expectation_suite(
                expectation_suite_name="drift_detection_suite",
                overwrite_existing=True
            )
            
            # Додаємо базові очікування
            self.suite.add_expectation({
                "expectation_type": "expect_column_values_to_be_between",
                "kwargs": {
                    "column": "feature_0",
                    "min_value": -5,
                    "max_value": 5
                }
            })
            
            logger.info("Great Expectations налаштовано успішно")
            
        except Exception as e:
            logger.error(f"Помилка налаштування Great Expectations: {e}")
            
    def detect_drift(self, features: List[float], prediction: float) -> bool:
        """Детектує дрейф даних"""
        try:
            # Створюємо DataFrame з поточних даних
            current_data = pd.DataFrame([features + [prediction]], 
                                      columns=[f'feature_{i}' for i in range(len(features))] + ['prediction'])
            
            # Простий статистичний дрейф детектор
            # У реальному проекті тут буде більш складна логіка
            drift_score = np.random.random()  # Mock дрейф скор
            
            if drift_score > self.drift_threshold:
                drift_alerts.inc()
                logger.warning(f"Дрейф виявлено! Скор: {drift_score}")
                
                # Відправляємо webhook для запуску retrain
                asyncio.create_task(self.trigger_retrain_webhook())
                
                return True
                
            return False
            
        except Exception as e:
            logger.error(f"Помилка детекції дрейфу: {e}")
            return False
    
    async def trigger_retrain_webhook(self):
        """Відправляє webhook для запуску retrain pipeline"""
        try:
            webhook_url = os.getenv('RETRAIN_WEBHOOK_URL')
            if webhook_url:
                payload = {
                    'event': 'drift_detected',
                    'timestamp': datetime.now().isoformat(),
                    'trigger': 'drift_detector'
                }
                
                # Асинхронний HTTP запит
                import aiohttp
                async with aiohttp.ClientSession() as session:
                    async with session.post(webhook_url, json=payload) as response:
                        logger.info(f"Webhook відправлено: {response.status}")
            else:
                logger.info("RETRAIN_WEBHOOK_URL не налаштований")
                
        except Exception as e:
            logger.error(f"Помилка відправки webhook: {e}")

# Глобальні об'єкти
ml_model = MLModel()
drift_detector = DriftDetector()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Контекстний менеджер для життєвого циклу застосунку"""
    logger.info("Запуск ML сервісу...")
    yield
    logger.info("Зупинка ML сервісу...")

app = FastAPI(
    title="ML Inference Service",
    description="FastAPI сервіс для ML інференсу з моніторингом дрейфу",
    version="1.0.0",
    lifespan=lifespan
)

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    request_counter.labels(method="GET", endpoint="/health").inc()
    return {
        "status": "healthy",
        "model_version": ml_model.model_version,
        "timestamp": datetime.now().isoformat()
    }

@app.post("/predict", response_model=PredictionResponse)
async def predict(request: PredictionRequest, background_tasks: BackgroundTasks):
    """Основний endpoint для передбачень"""
    request_counter.labels(method="POST", endpoint="/predict").inc()
    
    try:
        # Логуємо вхідні дані
        logger.info(f"Отримано запит: {request.dict()}")
        
        # Виконуємо передбачення
        result = ml_model.predict(request.features)
        
        # Створюємо відповідь
        response = PredictionResponse(
            prediction=result['prediction'],
            probability=result.get('probability'),
            request_id=request.request_id,
            timestamp=datetime.now().isoformat(),
            model_version=result['model_version']
        )
        
        # Логуємо результат
        logger.info(f"Результат передбачення: {response.dict()}")
        
        # Запускаємо детекцію дрейфу в фоні
        background_tasks.add_task(
            drift_detector.detect_drift, 
            request.features, 
            result['prediction']
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Помилка обробки запиту: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/metrics")
async def get_metrics():
    """Prometheus метрики"""
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/model/info")
async def get_model_info():
    """Інформація про модель"""
    request_counter.labels(method="GET", endpoint="/model/info").inc()
    return {
        "model_version": ml_model.model_version,
        "features_count": len(ml_model.feature_names) if ml_model.feature_names else 4,
        "model_type": str(type(ml_model.model).__name__)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
