terraform {
  required_version = ">= 1.11.0, < 2.0.0"

  backend "s3" {}

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region              = var.region
  allowed_account_ids = [var.account_id]
}

locals {
  name_prefix = "${var.environment}-${var.environment_id}"

  common_tags = merge(var.tags, {
    Environment = var.environment
    Owner       = var.owner
    Project     = var.project
    CloudEnvId  = var.environment_id
    ManagedBy   = "cloudenv-provisioner"
    Cloud       = "aws"
  })
}
