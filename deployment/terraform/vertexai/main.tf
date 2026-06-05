# Vertex AI endpoint placeholder for Nexus / LLM forecast agents.
# Deploy model artifacts via CI after Cloud Run is live.

resource "google_vertex_ai_endpoint" "forecast" {
  name         = "time-agents-forecast-${var.app_env}"
  project      = var.project_id
  location     = var.region
  display_name = "Time Agents forecast endpoint (${var.app_env})"
  description  = "Nexus / LLM forecast serving (wire model in CI/CD)"
}
