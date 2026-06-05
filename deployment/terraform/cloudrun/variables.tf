variable "project_id" { type = string }
variable "region" { type = string }
variable "app_env" { type = string }
variable "service_name" {
  type    = string
  default = "time-agents-api"
}
variable "artifact_registry_repo" {
  type    = string
  default = "time-agents-images"
}
variable "image_name" {
  type    = string
  default = "time-agents-api"
}
variable "enable_iap" {
  type    = bool
  default = false
}
variable "iap_allowed_user_email" { type = string }
variable "vpc_connector_id" {
  type    = string
  default = null
}
variable "alpha_vantage_secret_id" {
  type    = string
  default = ""
}
variable "data_bucket_name" { type = string }
variable "artifact_bucket_name" { type = string }
