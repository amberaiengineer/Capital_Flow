output "services" {
  value = [for s in google_project_service.apis : s.service]
}
