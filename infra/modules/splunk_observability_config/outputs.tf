output "detector_ids" {
  description = "Detector IDs by purpose."
  value       = { for k, d in signalfx_detector.this : k => d.id }
}
