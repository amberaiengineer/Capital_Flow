output "dataset_id" {
  value = google_bigquery_dataset.analytics.dataset_id
}

output "metrics_table_id" {
  value = google_bigquery_table.pipeline_metrics.table_id
}
