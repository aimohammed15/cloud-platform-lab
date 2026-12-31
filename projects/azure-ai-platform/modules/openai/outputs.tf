output "id" {
  value = azurerm_cognitive_account.this.id
}

output "base_url" {
  description = "OpenAI-compatible v1 endpoint for the workload."
  value       = "https://${azurerm_cognitive_account.this.custom_subdomain_name}.openai.azure.com/openai/v1"
}

output "deployment_names" {
  value = keys(azurerm_cognitive_deployment.this)
}
