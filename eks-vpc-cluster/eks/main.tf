data "aws_caller_identity" "current" {}

module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 20.0"

  cluster_name    = var.cluster_name
  cluster_version = var.cluster_version

  vpc_id     = var.vpc_id
  subnet_ids = var.subnet_ids

  # Cluster access settings
  cluster_endpoint_public_access  = true
  cluster_endpoint_private_access = true

  # Enable cluster creator admin permissions
  enable_cluster_creator_admin_permissions = true

  # Access entries for current user
  access_entries = {
    admin = {
      kubernetes_groups = []
      principal_arn     = data.aws_caller_identity.current.arn

      policy_associations = {
        admin = {
          policy_arn = "arn:aws:eks::aws:cluster-access-policy/AmazonEKSClusterAdminPolicy"
          access_scope = {
            type = "cluster"
          }
        }
      }
    }
  }

  # EKS Managed Node Groups
  eks_managed_node_groups = {
    cpu_nodes = {
      instance_types = ["t3.medium"]
      
      min_size     = 1
      max_size     = 2
      desired_size = 1

      labels = {
        role = "cpu"
      }
    }

    small_nodes = {
      instance_types = ["t3.small"]
      
      min_size     = 1
      max_size     = 2
      desired_size = 1

      labels = {
        role = "small"
      }
    }
  }

  tags = {
    Terraform   = "true"
    Environment = "dev"
  }
}