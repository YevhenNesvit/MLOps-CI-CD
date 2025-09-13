import json
import boto3
from datetime import datetime

def lambda_handler(event, context):
    """
    Lambda function для логування метрик ML пайплайну
    """
    print("Starting metrics logging...")
    
    # Отримуємо результати з попереднього кроку (валідації)
    validation_result = event.get('validation_result', {})
    
    print(f"Processing validation result: {validation_result}")
    
    # Симуляція логування метрик
    print("Logging training metrics...")
    print("Saving performance data...")
    print("Updating model registry...")
    
    # Створюємо метрики для логування
    metrics = {
        'pipeline_id': f"pipeline-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}",
        'validation_status': validation_result.get('status', 'unknown'),
        'data_quality_score': validation_result.get('data_quality_score', 0),
        'records_processed': validation_result.get('records_validated', 0),
        'timestamp': datetime.now().isoformat(),
        'source': validation_result.get('source', 'unknown'),
        'commit': validation_result.get('commit', 'unknown'),
        'pipeline_duration': 120,  # секунди (симуляція)
        'model_accuracy': 0.87,    # симуляція точності моделі
        'training_loss': 0.23      # симуляція втрат
    }
    
    print(f"Logged metrics: {json.dumps(metrics, indent=2)}")
    
    # Симуляція збереження в CloudWatch або іншу систему моніторингу
    try:
        # Тут можна додати реальне логування в CloudWatch Metrics
        cloudwatch = boto3.client('cloudwatch')
        
        # Приклад метрики для CloudWatch
        cloudwatch.put_metric_data(
            Namespace='MLOps/Training',
            MetricData=[
                {
                    'MetricName': 'DataQualityScore',
                    'Value': metrics['data_quality_score'],
                    'Unit': 'None',
                    'Timestamp': datetime.utcnow()
                },
                {
                    'MetricName': 'ModelAccuracy',
                    'Value': metrics['model_accuracy'],
                    'Unit': 'None',
                    'Timestamp': datetime.utcnow()
                }
            ]
        )
        print("Metrics sent to CloudWatch successfully")
    except Exception as e:
        print(f"Warning: Could not send metrics to CloudWatch: {e}")
    
    print("Metrics logging completed successfully")
    
    return {
        'statusCode': 200,
        'body': json.dumps(metrics),
        'pipeline_result': {
            'status': 'completed',
            'pipeline_id': metrics['pipeline_id'],
            'metrics': metrics,
            'message': 'ML training pipeline completed successfully'
        }
    }
