resource "google_secret_manager_secret" "alpha_vantage_api_key" {
  secret_id = "time-agents-alpha-vantage-${var.app_env}"
  project   = var.project_id

  replication {
    auto {}
  }

  labels = {
    app = "time-agents"
    env = var.app_env
  }
}

resource "google_secret_manager_secret_version" "alpha_vantage_api_key" {
  count       = var.alpha_vantage_api_key != "" ? 1 : 0
  secret      = google_secret_manager_secret.alpha_vantage_api_key.id
  secret_data = var.alpha_vantage_api_key

  lifecycle {
    create_before_destroy = true
  }
}
