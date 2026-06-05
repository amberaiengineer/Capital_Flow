variable "project_id" { type = string }
variable "region" { type = string }
variable "app_env" { type = string }
variable "enable_vpc_connector" {
  type    = bool
  default = false
}
variable "vpc_network_name" {
  type    = string
  default = "default"
}
