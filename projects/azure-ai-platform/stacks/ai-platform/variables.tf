variable "subscription_id" {
  type = string
}

variable "tenant_id" {
  type = string
}

variable "workload" {
  description = "Short workload name, used in every resource name."
  type        = string

  validation {
    condition     = can(regex("^[a-z][a-z0-9]{2,9}$", var.workload))
    error_message = "workload must be 3-10 lowercase alphanumeric characters (Key Vault and registry names are short)."
  }
}

variable "environment" {
  type = string

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be dev, staging or prod."
  }
}

variable "location" {
  type = string
}

variable "unique_suffix" {
  description = "Makes globally unique names unique. 4-6 lowercase alphanumeric characters."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9]{4,6}$", var.unique_suffix))
    error_message = "unique_suffix must be 4-6 lowercase alphanumeric characters."
  }
}

variable "owner" {
  type = string
}

variable "cost_center" {
  type = string
}

variable "address_space" {
  type = string
}

variable "zones" {
  description = "Availability zones for node pools. Empty means no zone pinning."
  type        = list(string)
  default     = []

  validation {
    condition     = var.environment != "prod" || length(var.zones) >= 3
    error_message = "prod must span three zones so losing one doesn't take the service down."
  }
}

variable "aks" {
  type = object({
    kubernetes_version     = optional(string)
    sku_tier               = optional(string, "Free")
    admin_group_object_ids = list(string)
    system_pool            = optional(object({ vm_size = optional(string), min_count = optional(number), max_count = optional(number) }), {})
    user_pool              = optional(object({ vm_size = optional(string), min_count = optional(number), max_count = optional(number) }), {})
  })

  validation {
    condition     = var.environment != "prod" || var.aks.sku_tier != "Free"
    error_message = "prod needs a paid AKS tier: the Free tier has no API server SLA."
  }
}

variable "model_deployments" {
  type = map(object({
    model    = string
    version  = string
    sku      = optional(string, "GlobalStandard")
    capacity = number
  }))
}

variable "monthly_budget" {
  type = number
}

variable "budget_start_date" {
  type = string
}

variable "alert_email" {
  type = string
}

variable "log_retention_in_days" {
  type    = number
  default = 30
}
