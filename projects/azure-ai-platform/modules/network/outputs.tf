output "nodes_subnet_id" {
  # Nodes must not start until egress works, so consumers wait for the NAT association.
  value      = azurerm_subnet.nodes.id
  depends_on = [azurerm_subnet_nat_gateway_association.nodes, azurerm_nat_gateway_public_ip_association.this]
}

output "endpoints_subnet_id" {
  value      = azurerm_subnet.endpoints.id
  depends_on = [azurerm_subnet_network_security_group_association.endpoints]
}

output "nodes_cidr" {
  value = local.nodes_cidr
}

output "endpoints_cidr" {
  value = local.endpoints_cidr
}

output "private_dns_zone_ids" {
  description = "Short key => private DNS zone ID."
  value       = { for k, z in azurerm_private_dns_zone.this : k => z.id }
}

output "egress_ip" {
  value = azurerm_public_ip.egress.ip_address
}
