import os
import shutil
import requests
import pandas as pd
from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, log_loss
import mlflow
import mlflow.sklearn
from prometheus_client import CollectorRegistry, Gauge, push_to_gateway
import joblib
import warnings
warnings.filterwarnings('ignore')

# Configuration
MLFLOW_TRACKING_URI = os.getenv('MLFLOW_TRACKING_URI', 'http://localhost:5000')
PUSHGATEWAY_URL = os.getenv('PUSHGATEWAY_URL', 'http://localhost:9091')
EXPERIMENT_NAME = "iris_classification_experiments"
BEST_MODEL_DIR = "best_model"

# MLflow configuration
mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)

def push_metrics_to_gateway(run_id, accuracy, loss, job_name="mlflow_experiments"):
    """Push metrics to Prometheus PushGateway"""
    try:
        registry = CollectorRegistry()
        
        # Create metrics
        accuracy_gauge = Gauge('mlflow_accuracy', 
                             'Model accuracy from MLflow experiment', 
                             ['run_id', 'model_type'], 
                             registry=registry)
        
        loss_gauge = Gauge('mlflow_loss', 
                         'Model loss from MLflow experiment', 
                         ['run_id', 'model_type'], 
                         registry=registry)
        
        # Set metric values
        accuracy_gauge.labels(run_id=run_id, model_type='classifier').set(accuracy)
        loss_gauge.labels(run_id=run_id, model_type='classifier').set(loss)
        
        # Push to gateway
        push_to_gateway(PUSHGATEWAY_URL, job=job_name, registry=registry)
        print(f"✅ Pushed metrics to PushGateway for run {run_id}")
        
    except Exception as e:
        print(f"❌ Failed to push metrics for run {run_id}: {e}")

def load_and_prepare_data():
    """Load and prepare Iris dataset"""
    print("📊 Loading Iris dataset...")
    iris = load_iris()
    X = pd.DataFrame(iris.data, columns=iris.feature_names)
    y = pd.Series(iris.target, name='target')
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    print(f"Train samples: {len(X_train)}, Test samples: {len(X_test)}")
    return X_train, X_test, y_train, y_test

def train_random_forest(X_train, X_test, y_train, y_test, params):
    """Train Random Forest model"""
    model = RandomForestClassifier(
        n_estimators=params['n_estimators'],
        max_depth=params['max_depth'],
        random_state=42
    )
    
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    y_pred_proba = model.predict_proba(X_test)
    
    accuracy = accuracy_score(y_test, y_pred)
    loss = log_loss(y_test, y_pred_proba)
    
    return model, accuracy, loss

def train_logistic_regression(X_train, X_test, y_train, y_test, params):
    """Train Logistic Regression model"""
    model = LogisticRegression(
        C=params['C'],
        max_iter=params['max_iter'],
        random_state=42
    )
    
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    y_pred_proba = model.predict_proba(X_test)
    
    accuracy = accuracy_score(y_test, y_pred)
    loss = log_loss(y_test, y_pred_proba)
    
    return model, accuracy, loss

def run_experiments():
    """Run ML experiments with different parameters"""
    print("🚀 Starting ML experiments...")
    
    # Load data
    X_train, X_test, y_train, y_test = load_and_prepare_data()
    
    # Create or get experiment
    try:
        experiment_id = mlflow.create_experiment(EXPERIMENT_NAME)
    except mlflow.exceptions.MlflowException:
        experiment = mlflow.get_experiment_by_name(EXPERIMENT_NAME)
        experiment_id = experiment.experiment_id
    
    print(f"📋 Using experiment: {EXPERIMENT_NAME} (ID: {experiment_id})")
    
    best_run = None
    best_accuracy = 0
    
    # Experiment configurations
    experiments = [
        # Random Forest experiments
        {
            'model_type': 'RandomForest',
            'params': {'n_estimators': 50, 'max_depth': 3},
            'trainer': train_random_forest
        },
        {
            'model_type': 'RandomForest',
            'params': {'n_estimators': 100, 'max_depth': 5},
            'trainer': train_random_forest
        },
        {
            'model_type': 'RandomForest',
            'params': {'n_estimators': 200, 'max_depth': 10},
            'trainer': train_random_forest
        },
        # Logistic Regression experiments
        {
            'model_type': 'LogisticRegression',
            'params': {'C': 0.1, 'max_iter': 1000},
            'trainer': train_logistic_regression
        },
        {
            'model_type': 'LogisticRegression',
            'params': {'C': 1.0, 'max_iter': 1000},
            'trainer': train_logistic_regression
        },
        {
            'model_type': 'LogisticRegression',
            'params': {'C': 10.0, 'max_iter': 1000},
            'trainer': train_logistic_regression
        },
    ]
    
    for i, exp_config in enumerate(experiments, 1):
        print(f"\n🔄 Running experiment {i}/{len(experiments)}: {exp_config['model_type']}")
        
        with mlflow.start_run(experiment_id=experiment_id):
            # Train model
            model, accuracy, loss = exp_config['trainer'](
                X_train, X_test, y_train, y_test, exp_config['params']
            )
            
            # Log parameters
            mlflow.log_params(exp_config['params'])
            mlflow.log_param('model_type', exp_config['model_type'])
            
            # Log metrics
            mlflow.log_metrics({
                'accuracy': accuracy,
                'loss': loss,
                'train_samples': len(X_train),
                'test_samples': len(X_test)
            })
            
            # Log model
            mlflow.sklearn.log_model(
                model, 
                "model",
                registered_model_name=f"{exp_config['model_type']}_iris_classifier"
            )
            
            # Get current run info
            current_run = mlflow.active_run()
            run_id = current_run.info.run_id
            
            print(f"📊 Run {run_id[:8]}: Accuracy={accuracy:.4f}, Loss={loss:.4f}")
            
            # Push metrics to PushGateway
            push_metrics_to_gateway(run_id, accuracy, loss)
            
            # Track best model
            if accuracy > best_accuracy:
                best_accuracy = accuracy
                best_run = {
                    'run_id': run_id,
                    'accuracy': accuracy,
                    'loss': loss,
                    'model': model,
                    'model_type': exp_config['model_type'],
                    'params': exp_config['params']
                }
    
    return best_run

