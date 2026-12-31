mock_provider "azurerm" {
  mock_resource "azurerm_key_vault" {
    defaults = { id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.KeyVault/vaults/kv-test" }
  }
}

variables {
  name                       = "kv-copilot-test"
  resource_group_name        = "rg-test"
  location                   = "eastus2"
  tenant_id                  = "00000000-0000-0000-0000-000000000001"
  endpoints_subnet_id        = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.Network/virtualNetworks/vnet/subnets/pe"
  private_dns_zone_ids       = ["/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.Network/privateDnsZones/privatelink.vaultcore.azure.net"]
  log_analytics_workspace_id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.OperationalInsights/workspaces/log"
  tags                       = { owner = "test" }
}

run "private_rbac_only_and_recoverable" {
  assert {
    condition     = azurerm_key_vault.this.public_network_access_enabled == false && azurerm_key_vault.this.network_acls[0].default_action == "Deny"
    error_message = "The vault must not be reachable from the internet."
  }

  assert {
    condition     = azurerm_key_vault.this.rbac_authorization_enabled
    error_message = "Access policies can't be scoped or audited like RBAC."
  }

  assert {
    condition     = azurerm_key_vault.this.purge_protection_enabled
    error_message = "Without purge protection, a deleted vault can be destroyed for good."
  }
}

run "rejects_names_azure_would_reject" {
  command = plan

  variables {
    name = "this-name-is-far-too-long-for-a-vault"
  }

  expect_failures = [var.name]
}
