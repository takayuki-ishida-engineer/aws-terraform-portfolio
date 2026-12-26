output "isolation" {
  description = "Configured protection. A copy counts only after its job was read back."
  value = {
    main_vault_lock      = "GOVERNANCE"
    isolated_vault_name  = aws_backup_logically_air_gapped_vault.this.name
    copied_resources     = { for name, r in var.isolated.resources : name => r.type }
    region_settings_mode = var.region_settings.mode
  }
}
