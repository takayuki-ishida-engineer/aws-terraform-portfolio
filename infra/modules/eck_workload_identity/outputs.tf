output "snapshot_binding" {
  value = {
    scope             = var.expected_scope
    cluster_name      = var.cluster_name
    namespace         = local.namespace
    service_account   = local.snapshot_sa
    role_arn          = aws_iam_role.snapshot.arn
    oidc_provider_arn = var.snapshot.oidc_provider_arn
    bucket_arn        = var.snapshot.bucket_arn
    bucket_name       = trimprefix(var.snapshot.bucket_arn, "arn:aws:s3:::")
    base_path         = local.base_path
    encryption_mode   = var.snapshot.encryption_mode
    kms_key_arn       = var.snapshot.kms_key_arn
  }
}

output "security_lake_agent_binding" {
  value = var.security_lake_agent == null ? null : {
    scope               = var.expected_scope
    cluster_name        = var.cluster_name
    namespace           = local.namespace
    service_account     = local.agent_sa
    role_arn            = aws_iam_role.security_lake_agent["candidate"].arn
    association_id      = aws_eks_pod_identity_association.security_lake_agent["candidate"].id
    subscriber_role_arn = var.security_lake_agent.subscriber_role_arn
  }
}

output "status" {
  value = "NOT_READY"
}
