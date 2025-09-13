import json
from datetime import datetime

def lambda_handler(event, context):
    """
    Lambda function для валідації даних в ML пайплайні
    """
    print("Starting data validation...")
    
    # Отримуємо параметри з події
    source = event.get('source', 'unknown')
    commit = event.get('commit', 'unknown')
    
    print(f"Validation triggered from: {source}")
    print(f"Git commit: {commit}")
    
    # Симуляція валідації даних
    print("Validating data structure...")
    print("Checking data quality...")
    print("Verifying data completeness...")
    
    # Симуляція результату валідації
    validation_result = {
        'status': 'success',
        'message': 'Data validation completed successfully',
        'timestamp': datetime.now().isoformat(),
        'source': source,
        'commit': commit,
        'data_quality_score': 0.95,
        'records_validated': 10000
    }
    
    print(f"Validation completed with status: {validation_result['status']}")
    
    # Повертаємо результат для наступного кроку
    return {
        'statusCode': 200,
        'body': json.dumps(validation_result),
        'validation_result': validation_result
    }
