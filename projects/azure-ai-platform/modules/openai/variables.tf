variable "name" {
  description = "Also used as the custom subdomain, which Entra ID auth and private endpoints both require."
  type        = string
}

variable "resource_group_name" {
  type = string
}

variable "location" {
  type = string
}

variable "deployments" {
  description = <<-EOT
    Model deployments, keyed by deployment name. Models retire on a published schedule, so version is
    pinned here and upgraded on purpose rather than by surprise.
    capacity is in thousands of tokens per minute and doubles as the spend ceiling.
  EOT
  type = map(object({
    model    = string
    version  = string
    sku      = optional(string, "GlobalStandard")
    capacity = number
  }))

  validation {
    condition     = length(var.deployments) > 0
    error_message = "At least one model deployment is required."
  }
}

variable "endpoints_subnet_id" {
  type = string
}

variable "private_dns_zone_ids" {
  type = list(string)
}

variable "log_analytics_workspace_id" {
  type = string
}

variable "tags" {
  type = map(string)
}
