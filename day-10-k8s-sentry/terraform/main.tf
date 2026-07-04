terraform {
  required_version = ">= 1.5.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.100"
    }
  }
}

provider "azurerm" {
  features {}
}

resource "azurerm_resource_group" "this" {
  name     = var.resource_group
  location = var.location
}

resource "azurerm_log_analytics_workspace" "this" {
  name                = "${var.cluster_name}-logs"
  location            = azurerm_resource_group.this.location
  resource_group_name = azurerm_resource_group.this.name
  sku                 = "PerGB2018"
  retention_in_days   = var.log_analytics_retention_days
}

resource "azurerm_kubernetes_cluster" "this" {
  name                = var.cluster_name
  location            = azurerm_resource_group.this.location
  resource_group_name = azurerm_resource_group.this.name
  dns_prefix          = "${var.cluster_name}-dns"

  default_node_pool {
    name       = "system"
    node_count = var.node_count
    vm_size    = var.node_vm_size
  }

  identity {
    type = "SystemAssigned"
  }

  oms_agent {
    log_analytics_workspace_id = azurerm_log_analytics_workspace.this.id
  }

  # K8sSentry connects here via --kubeconfig <(az aks get-credentials ...)
  # to run scan/drift/health against the real cluster instead of --demo mode.
  tags = {
    managed_by = "k8s-sentry"
    purpose    = "demo"
  }
}

resource "azurerm_monitor_action_group" "alerts" {
  name                = "${var.cluster_name}-alerts"
  resource_group_name = azurerm_resource_group.this.name
  short_name          = "k8ssentry"

  webhook_receiver {
    name        = "k8s-sentry-webhook"
    service_uri = "https://example.invalid/webhook-placeholder"
  }
}
