variable "project_id" {
  type = string
}

variable "services" {
  type = set(string)
  default = [
    "run.googleapis.com",
    "storage.googleapis.com",
    "logging.googleapis.com",
    "firestore.googleapis.com",
    "iap.googleapis.com",
    "cloudbuild.googleapis.com",
    "iam.googleapis.com",
    "aiplatform.googleapis.com",
    "artifactregistry.googleapis.com",
    "bigquery.googleapis.com",
    "cloudresourcemanager.googleapis.com",
    "serviceusage.googleapis.com",
    "secretmanager.googleapis.com",
    "pubsub.googleapis.com",
    "monitoring.googleapis.com",
    "vpcaccess.googleapis.com",
  ]
}
