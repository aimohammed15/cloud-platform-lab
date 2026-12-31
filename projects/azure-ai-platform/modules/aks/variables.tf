variable "name" {
  type = string
}

variable "resource_group_name" {
  type = string
}


variable "location" {
  type = string
}

variable "kubernetes_version" {
  description = "Minor version only, e.g. \"1.34\". The patch channel handles patches. Null takes the AKS default."
  type        = string
  default     = null
}

variable "sku_tier" {
  description = "Free has no API server SLA. Use Standard for anything people depend on."
  type        = string
  default     = "Free"

  validation {
    condition     = contains(["Free", "Standard", "Premium"], var.sku_tier)
    error_message = "sku_tier must be Free, Standard or Premium."
  }
}

variable "admin_group_object_ids" {
  description = "Entra ID groups that get cluster-admin. Local accounts are disabled, so this can't be empty."
  type        = list(string)

  validation {
    condition     = length(var.admin_group_object_ids) > 0
    error_message = "Local accounts are disabled: without an admin group nobody can administer the cluster."
  }
}

variable "tenant_id" {
  type = string
}

variable "nodes_subnet_id" {
  type = string
}

variable "registry_id" {
  type = string
}

variable "log_analytics_workspace_id" {
  type = string
}

variable "zones" {
  type    = list(string)
  default = []
}

variable "system_pool" {
  type = object({
    vm_size   = optional(string, "Standard_D4ds_v5")
    min_count = optional(number, 1)
    max_count = optional(number, 3)
  })
  default = {}
}

variable "user_pool" {
  type = object({
    vm_size   = optional(string, "Standard_D4ds_v5")
    min_count = optional(number, 1)
    max_count = optional(number, 5)
  })
  default = {}
}

variable "tags" {
  type = map(string)
}
