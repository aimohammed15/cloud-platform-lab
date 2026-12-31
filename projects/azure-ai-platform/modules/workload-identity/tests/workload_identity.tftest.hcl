mock_provider "azurerm" {
  mock_resource "azurerm_user_assigned_identity" {
    defaults = {
      id           = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-test"
      principal_id = "22222222-2222-2222-2222-222222222222"
    }
  }
}

variables {
  name                = "copilot"
  resource_group_name = "rg-test"
  location            = "eastus2"
  oidc_issuer_url     = "https://eastus2.oic.prod-aks.azure.com/tenant/issuer/"
  namespace           = "incident-copilot"
  service_account     = "incident-copilot"
  tags                = { owner = "test" }

  role_assignments = {
    call-models = {
      scope = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.CognitiveServices/accounts/oai-test"
      role  = "Cognitive Services OpenAI User"
    }
  }
}

run "trusts_exactly_one_service_account" {
  assert {
    condition     = azurerm_federated_identity_credential.this.subject == "system:serviceaccount:incident-copilot:incident-copilot"
    error_message = "Subject must name one namespace and one service account."
  }

  assert {
    condition     = azurerm_federated_identity_credential.this.audience == tolist(["api://AzureADTokenExchange"])
    error_message = "Entra ID rejects any other audience."
  }
}

run "rejects_broad_roles" {
  command = plan

  variables {
    role_assignments = {
      too-much = { scope = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test", role = "Contributor" }
    }
  }

  expect_failures = [var.role_assignments]
}
