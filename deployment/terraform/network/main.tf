# Serverless Cloud Run uses default networking unless a VPC connector is enabled.
resource "google_vpc_access_connector" "connector" {
  count         = var.enable_vpc_connector ? 1 : 0
  name          = "time-agents-${var.app_env}"
  project       = var.project_id
  region        = var.region
  network       = var.vpc_network_name
  ip_cidr_range = "10.8.0.0/28"
  min_instances = 2
  max_instances = 3
}
