output "cluster_name" {
  value = azurerm_kubernetes_cluster.this.name
}

output "kube_config_command" {
  description = "Run this to fetch credentials, then point k8s-sentry at the resulting kubeconfig"
  value       = "az aks get-credentials --resource-group ${azurerm_resource_group.this.name} --name ${azurerm_kubernetes_cluster.this.name}"
}

output "log_analytics_workspace_id" {
  value = azurerm_log_analytics_workspace.this.id
}
