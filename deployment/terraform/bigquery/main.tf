resource "google_bigquery_dataset" "analytics" {
  dataset_id                  = "time_agents_${replace(var.app_env, "-", "_")}"
  project                     = var.project_id
  location                    = var.region
  friendly_name               = "Time Agents analytics (${var.app_env})"
  description                 = "Pipeline metrics, backtests, and forecast evaluation exports"
  delete_contents_on_destroy  = var.app_env != "prod"
}

resource "google_bigquery_table" "pipeline_metrics" {
  dataset_id = google_bigquery_dataset.analytics.dataset_id
  project    = var.project_id
  table_id   = "pipeline_metrics"

  schema = jsonencode([
    { name = "run_id", type = "STRING", mode = "REQUIRED" },
    { name = "ticker", type = "STRING", mode = "NULLABLE" },
    { name = "horizon_weeks", type = "INT64", mode = "NULLABLE" },
    { name = "mape", type = "FLOAT64", mode = "NULLABLE" },
    { name = "mse", type = "FLOAT64", mode = "NULLABLE" },
    { name = "model", type = "STRING", mode = "NULLABLE" },
    { name = "created_at", type = "TIMESTAMP", mode = "NULLABLE" },
  ])
}
