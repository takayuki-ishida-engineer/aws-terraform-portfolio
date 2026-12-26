output "folder_uid" {
  description = "UID of the environment folder holding dashboards and rules."
  value       = grafana_folder.this.uid
}

output "application_slo_dashboard_uid" {
  description = "UID of the application SLO dashboard in the environment folder."
  value       = grafana_dashboard.application_slo.uid
}
