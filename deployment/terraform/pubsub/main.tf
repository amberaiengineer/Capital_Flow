resource "google_pubsub_topic" "pipeline" {
  name    = "time-agents-pipeline-${var.app_env}"
  project = var.project_id
}

resource "google_pubsub_subscription" "pipeline_worker" {
  name    = "time-agents-pipeline-worker-${var.app_env}"
  project = var.project_id
  topic   = google_pubsub_topic.pipeline.name

  ack_deadline_seconds = 600
  message_retention_duration = "86400s"
}
