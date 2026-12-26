output "alert_ids" {
  description = "SWO alert IDs by key."
  value       = { for k, a in swo_alert.this : k => a.id }
}
