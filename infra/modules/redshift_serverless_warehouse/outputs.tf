output "namespace" {
  description = "Namespace identity, default role and the Redshift-managed admin secret ARN (metadata only, never the value)."
  value = {
    name                      = aws_redshiftserverless_namespace.this.namespace_name
    arn                       = aws_redshiftserverless_namespace.this.arn
    default_iam_role_arn      = aws_iam_role.this.arn
    admin_password_secret_arn = aws_redshiftserverless_namespace.this.admin_password_secret_arn
  }
}

output "workgroup" {
  description = "Private SQL endpoint (port 5439, TLS required) and its security group."
  value = {
    name              = aws_redshiftserverless_workgroup.this.workgroup_name
    arn               = aws_redshiftserverless_workgroup.this.arn
    endpoint_address  = try(aws_redshiftserverless_workgroup.this.endpoint[0].address, null)
    port              = 5439
    security_group_id = aws_security_group.this.id
  }
}

output "topology" {
  description = "Selected topology and the checks it passed."
  value = {
    enhanced_vpc_routing = var.enhanced_vpc_routing
    az_ids               = sort(tolist(local.az_ids))
    min_subnet_prefix    = local.max_prefix
    base_rpu             = var.capacity.base_rpu
    max_rpu              = var.capacity.max_rpu
  }
}

output "security_exception" {
  description = <<-EOT
    With enhanced_vpc_routing = false, a record of the control that is not in place, for
    the formal exception process. approval stays NOT_RECORDED: this module never records
    or infers an approval. null with EVR on.
  EOT
  value = var.enhanced_vpc_routing ? null : {
    id         = "REDSHIFT-EVR-OFF-2AZ"
    status     = "EXCEPTION_REQUIRED"
    approval   = "NOT_RECORDED"
    control    = "Enhanced VPC routing (COPY/UNLOAD through the VPC S3 gateway endpoint)"
    effect     = "COPY/UNLOAD traffic to S3 uses the AWS network outside this VPC: S3 gateway endpoint policy, aws:SourceVpce bucket conditions and VPC flow logs do not apply to it."
    mitigation = "Bucket policies allow only the namespace default role (aws:PrincipalArn), TLS only (aws:SecureTransport), SSE-KMS keys with kms:ViaService s3; the SQL endpoint stays private (publicly_accessible false, SG from approved clients, require_ssl)."
    exit       = "Add a third supported AZ ID subnet and set enhanced_vpc_routing = true (EKS and the application stay on two AZs)."
  }
}

output "bucket_policy_principal" {
  description = "Principal the data buckets (s3_purpose_buckets readers/writers) must name."
  value       = aws_iam_role.this.arn
}

output "data_access_contract" {
  value = {
    role_arn                 = aws_iam_role.this.arn
    read_prefixes            = var.data_access.read_prefixes
    write_bucket_arns        = var.data_access.write_bucket_arns
    write_prefix             = var.data_access.write_prefix
    kms_key_arns             = var.data_access.kms_key_arns
    permissions_boundary_arn = var.permissions_boundary_arn
  }
}

output "warehouse_ref" {
  value = {
    namespace_arn  = aws_redshiftserverless_namespace.this.arn
    workgroup_arn  = aws_redshiftserverless_workgroup.this.arn
    workgroup_name = aws_redshiftserverless_workgroup.this.workgroup_name
  }
}
