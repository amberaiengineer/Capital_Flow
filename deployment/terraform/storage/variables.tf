variable "project_id" { type = string }
variable "region" { type = string }
variable "app_env" { type = string }
variable "create_buckets" {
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
variable "firestore_database_id" {
  type    = string
  default = "(default)"
}
