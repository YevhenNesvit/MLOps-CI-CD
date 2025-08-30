variable "cluster_name" {
  description = "EKS cluster name (можна передати через TF_VAR_cluster_name)"
  type        = string
  default     = "my-eks-cluster"
}

variable "aws_region" {
  description = "AWS region (можна передати через TF_VAR_aws_region)"
  type        = string
  default     = "us-east-1"
}