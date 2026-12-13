output "index_names" {
  description = "Index names by data class. The Firehose forwarder's HEC token must be allowed to write to them (token configuration in Splunk)."
  value       = { for k, i in splunk_indexes.this : k => i.name }
}

output "analyst_role" {
  description = "Least-privilege search role limited to these indexes."
  value       = splunk_authorization_roles.analyst.name
}
