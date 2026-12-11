output "addon_arn" {
  description = "ARN of the amazon-cloudwatch-observability add-on."
  value       = aws_eks_addon.this.arn
}

output "agent_role_arn" {
  description = "Pod Identity role used by amazon-cloudwatch/cloudwatch-agent."
  value       = aws_iam_role.agent.arn
}

output "instrumentation_annotations" {
  description = "Documented Pod template annotations for Application Signals auto-instrumentation (value \"true\")."
  value = {
    java   = "instrumentation.opentelemetry.io/inject-java"
    python = "instrumentation.opentelemetry.io/inject-python"
    dotnet = "instrumentation.opentelemetry.io/inject-dotnet"
    nodejs = "instrumentation.opentelemetry.io/inject-nodejs"
  }
}
