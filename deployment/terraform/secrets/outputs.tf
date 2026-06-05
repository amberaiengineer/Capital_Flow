output "alpha_vantage_secret_id" {
  value = google_secret_manager_secret.alpha_vantage_api_key.secret_id
}
