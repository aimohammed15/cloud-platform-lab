mock_provider "azurerm" {}

variables {
  name              = "copilot-test"
  resource_group_id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test"
  required_tags     = ["owner", "cost-center"]
  monthly_budget    = 500
  budget_start_date = "2027-01-01T00:00:00Z"
  action_group_id   = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.Insights/actionGroups/oncall"
}

run "every_required_tag_is_enforced" {
  assert {
    condition = toset([
      for a in azurerm_resource_group_policy_assignment.require_tag : jsondecode(a.parameters).tagName.value
    ]) == toset(["owner", "cost-center"])
    error_message = "Each required tag needs its own policy assignment."
  }

  assert {
    condition     = alltrue([for a in azurerm_resource_group_policy_assignment.require_tag : a.enforce])
    error_message = "Tag policy must block, not just report, by default."
  }
}

run "guardrails_deny" {
  assert {
    condition     = alltrue([for a in azurerm_resource_group_policy_assignment.guardrail : jsondecode(a.parameters).effect.value == "Deny"])
    error_message = "These built-ins default to Audit. They must be set to Deny."
  }
}

run "budget_warns_before_the_money_is_spent" {
  assert {
    condition     = anytrue([for n in azurerm_consumption_budget_resource_group.monthly.notification : n.threshold_type == "Forecasted"])
    error_message = "A budget with only 'actual' alerts tells you after it's too late."
  }
}

run "rejects_a_mid_month_start" {
  command = plan

  variables {
    budget_start_date = "2027-01-15T00:00:00Z"
  }

  expect_failures = [var.budget_start_date]
}
