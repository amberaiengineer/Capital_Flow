resource "google_project_service" "apis" {
  for_each = var.services
  project  = var.project_id
  service  = each.key
}
