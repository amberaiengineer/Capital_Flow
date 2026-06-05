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
  default     = "dev"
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

variable "alpha_vantage_api_key" {
  type        = string
  description = "Set automatically from keys.py by deploy.sh (TF_VAR_alpha_vantage_api_key)"
  sensitive   = true
  default     = ""
}
