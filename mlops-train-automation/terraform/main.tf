terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.region
}

# IAM Role для Lambda функцій
resource "aws_iam_role" "lambda_role" {
  name = "${var.project_name}-lambda-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })

  tags = var.tags
}

# IAM Policy для Lambda функцій
resource "aws_iam_role_policy" "lambda_policy" {
  name = "${var.project_name}-lambda-policy"
  role = aws_iam_role.lambda_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:*:*:*"
      },
      {
        Effect = "Allow"
        Action = [
          "cloudwatch:PutMetricData"
        ]
        Resource = "*"
      }
    ]
  })
}

# Attach basic execution role
resource "aws_iam_role_policy_attachment" "lambda_basic" {
  role       = aws_iam_role.lambda_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# CloudWatch Log Group для validate Lambda
resource "aws_cloudwatch_log_group" "validate_logs" {
  name              = "/aws/lambda/${var.project_name}-validate"
  retention_in_days = 14
  tags              = var.tags
}

# CloudWatch Log Group для log_metrics Lambda
resource "aws_cloudwatch_log_group" "log_metrics_logs" {
  name              = "/aws/lambda/${var.project_name}-log-metrics"
  retention_in_days = 14
  tags              = var.tags
}

# Lambda function: Validate
resource "aws_lambda_function" "validate" {
  filename         = "./lambda/validate.zip"
  function_name    = "${var.project_name}-validate"
  role            = aws_iam_role.lambda_role.arn
  handler         = "validate.lambda_handler"
  runtime         = "python3.9"
  timeout         = var.lambda_timeout
  memory_size     = var.lambda_memory

  source_code_hash = filebase64sha256("./lambda/validate.zip")

  depends_on = [
    aws_iam_role_policy_attachment.lambda_basic,
    aws_cloudwatch_log_group.validate_logs,
  ]

  tags = var.tags
}

# Lambda function: Log Metrics
resource "aws_lambda_function" "log_metrics" {
  filename         = "./lambda/log_metrics.zip"
  function_name    = "${var.project_name}-log-metrics"
  role            = aws_iam_role.lambda_role.arn
  handler         = "log_metrics.lambda_handler"
  runtime         = "python3.9"
  timeout         = var.lambda_timeout
  memory_size     = var.lambda_memory

  source_code_hash = filebase64sha256("./lambda/log_metrics.zip")

  depends_on = [
    aws_iam_role_policy_attachment.lambda_basic,
    aws_cloudwatch_log_group.log_metrics_logs,
  ]

  tags = var.tags
}

# IAM Role для Step Functions
resource "aws_iam_role" "step_function_role" {
  name = "${var.project_name}-step-function-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "states.amazonaws.com"
        }
      }
    ]
  })

  tags = var.tags
}

# IAM Policy для Step Functions
resource "aws_iam_role_policy" "step_function_policy" {
  name = "${var.project_name}-step-function-policy"
  role = aws_iam_role.step_function_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "lambda:InvokeFunction"
        ]
        Resource = [
          aws_lambda_function.validate.arn,
          aws_lambda_function.log_metrics.arn
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents",
          "logs:CreateLogDelivery",
          "logs:GetLogDelivery",
          "logs:UpdateLogDelivery",
          "logs:DeleteLogDelivery",
          "logs:ListLogDeliveries",
          "logs:PutResourcePolicy",
          "logs:DescribeResourcePolicies",
          "logs:DescribeLogGroups"
        ]
        Resource = "*"
      }
    ]
  })
}

# CloudWatch Log Group для Step Functions
resource "aws_cloudwatch_log_group" "step_function_logs" {
  name              = "/aws/stepfunctions/${var.project_name}-training-pipeline"
  retention_in_days = 14
  tags              = var.tags
}

# Step Function State Machine
resource "aws_sfn_state_machine" "training_pipeline" {
  name     = "${var.project_name}-training-pipeline"
  role_arn = aws_iam_role.step_function_role.arn

  definition = jsonencode({
    Comment = "ML Training Pipeline with Validation and Logging"
    StartAt = "ValidateData"
    States = {
      ValidateData = {
        Type     = "Task"
        Resource = aws_lambda_function.validate.arn
        Next     = "LogMetrics"
        Retry = [
          {
            ErrorEquals   = ["Lambda.ServiceException", "Lambda.AWSLambdaException", "Lambda.SdkClientException"]
            IntervalSeconds = 2
            MaxAttempts     = 3
            BackoffRate     = 2.0
          }
        ]
        Catch = [
          {
            ErrorEquals = ["States.TaskFailed"]
            Next        = "HandleError"
            ResultPath  = "$.error"
          }
        ]
      }
      LogMetrics = {
        Type     = "Task"
        Resource = aws_lambda_function.log_metrics.arn
        End      = true
        Retry = [
          {
            ErrorEquals   = ["Lambda.ServiceException", "Lambda.AWSLambdaException", "Lambda.SdkClientException"]
            IntervalSeconds = 2
            MaxAttempts     = 3
            BackoffRate     = 2.0
          }
        ]
        Catch = [
          {
            ErrorEquals = ["States.TaskFailed"]
            Next        = "HandleError"
            ResultPath  = "$.error"
          }
        ]
      }
      HandleError = {
        Type = "Pass"
        Parameters = {
          "error_message" = "Pipeline failed"
          "error_details" = "$.error"
        }
        End = true
      }
    }
  })

  logging_configuration {
    log_destination        = "${aws_cloudwatch_log_group.step_function_logs.arn}:*"
    include_execution_data = true
    level                  = "ALL"
  }

  tags = var.tags
}

# Outputs
output "step_function_arn" {
  description = "ARN of the Step Function state machine"
  value       = aws_sfn_state_machine.training_pipeline.arn
}

output "lambda_validate_arn" {
  description = "ARN of the validate Lambda function"
  value       = aws_lambda_function.validate.arn
}

output "lambda_log_metrics_arn" {
  description = "ARN of the log metrics Lambda function"
  value       = aws_lambda_function.log_metrics.arn
}

output "step_function_name" {
  description = "Name of the Step Function state machine"
  value       = aws_sfn_state_machine.training_pipeline.name
}