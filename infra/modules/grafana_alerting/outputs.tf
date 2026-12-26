output "data_source_uid" {
  description = "UID of the metrics data source; dashboards reference it."
  value       = grafana_data_source.metrics.uid
}

output "folder_uid" {
  description = "UID of the environment folder holding dashboards and rules."
  value       = module.config.folder_uid
}

output "application_slo_dashboard_uid" {
  description = "UID of the application SLO dashboard in the environment folder."
  value       = module.config.application_slo_dashboard_uid
}
