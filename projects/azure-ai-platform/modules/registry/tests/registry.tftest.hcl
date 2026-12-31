mock_provider "azurerm" {
  mock_resource "azurerm_container_registry" {
    defaults = { id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.ContainerRegistry/registries/crtest" }
  }
}

variables {
  name                       = "crcopilottest"
  resource_group_name        = "rg-test"
  location                   = "eastus2"
  endpoints_subnet_id        = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.Network/virtualNetworks/vnet/subnets/pe"
  private_dns_zone_ids       = ["/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.Network/privateDnsZones/privatelink.azurecr.io"]
  log_analytics_workspace_id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.OperationalInsights/workspaces/log"
  tags                       = { owner = "test" }
}

run "private_with_no_shared_credentials" {
  assert {
    condition     = azurerm_container_registry.this.public_network_access_enabled == false
    error_message = "The registry must not be reachable from the internet."
  }

  assert {
    condition     = azurerm_container_registry.this.admin_enabled == false && azurerm_container_registry.this.anonymous_pull_enabled == false
    error_message = "The admin user is a shared password. Pulls use the kubelet's managed identity."
  }
}
