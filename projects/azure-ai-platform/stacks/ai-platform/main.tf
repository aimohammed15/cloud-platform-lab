locals {
  name = "${var.workload}-${var.environment}"

  tags = {
    environment = var.environment
    workload    = var.workload
    owner       = var.owner
    cost-center = var.cost_center
    managed-by  = "terraform"
  }

  # cost-guard (projects/cost-guard) reports on the same tags that policy enforces here.
  required_tags = ["environment", "owner", "cost-center"]

  private_dns_zones = {
    vault             = "privatelink.vaultcore.azure.net"
    registry          = "privatelink.azurecr.io"
    openai            = "privatelink.openai.azure.com"
    cognitiveservices = "privatelink.cognitiveservices.azure.com"
  }

  copilot = {
    namespace       = "incident-copilot"
    service_account = "incident-copilot"
  }
}

resource "azurerm_resource_group" "this" {
  name     = "rg-${local.name}"
  location = var.location
  tags     = local.tags
}

module "network" {
  source = "../../modules/network"

  name                = local.name
  resource_group_name = azurerm_resource_group.this.name
  location            = var.location
  address_space       = var.address_space
  private_dns_zones   = local.private_dns_zones
  egress_zones        = slice(var.zones, 0, min(1, length(var.zones)))
  tags                = local.tags
}

module "observability" {
  source = "../../modules/observability"

  name                = local.name
  resource_group_name = azurerm_resource_group.this.name
  location            = var.location
  retention_in_days   = var.log_retention_in_days
  alert_email         = var.alert_email
  tags                = local.tags
}

module "key_vault" {
  source = "../../modules/key-vault"

  name                       = "kv-${local.name}-${var.unique_suffix}"
  resource_group_name        = azurerm_resource_group.this.name
  location                   = var.location
  tenant_id                  = var.tenant_id
  endpoints_subnet_id        = module.network.endpoints_subnet_id
  private_dns_zone_ids       = [module.network.private_dns_zone_ids["vault"]]
  log_analytics_workspace_id = module.observability.workspace_id
  tags                       = local.tags
}

module "registry" {
  source = "../../modules/registry"

  name                       = "cr${var.workload}${var.environment}${var.unique_suffix}"
  resource_group_name        = azurerm_resource_group.this.name
  location                   = var.location
  endpoints_subnet_id        = module.network.endpoints_subnet_id
  private_dns_zone_ids       = [module.network.private_dns_zone_ids["registry"]]
  log_analytics_workspace_id = module.observability.workspace_id
  zone_redundant             = length(var.zones) >= 3
  tags                       = local.tags
}

module "openai" {
  source = "../../modules/openai"

  name                = "oai-${local.name}-${var.unique_suffix}"
  resource_group_name = azurerm_resource_group.this.name
  location            = var.location
  deployments         = var.model_deployments
  endpoints_subnet_id = module.network.endpoints_subnet_id
  private_dns_zone_ids = [
    module.network.private_dns_zone_ids["openai"],
    module.network.private_dns_zone_ids["cognitiveservices"],
  ]
  log_analytics_workspace_id = module.observability.workspace_id
  tags                       = local.tags
}

module "aks" {
  source = "../../modules/aks"

  name                       = local.name
  resource_group_name        = azurerm_resource_group.this.name
  location                   = var.location
  kubernetes_version         = var.aks.kubernetes_version
  sku_tier                   = var.aks.sku_tier
  admin_group_object_ids     = var.aks.admin_group_object_ids
  tenant_id                  = var.tenant_id
  nodes_subnet_id            = module.network.nodes_subnet_id
  registry_id                = module.registry.id
  log_analytics_workspace_id = module.observability.workspace_id
  zones                      = var.zones
  system_pool                = var.aks.system_pool
  user_pool                  = var.aks.user_pool
  tags                       = local.tags
}

module "copilot_identity" {
  source = "../../modules/workload-identity"

  name                = "${local.name}-copilot"
  resource_group_name = azurerm_resource_group.this.name
  location            = var.location
  oidc_issuer_url     = module.aks.oidc_issuer_url
  namespace           = local.copilot.namespace
  service_account     = local.copilot.service_account
  tags                = local.tags

  role_assignments = {
    call-models = {
      scope = module.openai.id
      role  = "Cognitive Services OpenAI User" # inference only: can't create, change or delete deployments
    }
    read-secrets = {
      scope = module.key_vault.id
      role  = "Key Vault Secrets User"
    }
  }
}

module "governance" {
  source = "../../modules/governance"

  name              = local.name
  resource_group_id = azurerm_resource_group.this.id
  required_tags     = local.required_tags
  monthly_budget    = var.monthly_budget
  budget_start_date = var.budget_start_date
  action_group_id   = module.observability.action_group_id
}
