mock_provider "azurerm" {
  mock_resource "azurerm_user_assigned_identity" {
    defaults = {
      id           = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id-test"
      client_id    = "11111111-1111-1111-1111-111111111111"
      principal_id = "22222222-2222-2222-2222-222222222222"
    }
  }

  mock_resource "azurerm_kubernetes_cluster" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.ContainerService/managedClusters/aks-test"
    }
  }
}

variables {
  name                       = "copilot-test"
  resource_group_name        = "rg-test"
  location                   = "eastus2"
  tenant_id                  = "00000000-0000-0000-0000-000000000001"
  admin_group_object_ids     = ["00000000-0000-0000-0000-000000000002"]
  nodes_subnet_id            = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.Network/virtualNetworks/vnet/subnets/nodes"
  registry_id                = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.ContainerRegistry/registries/crtest"
  log_analytics_workspace_id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-test/providers/Microsoft.OperationalInsights/workspaces/log"
  tags                       = { owner = "test" }
}

run "private_with_no_local_accounts" {
  assert {
    condition     = azurerm_kubernetes_cluster.this.private_cluster_enabled && !azurerm_kubernetes_cluster.this.private_cluster_public_fqdn_enabled
    error_message = "The API server must not be publicly reachable or resolvable."
  }

  assert {
    condition     = azurerm_kubernetes_cluster.this.local_account_disabled
    error_message = "Local accounts bypass Entra ID and conditional access."
  }
}

run "workloads_can_federate" {
  assert {
    condition     = azurerm_kubernetes_cluster.this.oidc_issuer_enabled && azurerm_kubernetes_cluster.this.workload_identity_enabled
    error_message = "Workload identity needs both the OIDC issuer and the webhook."
  }
}

run "roles_are_narrow" {
  assert {
    condition     = azurerm_role_assignment.control_plane_network.scope == var.nodes_subnet_id
    error_message = "The control plane only needs the node subnet, not the whole VNet or resource group."
  }

  assert {
    condition = (
      azurerm_role_assignment.kubelet_acr_pull.role_definition_name == "AcrPull" &&
      azurerm_role_assignment.kubelet_acr_pull.principal_id == azurerm_kubernetes_cluster.this.kubelet_identity[0].object_id
    )
    error_message = "Nodes should pull images as the kubelet identity, with pull rights only."
  }
}

run "app_pods_stay_off_the_system_pool" {
  assert {
    condition     = azurerm_kubernetes_cluster.this.default_node_pool[0].only_critical_addons_enabled
    error_message = "A noisy app must not be able to starve CoreDNS or metrics-server."
  }
}

run "partial_pool_settings_keep_defaults" {
  variables {
    user_pool = { min_count = 3, max_count = 12, vm_size = null }
  }

  assert {
    condition     = azurerm_kubernetes_cluster_node_pool.user.vm_size == "Standard_D4ds_v5" && azurerm_kubernetes_cluster_node_pool.user.min_count == 3
    error_message = "Overriding one pool setting must not wipe out the others."
  }
}

run "rejects_a_cluster_nobody_can_administer" {
  command = plan

  variables {
    admin_group_object_ids = []
  }

  expect_failures = [var.admin_group_object_ids]
}
