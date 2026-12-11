resource "aws_launch_template" "nodes" {
  name_prefix            = "${var.name_prefix}-lt-"
  update_default_version = false
  network_interfaces {
    device_index                = 0
    associate_public_ip_address = false
    delete_on_termination       = true
    security_groups             = [aws_security_group.nodes.id]
  }
  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
    http_protocol_ipv6          = "disabled"
    instance_metadata_tags      = "disabled"
  }
  block_device_mappings {
    device_name = "/dev/xvda"
    ebs {
      encrypted             = true
      delete_on_termination = true
      volume_size           = var.node_group.disk_size_gib
      volume_type           = "gp3"
    }
  }
  # Provider default_tags do not reach instances and volumes launched by the
  # managed node group, so the root's default_tags are applied here explicitly.
  dynamic "tag_specifications" {
    for_each = { instance = local.node_instance_name, volume = "${local.node_instance_name}-vol" }
    content {
      resource_type = tag_specifications.key
      tags          = merge(var.default_tags, var.tags, { Name = tag_specifications.value, service = "ec2" })
    }
  }
  tags = merge(var.tags, { Name = "${var.name_prefix}-lt", service = "lt" })
}
locals {
  # Platform node group layout (variable node_group_topology). single_group keeps
  # the existing address, name and subnet list unchanged. per_az_active_active
  # keeps aws_eks_node_group.this for the first AZ and adds one group per other AZ.
  node_group_azs   = sort(distinct([for k in var.node_group.subnet_keys : var.network_reference.subnet_azs.private[k]]))
  node_group_first = local.node_group_azs[0]
  node_group_subnets_by_az = { for az in local.node_group_azs : az => [
    for k in sort(tolist(var.node_group.subnet_keys)) : var.network_reference.private_subnet_ids[k] if var.network_reference.subnet_azs.private[k] == az
  ] }
  node_group_additional_azs = var.node_group_topology == "per_az_active_active" ? { for az in slice(local.node_group_azs, 1, length(local.node_group_azs)) : az => local.node_group_subnets_by_az[az] } : {}
  # Per-AZ names follow <project>-<env>-<az>-<type>, with <az> as the zone letter.
  node_group_az_name = { for az in local.node_group_azs : az => "${var.name_prefix}-${substr(az, length(az) - 1, 1)}-ng" }
}
resource "aws_eks_node_group" "this" {
  cluster_name         = aws_eks_cluster.this.name
  node_group_name      = var.node_group_topology == "per_az_active_active" ? local.node_group_az_name[local.node_group_first] : "${var.name_prefix}-ng"
  node_role_arn        = aws_iam_role.nodes.arn
  subnet_ids           = var.node_group_topology == "per_az_active_active" ? local.node_group_subnets_by_az[local.node_group_first] : [for k in sort(tolist(var.node_group.subnet_keys)) : var.network_reference.private_subnet_ids[k]]
  ami_type             = var.node_group.ami_type
  release_version      = var.node_group.release_version
  version              = var.kubernetes_version
  instance_types       = [var.node_group.instance_type]
  capacity_type        = "ON_DEMAND"
  force_update_version = false
  launch_template {
    id      = aws_launch_template.nodes.id
    version = tostring(aws_launch_template.nodes.latest_version)
  }
  scaling_config {
    min_size     = var.node_group.min_size
    desired_size = var.node_group.desired_size
    max_size     = var.node_group.max_size
  }
  labels = var.node_group_kubernetes.labels
  dynamic "taint" {
    for_each = var.node_group_kubernetes.taints
    content {
      key    = taint.value.key
      value  = taint.value.value
      effect = taint.value.effect
    }
  }
  update_config { max_unavailable = 1 }
  node_repair_config { enabled = false }
  tags       = merge(var.tags, { Name = var.node_group_topology == "per_az_active_active" ? local.node_group_az_name[local.node_group_first] : "${var.name_prefix}-ng", service = "ng" })
  depends_on = [aws_iam_role_policy_attachment.nodes, aws_eks_addon.vpc_cni, aws_eks_addon.kube_proxy, aws_eks_access_policy_association.bootstrap, aws_vpc_security_group_ingress_rule.nodes_cluster, aws_vpc_security_group_ingress_rule.nodes_dns, aws_vpc_security_group_egress_rule.nodes_cluster, aws_vpc_security_group_egress_rule.nodes_dns, aws_vpc_security_group_egress_rule.nodes_peer_dns, aws_vpc_security_group_egress_rule.nodes_https, aws_vpc_security_group_egress_rule.nodes_https_prefix_list]
}
# Active-Active platform capacity in every additional AZ (per_az_active_active only).
# Same launch template, role, release and sizing as the first-AZ group, so losing
# one AZ leaves full platform capacity in the others. Not autoscaled by Karpenter.
resource "aws_eks_node_group" "additional_az" {
  for_each             = local.node_group_additional_azs
  cluster_name         = aws_eks_cluster.this.name
  node_group_name      = local.node_group_az_name[each.key]
  node_role_arn        = aws_iam_role.nodes.arn
  subnet_ids           = each.value
  ami_type             = var.node_group.ami_type
  release_version      = var.node_group.release_version
  version              = var.kubernetes_version
  instance_types       = [var.node_group.instance_type]
  capacity_type        = "ON_DEMAND"
  force_update_version = false
  launch_template {
    id      = aws_launch_template.nodes.id
    version = tostring(aws_launch_template.nodes.latest_version)
  }
  scaling_config {
    min_size     = var.node_group.min_size
    desired_size = var.node_group.desired_size
    max_size     = var.node_group.max_size
  }
  labels = var.node_group_kubernetes.labels
  dynamic "taint" {
    for_each = var.node_group_kubernetes.taints
    content {
      key    = taint.value.key
      value  = taint.value.value
      effect = taint.value.effect
    }
  }
  update_config { max_unavailable = 1 }
  node_repair_config { enabled = false }
  tags       = merge(var.tags, { Name = local.node_group_az_name[each.key], service = "ng" })
  depends_on = [aws_iam_role_policy_attachment.nodes, aws_eks_addon.vpc_cni, aws_eks_addon.kube_proxy, aws_eks_access_policy_association.bootstrap, aws_vpc_security_group_ingress_rule.nodes_cluster, aws_vpc_security_group_ingress_rule.nodes_dns, aws_vpc_security_group_egress_rule.nodes_cluster, aws_vpc_security_group_egress_rule.nodes_dns, aws_vpc_security_group_egress_rule.nodes_peer_dns, aws_vpc_security_group_egress_rule.nodes_https, aws_vpc_security_group_egress_rule.nodes_https_prefix_list]
}
