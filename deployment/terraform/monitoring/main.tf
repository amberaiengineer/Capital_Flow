resource "google_monitoring_uptime_check_config" "api_health" {
  display_name = "time-agents-api-health-${var.app_env}"
  project      = var.project_id
  timeout      = "10s"
  period       = "300s"

  http_check {
    path         = "/health"
    port         = "443"
    use_ssl      = true
    validate_ssl = true
  }

  monitored_resource {
    type = "uptime_url"
    labels = {
      project_id = var.project_id
      host       = replace(replace(var.service_url, "https://", ""), "/", "")
    }
  }
}

resource "google_monitoring_alert_policy" "api_down" {
  count        = var.notification_channel_id != "" ? 1 : 0
  display_name = "Time Agents API down (${var.app_env})"
  project      = var.project_id
  combiner     = "OR"

  conditions {
    display_name = "Uptime check failed"
    condition_threshold {
      filter          = "metric.type=\"monitoring.googleapis.com/uptime_check/check_passed\" AND resource.type=\"uptime_url\" AND metric.label.check_id=\"${google_monitoring_uptime_check_config.api_health.uptime_check_id}\""
      comparison      = "COMPARISON_LT"
      threshold_value = 1
      duration        = "600s"
      trigger {
        count = 1
      }
    }
  }

  notification_channels = [var.notification_channel_id]
}
