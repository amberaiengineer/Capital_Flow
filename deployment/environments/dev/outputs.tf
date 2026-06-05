output "cloud_run_service_url" {
  value = module.cloudrun.service_url
}

output "cloud_run_service_name" {
  value = module.cloudrun.service_name
}

output "cloud_run_service_account_email" {
  value = module.cloudrun.cloud_run_sa_email
}

output "cloud_build_service_account_email" {
  value = module.cloudrun.cloud_build_sa_email
}

output "cloud_build_sa_resource_name" {
  value = module.cloudrun.cloud_build_sa_resource_name
}

output "artifact_registry_repo" {
  value = module.cloudrun.artifact_registry_repo
}

output "image_uri" {
  value = module.cloudrun.image_uri
}

output "data_bucket_name" {
  value = module.storage.data_bucket_name
}

output "artifact_bucket_name" {
  value = module.storage.artifact_bucket_name
}

output "pubsub_topic" {
  value = module.pubsub.topic_name
}

output "bigquery_dataset_id" {
  value = module.bigquery.dataset_id
}

output "vertex_ai_endpoint_id" {
  value = module.vertexai.endpoint_id
}

output "alpha_vantage_secret_id" {
  value = module.secrets.alpha_vantage_secret_id
}
