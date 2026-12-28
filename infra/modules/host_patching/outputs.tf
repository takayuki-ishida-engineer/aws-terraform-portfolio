output "patching" {
  description = "Configured baseline, group and window. A window without a compliance readback is no proof of a patched host."
  value = {
    patch_group = local.group
    window_name = aws_ssm_maintenance_window.this.name
    enabled     = aws_ssm_maintenance_window.this.enabled
    hosts       = { for name, h in var.hosts : name => h.instance_id }
  }
}
