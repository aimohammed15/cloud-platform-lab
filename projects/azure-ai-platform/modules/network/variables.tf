variable "name" {
  description = "Base name used for every network resource."
  type        = string
}

variable "resource_group_name" {
  type = string
}

variable "location" {
  type = string
}

variable "address_space" {
  description = "VNet CIDR. Must be /20 or larger so both subnets fit with room to grow."
  type        = string

  validation {
    condition     = can(cidrhost(var.address_space, 0)) && try(tonumber(split("/", var.address_space)[1]), 32) <= 20
    error_message = "address_space must be a valid CIDR of /20 or larger."
  }
}

variable "private_dns_zones" {
  description = "Map of short key => private DNS zone name to create and link to the VNet."
  type        = map(string)
}

variable "egress_zones" {
  description = "Availability zone for the NAT gateway. A NAT gateway is zonal, so this takes at most one."
  type        = list(string)
  default     = []

  validation {
    condition     = length(var.egress_zones) <= 1
    error_message = "A NAT gateway can be pinned to at most one zone."
  }
}

variable "tags" {
  type = map(string)
}
