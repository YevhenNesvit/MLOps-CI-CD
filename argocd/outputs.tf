output "argocd_server_service" {
  description = "ArgoCD server service name"
  value       = data.kubernetes_service.argocd_server.metadata[0].name
}

output "argocd_namespace" {
  description = "ArgoCD namespace"
  value       = kubernetes_namespace.infra_tools.metadata[0].name
}

output "argocd_port_forward_command" {
  description = "Command to port-forward ArgoCD UI"
  value       = "kubectl port-forward svc/${data.kubernetes_service.argocd_server.metadata[0].name} -n ${kubernetes_namespace.infra_tools.metadata[0].name} 8080:443"
}

output "argocd_admin_password" {
  description = "ArgoCD admin password"
  value       = var.argocd_admin_password
  sensitive   = true
}