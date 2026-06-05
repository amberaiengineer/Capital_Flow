terraform {
  required_version = ">= 1.5"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 5.34.0"
    }
    google-beta = {
      source  = "hashicorp/google-beta"
      version = ">= 5.34.0"
    }
  }

  # Uncomment and set bucket for remote state:
  # backend "gcs" {
  #   bucket = "YOUR_PROJECT_ID-time-agents-tfstate"
  #   prefix = "staging"
  # }
}

provider "google" {
  project = var.google_cloud_project
  region  = var.google_cloud_location
}

provider "google-beta" {
  project = var.google_cloud_project
  region  = var.google_cloud_location
}
