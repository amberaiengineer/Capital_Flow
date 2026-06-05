output "service_url" {
  value = google_cloud_run_v2_service.api.uri
}

output "service_name" {
  value = google_cloud_run_v2_service.api.name
}

output "cloud_run_sa_email" {
  value = google_service_account.cloud_run_sa.email
}

output "cloud_build_sa_email" {
  value = google_service_account.cloud_build_sa.email
}

output "cloud_build_sa_resource_name" {
  value = google_service_account.cloud_build_sa.name
}

output "artifact_registry_repo" {
  value = google_artifact_registry_repository.repository.repository_id
}

output "image_uri" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.repository.repository_id}/${var.image_name}:${var.app_env}"
}
