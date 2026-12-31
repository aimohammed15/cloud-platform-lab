# Tests the assembled platform: that modules are wired together correctly and bad inputs are caught before Azure sees them.

mock_provider "azurerm" {
  source = "./tests/mocks"
}

variables {
  subscription_id   = "00000000-0000-0000-0000-000000000000"
  tenant_id         = "00000000-0000-0000-0000-000000000001"
  workload          = "copilot"
  environment       = "dev"
  location          = "eastus2"
  unique_suffix     = "t3st"
  owner             = "platform-team"
  cost_center       = "cc-1001"
  address_space     = "10.40.0.0/20"
  alert_email       = "oncall@example.com"
  monthly_budget    = 500
  budget_start_date = "2027-01-01T00:00:00Z"
  aks               = { admin_group_object_ids = ["00000000-0000-0000-0000-000000000002"] }

  model_deployments = {
    triage = { model = "gpt-5.4-mini", version = "2026-03-17", capacity = 30 }
  }
}

run "helm_values_match_what_the_app_needs" {
  assert {
    condition     = yamldecode(output.helm_values).llm.baseUrl == "https://oai-copilot-dev-t3st.openai.azure.com/openai/v1"
    error_message = "The app would call the wrong model endpoint."
  }

  assert {
    condition     = yamldecode(output.helm_values).llm.auth == "entra"
    error_message = "API keys are disabled on the account, so the app must use Entra ID."
  }

  assert {
    condition     = yamldecode(output.helm_values).serviceAccount.annotations["azure.workload.identity/client-id"] == "11111111-1111-1111-1111-111111111111"
    error_message = "The service account must carry the workload identity's client ID."
  }

  assert {
    condition     = yamldecode(output.helm_values).auth.keyVault.name == "kv-copilot-dev-t3st"
    error_message = "The app would look for its token in the wrong vault."
  }

  assert {
    condition     = yamldecode(output.helm_values).image.repository == "crtest.azurecr.io/incident-copilot"
    error_message = "Images must come from the platform's own registry."
  }
}

run "resources_carry_every_tag_policy_requires" {
  command = plan

  assert {
    condition     = length(setsubtract(["environment", "owner", "cost-center"], keys(azurerm_resource_group.this.tags))) == 0
    error_message = "The platform would be rejected by its own tag policy."
  }

  assert {
    condition     = length(module.governance.policy_assignment_names) == 7
    error_message = "Expected 3 tag policies and 4 network/auth guardrails."
  }
}

run "prod_must_span_zones" {
  command = plan

  variables {
    environment = "prod"
    aks         = { sku_tier = "Standard", admin_group_object_ids = ["00000000-0000-0000-0000-000000000002"] }
  }

  expect_failures = [var.zones]
}

run "prod_must_have_an_api_server_sla" {
  command = plan

  variables {
    environment = "prod"
    zones       = ["1", "2", "3"]
  }

  expect_failures = [var.aks]
}

run "prod_with_valid_settings_plans" {
  command = plan

  variables {
    environment = "prod"
    zones       = ["1", "2", "3"]
    aks         = { sku_tier = "Standard", admin_group_object_ids = ["00000000-0000-0000-0000-000000000002"] }
  }

  assert {
    condition     = azurerm_resource_group.this.name == "rg-copilot-prod"
    error_message = "Unexpected resource group name."
  }
}

run "names_that_azure_would_reject_fail_early" {
  command = plan

  variables {
    workload = "incident-copilot-platform"
  }

  expect_failures = [var.workload]
}
