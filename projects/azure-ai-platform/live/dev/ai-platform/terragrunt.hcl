include "root" {
  path = find_in_parent_folders("root.hcl")
}

terraform {
  source = "${dirname(find_in_parent_folders("root.hcl"))}/..//stacks/ai-platform"
}

# dev: single zone, free control plane, small quotas. Cheap enough to tear down nightly.
inputs = {
  unique_suffix = "d7k2"
  address_space = "10.40.0.0/20"

  aks = {
    sku_tier               = "Free"
    admin_group_object_ids = [get_env("AKS_ADMIN_GROUP_ID")]
    user_pool              = { min_count = 1, max_count = 2 }
  }

  model_deployments = {
    triage = {
      model    = "gpt-5.4-mini"
      version  = "2026-03-17"
      capacity = 30
    }
  }

  monthly_budget        = 500
  budget_start_date     = "2027-01-01T00:00:00Z"
  log_retention_in_days = 30
}
