include "root" {
  path = find_in_parent_folders("root.hcl")
}

terraform {
  source = "${dirname(find_in_parent_folders("root.hcl"))}/..//stacks/ai-platform"
}

# prod: three zones, API server SLA, data kept in the US, longer log retention.
inputs = {
  unique_suffix = "p4m9"
  address_space = "10.50.0.0/20"
  zones         = ["1", "2", "3"]

  aks = {
    sku_tier               = "Standard"
    admin_group_object_ids = [get_env("AKS_ADMIN_GROUP_ID")]
    system_pool            = { min_count = 3, max_count = 6 }
    user_pool              = { min_count = 3, max_count = 12 }
  }

  model_deployments = {
    triage = {
      model    = "gpt-5.4-mini"
      version  = "2026-03-17"
      sku      = "DataZoneStandard"
      capacity = 150
    }
  }

  monthly_budget        = 4000
  budget_start_date     = "2027-01-01T00:00:00Z"
  log_retention_in_days = 90
}
