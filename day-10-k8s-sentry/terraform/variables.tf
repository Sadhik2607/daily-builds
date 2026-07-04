variable "resource_group" {
  description = "Azure resource group name for the AKS cluster"
  type        = string
  default     = "rg-k8s-sentry-dev"
}

variable "location" {
  description = "Azure region"
  type        = string
  default     = "eastus"
}

variable "cluster_name" {
  description = "AKS cluster name"
  type        = string
  default     = "k8s-sentry-demo"
}

variable "node_count" {
  description = "Default node pool size"
  type        = number
  default     = 3
}

variable "node_vm_size" {
  description = "VM size for the default node pool"
  type        = string
  default     = "Standard_D4s_v5"
}

variable "log_analytics_retention_days" {
  description = "Retention (days) for the Log Analytics workspace backing Container Insights"
  type        = number
  default     = 30
}
