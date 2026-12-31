variable "name" {
  description = "Globally unique, 5-50 alphanumeric characters."
  type        = string

  validation {
    condition     = can(regex("^[a-zA-Z0-9]{5,50}$", var.name))
    error_message = "Registry names must be 5-50 alphanumeric characters (no hyphens)."
  }
}

variable "resource_group_name" {
  type = string
}

variable "location" {
  type = string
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

variable "zone_redundant" {
  type    = bool
  default = false
}

variable "tags" {
  type = map(string)
}
