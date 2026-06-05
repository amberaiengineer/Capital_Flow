output "topic_name" {
  value = google_pubsub_topic.pipeline.name
}

output "subscription_name" {
  value = google_pubsub_subscription.pipeline_worker.name
}
