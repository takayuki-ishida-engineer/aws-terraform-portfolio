output "controller_role_arn" {
  value = aws_iam_role.controller.arn
}

output "interruption_queue_name" {
  description = "Helm value settings.interruptionQueue."
  value       = aws_sqs_queue.interruption.name
}

output "helm_settings" {
  description = "Values for the official chart oci://public.ecr.aws/karpenter/karpenter (version 1.15.4)."
  value = {
    "settings.clusterName"       = var.cluster_name
    "settings.interruptionQueue" = aws_sqs_queue.interruption.name
    "settings.enableZonalShift"  = var.enable_zonal_shift
    "serviceAccount.name"        = var.service_account
  }
}

output "interruption_queue_arn" {
  value = aws_sqs_queue.interruption.arn
}

output "node_role_arn" {
  value = var.node_role_arn
}

output "node_class_identity" {
  description = "Exactly one identity field of the EC2NodeClass: instanceProfile when it is prepared, role otherwise."
  value       = var.node_instance_profile_name == null ? { role = element(split("/", var.node_role_arn), length(split("/", var.node_role_arn)) - 1), instanceProfile = null } : { role = null, instanceProfile = var.node_instance_profile_name }
}
