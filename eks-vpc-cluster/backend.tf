terraform {
  backend "s3" {
    bucket = "nesvit-terraform-state-bucket"
    key    = "eks-cluster/terraform.tfstate"
    region = "us-east-1"
    
    dynamodb_table = "terraform-state-lock"
  }
}