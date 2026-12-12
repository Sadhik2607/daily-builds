terraform {
  required_version = ">= 1.11.0, < 2.0.0"

  backend "azurerm" {}

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.100"
    }
  }
}

provider "azurerm" {
  subscription_id            = var.subscription_id
  skip_provider_registration = true
  features {}
}

locals {
  name_prefix = "${var.environment}-${var.environment_id}"

  common_tags = merge(var.tags, {
    Environment = var.environment
    Owner       = var.owner
    Project     = var.project
    CloudEnvId  = var.environment_id
    ManagedBy   = "cloudenv-provisioner"
    Cloud       = "azure"
  })
}

resource "azurerm_resource_group" "env" {
  name     = "rg-${local.name_prefix}"
  location = var.location
  tags     = local.common_tags
}
