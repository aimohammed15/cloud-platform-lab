variable "name" {
  type = string
}

variable "resource_group_name" {
  type = string
}

variable "location" {
  type = string
}

variable "oidc_issuer_url" {
  type = string
}

variable "namespace" {
  type = string
}

variable "service_account" {
  type = string
}

variable "role_assignments" {
  description = "Exactly what this workload may do, and to which resource."
  type = map(object({
    scope = string
    role  = string
  }))

  validation {
    condition     = alltrue([for r in values(var.role_assignments) : !contains(["Owner", "Contributor", "User Access Administrator"], r.role)])
    error_message = "Workloads don't get broad management roles. Use a data-plane role scoped to one resource."
  }
}

variable "tags" {
  type = map(string)
}
