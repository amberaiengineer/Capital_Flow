variable "project_id" { type = string }
variable "app_env" { type = string }

variable "alpha_vantage_api_key" {
  type        = string
  description = "Alpha Vantage API key (set via TF_VAR_alpha_vantage_api_key from keys.py at deploy time)"
  sensitive   = true
  default     = ""
}
