output "data_bucket_name" {
  value = var.create_buckets ? google_storage_bucket.data[0].name : data.google_storage_bucket.data[0].name
}

output "artifact_bucket_name" {
  value = var.create_buckets ? google_storage_bucket.artifacts[0].name : data.google_storage_bucket.artifacts[0].name
}

output "firestore_database_id" {
  value = google_firestore_database.database.name
}
