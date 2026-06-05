locals {
  data_bucket     = var.data_bucket_name != "" ? var.data_bucket_name : "${var.project_id}-time-agents-data-${var.app_env}"
  artifact_bucket = var.artifact_bucket_name != "" ? var.artifact_bucket_name : "${var.project_id}-time-agents-artifacts-${var.app_env}"
}

resource "google_storage_bucket" "data" {
  count                       = var.create_buckets ? 1 : 0
  name                        = local.data_bucket
  project                     = var.project_id
  location                    = var.region
  uniform_bucket_level_access = true
  force_destroy               = var.app_env != "prod"
}

resource "google_storage_bucket" "artifacts" {
  count                       = var.create_buckets ? 1 : 0
  name                        = local.artifact_bucket
  project                     = var.project_id
  location                    = var.region
  uniform_bucket_level_access = true
  force_destroy               = var.app_env != "prod"
}

data "google_storage_bucket" "data" {
  count = var.create_buckets ? 0 : 1
  name  = local.data_bucket
}

data "google_storage_bucket" "artifacts" {
  count = var.create_buckets ? 0 : 1
  name  = local.artifact_bucket
}

resource "google_firestore_database" "database" {
  project                 = var.project_id
  name                    = var.firestore_database_id
  location_id             = var.region
  type                    = "FIRESTORE_NATIVE"
  delete_protection_state = var.app_env == "prod" ? "DELETE_PROTECTION_ENABLED" : "DELETE_PROTECTION_DISABLED"
  deletion_policy         = var.app_env == "prod" ? "ABANDON" : "DELETE"
}
