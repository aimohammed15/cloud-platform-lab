# Shared by every environment: where state lives and which inputs are common.
# State access uses Entra ID, so there are no storage account keys to manage.

locals {
  env = read_terragrunt_config(find_in_parent_folders("env.hcl")).locals
}

remote_state {
  backend = "azurerm"
  config = {
    subscription_id      = get_env("ARM_SUBSCRIPTION_ID")
    resource_group_name  = get_env("TF_STATE_RESOURCE_GROUP", "rg-tfstate")
    storage_account_name = get_env("TF_STATE_STORAGE_ACCOUNT")
    container_name       = "tfstate"
    key                  = "${path_relative_to_include()}/terraform.tfstate"
    use_azuread_auth     = true
  }
}

inputs = {
  subscription_id = get_env("ARM_SUBSCRIPTION_ID")
  tenant_id       = get_env("ARM_TENANT_ID")
  environment     = local.env.environment
  location        = local.env.location
  workload        = "copilot"
  owner           = "platform-team"
  cost_center     = "cc-1001"
  alert_email     = get_env("ALERT_EMAIL", "oncall@example.com")
}
