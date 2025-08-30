# Terraform Backend Configuration
# Uncomment and configure S3 backend for production use

# terraform {
#   backend "s3" {
#     bucket         = "your-terraform-state-bucket"
#     key            = "argocd/terraform.tfstate"
#     region         = "us-east-1"
#     encrypt        = true
#     dynamodb_table = "terraform-locks"
#   }
# }

# For development, use local backend (default)
# State will be stored in terraform.tfstate file