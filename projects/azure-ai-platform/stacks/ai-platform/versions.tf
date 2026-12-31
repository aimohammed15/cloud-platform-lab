terraform {
  required_version = ">= 1.9"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.16"
    }
  }

  # Terragrunt fills this in per environment (see live/root.hcl).
  backend "azurerm" {}
}

provider "azurerm" {
  subscription_id     = var.subscription_id
  storage_use_azuread = true

  features {
    # Azure adds an untagged alert rule next to every App Insights, which our own tag policy would reject.
    application_insights {
      disable_generated_rule = true
    }

    key_vault {
      purge_soft_delete_on_destroy = false
    }
  }
}
