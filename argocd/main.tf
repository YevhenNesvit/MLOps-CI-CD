resource "kubernetes_namespace" "infra_tools" {
  metadata {
    name = "infra-tools"
  }
}

# Add ArgoCD Helm repository
resource "helm_release" "argocd" {
  name       = "argocd"
  repository = "https://argoproj.github.io/argo-helm"
  chart      = "argo-cd"
  namespace  = kubernetes_namespace.infra_tools.metadata[0].name
  version    = "5.51.6"

  values = [
    file("${path.module}/values/argocd-values.yaml")
  ]

  depends_on = [kubernetes_namespace.infra_tools]

  timeout = 600
}

# Create ArgoCD admin password secret (optional)
resource "kubernetes_secret" "argocd_initial_admin_secret" {
  metadata {
    name      = "argocd-initial-admin-secret"
    namespace = kubernetes_namespace.infra_tools.metadata[0].name
  }

  data = {
    password = bcrypt(var.argocd_admin_password)
  }

  type = "Opaque"

  depends_on = [kubernetes_namespace.infra_tools]
}

# Output ArgoCD server service for port-forward
data "kubernetes_service" "argocd_server" {
  metadata {
    name      = "argocd-server"
    namespace = kubernetes_namespace.infra_tools.metadata[0].name
  }

  depends_on = [helm_release.argocd]
}