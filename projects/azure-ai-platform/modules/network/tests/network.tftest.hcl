mock_provider "azurerm" {}

variables {
  name                = "copilot-test"
  resource_group_name = "rg-test"
  location            = "eastus2"
  address_space       = "10.40.0.0/20"
  private_dns_zones   = { vault = "privatelink.vaultcore.azure.net" }
  tags                = { owner = "test" }
}

run "subnets_are_carved_without_overlap" {
  command = plan

  assert {
    condition     = output.nodes_cidr == "10.40.0.0/22"
    error_message = "Expected the first /22 for nodes, got ${output.nodes_cidr}."
  }

  assert {
    condition     = output.endpoints_cidr == "10.40.15.192/26"
    error_message = "Expected the last /26 for private endpoints, got ${output.endpoints_cidr}."
  }
}

run "carving_works_for_a_larger_vnet" {
  command = plan

  variables {
    address_space = "10.0.0.0/16"
  }

  assert {
    condition     = output.nodes_cidr == "10.0.0.0/22" && output.endpoints_cidr == "10.0.255.192/26"
    error_message = "Subnet carving must not depend on the VNet being a /20."
  }
}

run "no_implicit_internet_egress" {
  command = plan

  assert {
    condition     = !azurerm_subnet.nodes.default_outbound_access_enabled && !azurerm_subnet.endpoints.default_outbound_access_enabled
    error_message = "Azure's default outbound access must be off so all egress uses the NAT gateway IP."
  }
}

run "private_endpoints_only_accept_tls_from_nodes" {
  command = plan

  assert {
    condition = [
      for r in azurerm_network_security_group.endpoints.security_rule : "${r.source_address_prefix}:${r.destination_port_range}"
      if r.access == "Allow"
    ] == ["10.40.0.0/22:443"]
    error_message = "Exactly one allow rule is expected: nodes to endpoints on 443."
  }

  assert {
    condition     = azurerm_subnet.endpoints.private_endpoint_network_policies == "NetworkSecurityGroupEnabled"
    error_message = "NSGs are silently ignored for private endpoints unless network policies are enabled."
  }
}

run "rejects_a_vnet_that_is_too_small" {
  command = plan

  variables {
    address_space = "10.40.0.0/24"
  }

  expect_failures = [var.address_space]
}
