output "client_id" {
  description = "Goes in the azure.workload.identity/client-id annotation on the service account."
  value       = azurerm_user_assigned_identity.this.client_id
}
