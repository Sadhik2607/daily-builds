resource "azurerm_role_definition" "env_role" {
  count       = var.owner_principal_id == null ? 0 : 1
  name        = "CloudEnv-${local.name_prefix}-Operator"
  scope       = azurerm_resource_group.env.id
  description = "Environment-scoped VM lifecycle access, no role admin or storage keys."

  permissions {
    actions = [
      "Microsoft.Compute/virtualMachines/read",
      "Microsoft.Compute/virtualMachines/start/action",
      "Microsoft.Compute/virtualMachines/deallocate/action",
      "Microsoft.Storage/storageAccounts/read",
      "Microsoft.Resources/subscriptions/resourceGroups/read",
    ]
  }

  assignable_scopes = [azurerm_resource_group.env.id]
}

resource "azurerm_role_assignment" "env_owner_assignment" {
  count              = var.owner_principal_id == null ? 0 : 1
  scope              = azurerm_resource_group.env.id
  role_definition_id = azurerm_role_definition.env_role[0].role_definition_resource_id
  principal_id       = var.owner_principal_id
}
