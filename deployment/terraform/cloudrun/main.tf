locals {
  image = "us-docker.pkg.dev/cloudrun/container/hello"
}

resource "google_service_account" "cloud_run_sa" {
  account_id   = "time-agents-run-${var.app_env}"
  display_name = "Capital Flow Cloud Run (${var.app_env})"
  project      = var.project_id
}

resource "google_project_iam_member" "cloud_run_sa_roles" {
  for_each = toset([
    "roles/datastore.user",
    "roles/storage.objectAdmin",
    "roles/aiplatform.user",
    "roles/logging.logWriter",
    "roles/secretmanager.secretAccessor",
    "roles/pubsub.publisher",
    "roles/bigquery.dataEditor",
  ])
  project = var.project_id
  role    = each.key
  member  = "serviceAccount:${google_service_account.cloud_run_sa.email}"
}

resource "google_secret_manager_secret_iam_member" "alpha_vantage_accessor" {
  count     = var.alpha_vantage_secret_id != "" ? 1 : 0
  project   = var.project_id
  secret_id = var.alpha_vantage_secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.cloud_run_sa.email}"
}

resource "google_service_account" "cloud_build_sa" {
  account_id   = "time-agents-build-${var.app_env}"
  display_name = "Capital Flow Cloud Build (${var.app_env})"
  project      = var.project_id
}

resource "google_project_iam_member" "cloud_build_sa_roles" {
  for_each = toset([
    "roles/run.admin",
    "roles/artifactregistry.writer",
    "roles/logging.logWriter",
    "roles/iam.serviceAccountUser",
    "roles/storage.objectViewer",
    "roles/storage.objectCreator",
  ])
  project = var.project_id
  role    = each.key
  member  = "serviceAccount:${google_service_account.cloud_build_sa.email}"
}

resource "google_artifact_registry_repository" "repository" {
  location      = var.region
  repository_id = "${var.artifact_registry_repo}-${var.app_env}"
  description   = "Docker images for Capital Flow API"
  format        = "DOCKER"
  project       = var.project_id
}

resource "google_cloud_run_v2_service" "api" {
  provider     = google-beta
  name         = "${var.service_name}-${var.app_env}"
  location     = var.region
  project      = var.project_id
  ingress      = "INGRESS_TRAFFIC_ALL"
  launch_stage = "BETA"
  iap_enabled  = var.enable_iap
  deletion_protection = var.app_env == "prod"

  # Cloud Run validates secret access at revision create time; wait for IAM.
  depends_on = [
    google_project_iam_member.cloud_run_sa_roles,
    google_secret_manager_secret_iam_member.alpha_vantage_accessor,
  ]

  template {
    service_account = google_service_account.cloud_run_sa.email

    dynamic "vpc_access" {
      for_each = var.vpc_connector_id != null ? [1] : []
      content {
        connector = var.vpc_connector_id
        egress    = "PRIVATE_RANGES_ONLY"
      }
    }

    scaling {
      min_instance_count = 0
      max_instance_count = var.app_env == "prod" ? 20 : 10
    }

    containers {
      image = local.image

      env {
        name  = "APP_ENV"
        value = var.app_env
      }
      env {
        name  = "DATA_BUCKET"
        value = var.data_bucket_name
      }
      env {
        name  = "ARTIFACT_BUCKET"
        value = var.artifact_bucket_name
      }
      dynamic "env" {
        for_each = var.alpha_vantage_secret_id != "" ? [1] : []
        content {
          name = "ALPHA_VANTAGE_API_KEY"
          value_source {
            secret_key_ref {
              secret  = var.alpha_vantage_secret_id
              version = "latest"
            }
          }
        }
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "512Mi"
        }
        cpu_idle = true
      }
    }
  }

  lifecycle {
    ignore_changes = [
      template[0].containers[0].image,
    ]
  }
}

data "google_project" "project" {}

resource "google_cloud_run_v2_service_iam_member" "iap_invoker" {
  count    = var.enable_iap ? 1 : 0
  project  = google_cloud_run_v2_service.api.project
  location = google_cloud_run_v2_service.api.location
  name     = google_cloud_run_v2_service.api.name
  role     = "roles/run.invoker"
  member   = "serviceAccount:service-${data.google_project.project.number}@gcp-sa-iap.iam.gserviceaccount.com"
}

resource "google_iap_web_cloud_run_service_iam_member" "member" {
  count                  = var.enable_iap ? 1 : 0
  provider               = google-beta
  project                = google_cloud_run_v2_service.api.project
  location               = google_cloud_run_v2_service.api.location
  cloud_run_service_name = google_cloud_run_v2_service.api.name
  role                   = "roles/iap.httpsResourceAccessor"
  member                 = var.iap_allowed_user_email
}

resource "google_cloud_run_v2_service_iam_member" "direct_invoker" {
  count    = var.enable_iap ? 0 : 1
  project  = google_cloud_run_v2_service.api.project
  location = google_cloud_run_v2_service.api.location
  name     = google_cloud_run_v2_service.api.name
  role     = "roles/run.invoker"
  member   = var.iap_allowed_user_email
}
