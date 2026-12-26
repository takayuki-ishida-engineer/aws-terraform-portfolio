output "groups" {
  description = "Kubernetes group by purpose. No access policy is associated here."
  value       = { for name, entry in aws_eks_access_entry.this : name => one(entry.kubernetes_groups) }
}
