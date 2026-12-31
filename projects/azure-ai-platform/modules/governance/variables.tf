variable "name" {
  type = string
}

variable "resource_group_id" {
  type = string
}

variable "required_tags" {
  description = "Resources without these tags are rejected at create time."
  type        = set(string)
}

variable "enforce" {
  description = "false reports violations without blocking. Useful when adopting policy on an existing estate."
  type        = bool
  default     = true
}

variable "monthly_budget" {
  description = "In the subscription's billing currency."
  type        = number

  validation {
    condition     = var.monthly_budget > 0
    error_message = "monthly_budget must be greater than zero."
  }
}

variable "budget_start_date" {
  description = "First day of a month, RFC3339."
  type        = string

  validation {
    condition     = can(regex("^\\d{4}-\\d{2}-01T00:00:00Z$", var.budget_start_date))
    error_message = "budget_start_date must be the first of a month, e.g. 2027-01-01T00:00:00Z."
  }
}

variable "action_group_id" {
  type = string
}
