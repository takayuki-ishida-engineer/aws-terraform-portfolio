output "github_publish_role_arn" {
  description = "Role for the GitHub workflow variable ECR_PUBLISH_ROLE_ARN (cicd/github-actions)."
  value       = var.application_registry == "jfrog_artifactory" ? null : aws_iam_role.publish.arn
}

output "oidc_provider_arn" {
  description = "GitHub OIDC provider ARN (created here or passed in)."
  value       = local.oidc_provider_arn
}

output "deploy_project_name" {
  description = "CodeBuild deploy project, started by the publish role with IMAGE_REF and RELEASE_NAMESPACE."
  value       = aws_codebuild_project.deploy.name
}

output "deploy_role_arn" {
  description = "CodeBuild service role; its EKS access entry is namespace-scoped."
  value       = aws_iam_role.deploy.arn
}

output "eks_access" {
  description = "EKS access policy and namespaces granted to the deploy role."
  value       = { policy_arn = local.access_policy, namespaces = var.eks.namespaces, mode = var.eks.mode }
}

output "security_group_id" {
  description = "Security group of the CodeBuild ENIs (no inbound). Allow it on the EKS cluster security group for 443 when the cluster restricts API sources by group."
  value       = aws_security_group.this.id
}

output "github_codebuild_readback_role_arn" {
  value = var.application_registry == "jfrog_artifactory" ? aws_iam_role.publish.arn : null
}
