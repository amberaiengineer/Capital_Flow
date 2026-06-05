variable "google_cloud_project" {
  type        = string
  description = "GCP project ID"
}

variable "google_cloud_location" {
  type        = string
  description = "GCP region"
  default     = "us-central1"
}

variable "app_env" {
  type        = string
  description = "Environment name"
  default     = "staging"
}

variable "iap_allowed_user_email" {
  type        = string
  description = "IAM member allowed to invoke Cloud Run (e.g. user:you@example.com)"
}

variable "enable_iap" {
  type    = bool
  default = false
}

variable "enable_vpc_connector" {
  type    = bool
  default = false
}

variable "create_storage_buckets" {
  type    = bool
  default = true
}

variable "data_bucket_name" {
  type    = string
  default = ""
}

variable "artifact_bucket_name" {
  type    = string
  default = ""
}

variable "cloud_run_service_name" {
  type    = string
  default = "time-agents-api"
}

variable "notification_channel_id" {
  type    = string
  default = ""
}