def save_best_model(best_run):
    """Save the best model to local directory"""
    if best_run is None:
        print("❌ No best model found")
        return
    
    print(f"\n🏆 Best model: Run {best_run['run_id'][:8]} with accuracy {best_run['accuracy']:.4f}")
    
    # Create best_model directory
    if os.path.exists(BEST_MODEL_DIR):
        shutil.rmtree(BEST_MODEL_DIR)
    os.makedirs(BEST_MODEL_DIR)
    
    # Save model
    model_path = os.path.join(BEST_MODEL_DIR, "model.pkl")
    joblib.dump(best_run['model'], model_path)
    
    # Save model info
    info_path = os.path.join(BEST_MODEL_DIR, "model_info.txt")
    with open(info_path, 'w') as f:
        f.write(f"Best Model Information\n")
        f.write(f"=====================\n")
        f.write(f"Run ID: {best_run['run_id']}\n")
        f.write(f"Model Type: {best_run['model_type']}\n")
        f.write(f"Accuracy: {best_run['accuracy']:.4f}\n")
        f.write(f"Loss: {best_run['loss']:.4f}\n")
        f.write(f"Parameters: {best_run['params']}\n")
        f.write(f"MLflow Tracking URI: {MLFLOW_TRACKING_URI}\n")
    
    print(f"💾 Best model saved to {BEST_MODEL_DIR}/")
    
    # Download model from MLflow as well
    try:
        mlflow_model_path = f"runs:/{best_run['run_id']}/model"
        mlflow_local_path = os.path.join(BEST_MODEL_DIR, "mlflow_model")
        mlflow.sklearn.load_model(mlflow_model_path)
        print("✅ Verified model can be loaded from MLflow")
    except Exception as e:
        print(f"⚠️  Could not verify MLflow model loading: {e}")

def main():
    """Main execution function"""
    print("🎯 MLflow Experiments with PushGateway Integration")
    print("=" * 60)
    print(f"MLflow Tracking URI: {MLFLOW_TRACKING_URI}")
    print(f"PushGateway URL: {PUSHGATEWAY_URL}")
    print()
    
    try:
        # Test connections
        print("🔗 Testing connections...")
        
        # Test MLflow connection
        try:
            mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
            mlflow.search_experiments()
            print("✅ MLflow connection successful")
        except Exception as e:
            print(f"❌ MLflow connection failed: {e}")
            print("Make sure MLflow server is running and accessible")
            return
        
        # Test PushGateway connection
        try:
            response = requests.get(f"{PUSHGATEWAY_URL}/metrics", timeout=5)
            if response.status_code == 200:
                print("✅ PushGateway connection successful")
            else:
                print(f"⚠️  PushGateway returned status {response.status_code}")
        except Exception as e:
            print(f"⚠️  PushGateway connection warning: {e}")
            print("Metrics will still be logged to MLflow")
        
        print()
        
        # Run experiments
        best_run = run_experiments()
        
        # Save best model
        save_best_model(best_run)
        
        print("\n🎉 Experiments completed successfully!")
        print(f"🔍 View results in MLflow UI: {MLFLOW_TRACKING_URI}")
        print(f"📊 View metrics in PushGateway: {PUSHGATEWAY_URL}")
        
    except KeyboardInterrupt:
        print("\n⚠️  Experiments interrupted by user")
    except Exception as e:
        print(f"\n❌ Error during experiments: {e}")
        raise

if __name__ == "__main__":
    main()
