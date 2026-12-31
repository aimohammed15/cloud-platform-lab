variable "name" {
  type = string
}

variable "resource_group_name" {
  type = string
}

variable "location" {
  type = string
}

variable "retention_in_days" {
  type    = number
  default = 30
}

variable "daily_quota_gb" {
  description = "Ingestion cap. Protects the bill from a runaway debug log; -1 removes the cap."
  type        = number
  default     = 2
}

variable "alert_email" {
  type = string
}

variable "tags" {
  type = map(string)
}
