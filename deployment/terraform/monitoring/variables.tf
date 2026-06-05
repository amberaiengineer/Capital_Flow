variable "project_id" { type = string }
variable "app_env" { type = string }
variable "service_url" { type = string }
variable "notification_channel_id" {
  type    = string
  default = ""
}
