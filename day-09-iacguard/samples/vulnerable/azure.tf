# INTENTIONALLY VULNERABLE - for IaCGuard demo purposes only. Do not deploy.

resource "azurerm_storage_account" "demo_sa" {
  name                            = "acmedemostorage"
  resource_group_name             = "demo-rg"
  location                        = "eastus"
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  enable_https_traffic_only       = false
  allow_nested_items_to_be_public = true
}

resource "azurerm_network_security_group" "demo_nsg" {
  name                = "demo-nsg"
  location            = "eastus"
  resource_group_name = "demo-rg"

  security_rule {
    name                       = "allow-all-inbound"
    priority                   = 100
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "*"
    source_port_range          = "*"
    destination_port_range     = "*"
    source_address_prefix      = "*"
    destination_address_prefix = "*"
  }
}
