variable "name" {
  type = string
}

variable "resource_group_name" {
  type = string
}

variable "location" {
  type = string
}

variable "subnet_id" {
  type = string
}

variable "target_resource_id" {
  type = string
}

variable "subresource" {
  description = "Private Link group ID, e.g. vault, registry, account."
  type        = string
}

variable "private_dns_zone_ids" {
  type = list(string)

  validation {
    condition     = length(var.private_dns_zone_ids) > 0
    error_message = "A private endpoint without DNS silently resolves to the public IP. Pass at least one zone."
  }
}

variable "tags" {
  type = map(string)
}
