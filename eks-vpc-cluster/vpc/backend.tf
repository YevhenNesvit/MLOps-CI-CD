terraform {
  backend "s3" {
    bucket = "nesvit-terraform-state-bucket"
    key    = "eks-cluster/vpc/terraform.tfstate"
    region = "us-east-1"
  }
}