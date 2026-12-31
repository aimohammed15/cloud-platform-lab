resource "azurerm_container_registry" "this" {
  name                          = var.name
  resource_group_name           = var.resource_group_name
  location                      = var.location
  sku                           = "Premium" # the only tier that supports private endpoints
  admin_enabled                 = false
  anonymous_pull_enabled        = false
  public_network_access_enabled = false
  network_rule_bypass_option    = "None"
  zone_redundancy_enabled       = var.zone_redundant
  retention_policy_in_days      = 30 # untagged manifests
  tags                          = var.tags
}

module "private_endpoint" {
  source = "../private-endpoint"

  name                 = var.name
  resource_group_name  = var.resource_group_name
  location             = var.location
  subnet_id            = var.endpoints_subnet_id
  target_resource_id   = azurerm_container_registry.this.id
  subresource          = "registry"
  private_dns_zone_ids = var.private_dns_zone_ids
  tags                 = var.tags
}

resource "azurerm_monitor_diagnostic_setting" "audit" {
  name                       = "audit"
  target_resource_id         = azurerm_container_registry.this.id
  log_analytics_workspace_id = var.log_analytics_workspace_id

  enabled_log {
    category_group = "audit"
  }
}
