# Pre-implementation (local branch asset): AZ-local EKS managed node groups.
#
# Architecture 02 "Managed Node Group / AZ-local ASG": an EKS managed node group
# owns one Auto Scaling group spanning its subnets. Giving each AZ its own group
# keeps every ASG inside one AZ, which (EKS Best Practices Guide, "Cluster
# Autoscaling" and "Running highly-available applications") is what zone-aware
# scaling and EBS-backed stateful workloads need, and an AZ failure leaves the other
# groups unchanged. Application workers are provisioned by Karpenter; this module is
# for always-on system or stateful pools beside the eks_platform group, which stays
# unchanged (Core module, closure-pinned).
#
# Hardening copied from eks_platform's launch template: IMDSv2 only with hop limit 1,
# no public IP, encrypted gp3 root volume, the existing node security group.

locals {
  azs        = sort(keys(var.subnet_ids_by_az))
  az_letter  = { for az in local.azs : az => substr(az, length(az) - 1, 1) }
  group_name = { for az in local.azs : az => "${var.name_prefix}-${local.az_letter[az]}-ng-${var.purpose}" }
  lt_name    = "${var.name_prefix}-lt-${var.purpose}"
  node_name  = "${var.name_prefix}-ec2-${var.purpose}"
}

resource "aws_launch_template" "this" {
  name_prefix            = "${local.lt_name}-"
  update_default_version = false

  network_interfaces {
    device_index                = 0
    associate_public_ip_address = false
    delete_on_termination       = true
    security_groups             = [var.node_security_group_id]
  }

  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
    http_protocol_ipv6          = "disabled"
    instance_metadata_tags      = "disabled"
  }

  block_device_mappings {
    device_name = startswith(var.node_pool.ami_type, "BOTTLEROCKET") ? "/dev/xvdb" : "/dev/xvda"
    ebs {
      encrypted             = true
      kms_key_id            = var.ebs_kms_key_arn
      delete_on_termination = true
      volume_size           = var.node_pool.disk_size_gib
      volume_type           = "gp3"
    }
  }

  dynamic "tag_specifications" {
    for_each = { instance = local.node_name, volume = "${local.node_name}-vol" }
    content {
      resource_type = tag_specifications.key
      tags          = merge(var.default_tags, var.tags, { Name = tag_specifications.value, service = "ec2" })
    }
  }

  tags = merge(var.tags, { Name = local.lt_name, service = "lt" })
}

resource "aws_eks_node_group" "this" {
  for_each = var.subnet_ids_by_az

  cluster_name         = var.cluster_name
  node_group_name      = local.group_name[each.key]
  node_role_arn        = var.node_role_arn
  subnet_ids           = sort(each.value)
  ami_type             = var.node_pool.ami_type
  release_version      = var.node_pool.release_version
  version              = var.kubernetes_version
  instance_types       = var.node_pool.instance_types
  capacity_type        = var.node_pool.capacity_type
  force_update_version = false

  launch_template {
    id      = aws_launch_template.this.id
    version = tostring(aws_launch_template.this.latest_version)
  }

  scaling_config {
    min_size     = var.node_pool.min_size
    desired_size = var.node_pool.desired_size
    max_size     = var.node_pool.max_size
  }

  labels = merge(var.kubernetes_labels, { "topology.portfolio/node-pool" = var.purpose })

  dynamic "taint" {
    for_each = var.kubernetes_taints
    content {
      key    = taint.value.key
      value  = taint.value.value
      effect = taint.value.effect
    }
  }

  update_config { max_unavailable = 1 }
  node_repair_config { enabled = var.node_repair }

  tags = merge(var.tags, { Name = local.group_name[each.key], service = "ng" })

  lifecycle {
    # The cluster autoscaler or an operator may change desired_size; Terraform keeps
    # min and max (eks_platform keeps desired_size managed; here pools are expected
    # to be resized at run time).
    ignore_changes = [scaling_config[0].desired_size]
  }
}
