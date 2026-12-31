mock_provider "azurerm" {
  mock_resource "azurerm_cognitive_account" {
    defaults = { id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.CognitiveServices/accounts/oai-test" }
  }
}

variables {
  name                       = "oai-copilot-test"
  resource_group_name        = "rg-test"
  location                   = "eastus2"
  endpoints_subnet_id        = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.Network/virtualNetworks/vnet/subnets/pe"
  private_dns_zone_ids       = ["/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.Network/privateDnsZones/privatelink.openai.azure.com"]
  log_analytics_workspace_id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.OperationalInsights/workspaces/log"
  tags                       = { owner = "test" }

  deployments = {
    triage = { model = "gpt-5.4-mini", version = "2026-03-17", capacity = 30 }
  }
}

run "keyless_and_private" {
  assert {
    condition     = azurerm_cognitive_account.this.local_auth_enabled == false
    error_message = "API keys must be disabled. Callers use Entra ID."
  }

  assert {
    condition     = azurerm_cognitive_account.this.public_network_access_enabled == false
    error_message = "The model endpoint must not be public."
  }
}

run "model_versions_are_pinned" {
  assert {
    condition     = alltrue([for d in azurerm_cognitive_deployment.this : d.version_upgrade_option == "NoAutoUpgrade"])
    error_message = "A silent model upgrade can change behaviour. Upgrades must go through the eval gate."
  }
}

run "endpoint_url_is_what_the_app_expects" {
  assert {
    condition     = output.base_url == "https://oai-copilot-test.openai.azure.com/openai/v1"
    error_message = "Unexpected base URL: ${output.base_url}"
  }
}

run "rejects_an_account_with_no_models" {
  command = plan

  variables {
    deployments = {}
  }

  expect_failures = [var.deployments]
}
