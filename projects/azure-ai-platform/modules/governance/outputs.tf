output "policy_assignment_names" {
  value = concat(
    [for a in azurerm_resource_group_policy_assignment.require_tag : a.name],
    [for a in azurerm_resource_group_policy_assignment.guardrail : a.name],
  )
}
