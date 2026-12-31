locals {
  policy_prefix = "/providers/Microsoft.Authorization/policyDefinitions"

  # Built-in definitions, so there is no custom policy code to maintain.
  require_tag = "${local.policy_prefix}/871b6d14-10aa-478d-b590-94f262ecfa99"

  guardrails = {
    "ai-no-api-keys" = {
      id   = "${local.policy_prefix}/71ef260a-8f18-47b7-abcb-62d0673d94dc"
      name = "Azure AI services must disable API key access"
    }
    "ai-no-public" = {
      id   = "${local.policy_prefix}/037eea7a-bd0a-46c5-9a66-03aea78705d3"
      name = "Azure AI services must restrict network access"
    }
    "kv-no-public" = {
      id   = "${local.policy_prefix}/405c5871-3e91-4644-8a63-58e19d68ff5b"
      name = "Key Vault must disable public network access"
    }
    "acr-no-public" = {
      id   = "${local.policy_prefix}/0fdf0491-d080-4575-b627-ad0e843cba0f"
      name = "Container registries must disable public network access"
    }
  }
}

resource "azurerm_resource_group_policy_assignment" "require_tag" {
  for_each = var.required_tags

  name                 = "require-tag-${each.value}"
  display_name         = "Require the '${each.value}' tag"
  resource_group_id    = var.resource_group_id
  policy_definition_id = local.require_tag
  enforce              = var.enforce
  parameters           = jsonencode({ tagName = { value = each.value } })

  non_compliance_message {
    content = "Add a '${each.value}' tag. Untagged spend can't be charged back to a team."
  }
}

# These stop someone re-opening in the portal what Terraform closed.
resource "azurerm_resource_group_policy_assignment" "guardrail" {
  for_each = local.guardrails

  name                 = each.key
  display_name         = each.value.name
  resource_group_id    = var.resource_group_id
  policy_definition_id = each.value.id
  enforce              = var.enforce
  parameters           = jsonencode({ effect = { value = "Deny" } })
}

resource "azurerm_consumption_budget_resource_group" "monthly" {
  name              = "budget-${var.name}"
  resource_group_id = var.resource_group_id
  amount            = var.monthly_budget
  time_grain        = "Monthly"

  time_period {
    start_date = var.budget_start_date
  }

  # Forecast alerts arrive while there is still time to act.
  notification {
    operator       = "GreaterThan"
    threshold      = 100
    threshold_type = "Forecasted"
    contact_groups = [var.action_group_id]
  }

  notification {
    operator       = "GreaterThan"
    threshold      = 80
    threshold_type = "Actual"
    contact_groups = [var.action_group_id]
  }
}
