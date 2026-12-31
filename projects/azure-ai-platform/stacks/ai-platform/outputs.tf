output "resource_group_name" {
  value = azurerm_resource_group.this.name
}

output "aks_name" {
  value = module.aks.name
}

output "egress_ip" {
  description = "The one IP address this platform calls out from."
  value       = module.network.egress_ip
}

output "helm_values" {
  description = "Everything projects/incident-copilot needs to deploy: terraform output -raw helm_values > values.azure.yaml"
  value = yamlencode({
    image = {
      repository = "${module.registry.login_server}/incident-copilot"
    }
    serviceAccount = {
      name = local.copilot.service_account
      annotations = {
        "azure.workload.identity/client-id" = module.copilot_identity.client_id
      }
    }
    auth = {
      keyVault = {
        name     = module.key_vault.name
        tenantId = var.tenant_id
        clientId = module.copilot_identity.client_id
      }
    }
    podLabels = {
      "azure.workload.identity/use" = "true"
    }
    llm = {
      provider = "openai"
      baseUrl  = module.openai.base_url
      model    = module.openai.deployment_names[0]
      auth     = "entra"
    }
  })
}
