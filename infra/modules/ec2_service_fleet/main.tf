# Private EC2 service fleet of PROD and the recovery alarms of standalone hosts. The
# fixture-only ec2_asg_service module stays unchanged.
#
# The tag response = isolate marks the instances that the threat response may isolate. It
# keeps at least minimum_healthy_peers others, so the fleet needs three instances for an
# automatic containment; with two a person decides. A load balancer drains an instance before
# the standby is reached. The response waits two minutes for that and otherwise stops, so
# every target group must release an instance within 60 seconds.
#
# A failed instance of the group is replaced. A standalone host is recovered on new hardware
# by CloudWatch (runbook RB-06). Images change only through a new launch template version
# and the approved refresh (runbook RB-16).
#
# Evidence: EC2 User Guide "Configure the instance metadata service", "Recover your
# instance"; EC2 Auto Scaling User Guide "Required key policy for use with encrypted
# volumes" (the service-linked role must be named in the data key) and "Temporarily remove
# instances from your Auto Scaling group" (300 seconds by default before the standby).

locals {
  prefix = "${var.scope.project}-${var.scope.environment}"
  name   = "${local.prefix}-asg-${var.purpose}"
  role   = "${local.prefix}-role-${var.purpose}"
  tags   = { Name = "${local.prefix}-ec2-${var.purpose}", project = var.scope.project, env = var.scope.environment, managed = "terraform", service = "ec2", response = "isolate", backup = "none", patch-group = "${local.prefix}-${var.purpose}" }
}

resource "aws_iam_role" "instance" {
  name                 = local.role
  max_session_duration = 3600
  permissions_boundary = var.permissions_boundary_arn
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "ec2.amazonaws.com" } }]
  })
  tags = { Name = local.role, service = "role" }
}

resource "aws_iam_role_policy_attachment" "session_manager" {
  role       = aws_iam_role.instance.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_role_policy" "service" {
  for_each = var.service_statements == null ? {} : { this = var.service_statements }
  name     = "${local.prefix}-policy-${var.purpose}"
  role     = aws_iam_role.instance.id
  policy   = jsonencode({ Version = "2012-10-17", Statement = jsondecode(each.value) })
}

resource "aws_iam_instance_profile" "instance" {
  name = local.role
  role = aws_iam_role.instance.name
  tags = { Name = local.role, service = "profile" }
}

resource "aws_launch_template" "this" {
  name                                 = "${local.prefix}-lt-${var.purpose}"
  description                          = "Reviewed image ${var.image.id}, evidence ${var.image.evidence_sha256}"
  image_id                             = var.image.id
  instance_type                        = var.instance_type
  update_default_version               = false
  instance_initiated_shutdown_behavior = "terminate"
  iam_instance_profile {
    arn = aws_iam_instance_profile.instance.arn
  }
  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
    http_protocol_ipv6          = "disabled"
    instance_metadata_tags      = "disabled"
  }
  network_interfaces {
    device_index                = 0
    associate_public_ip_address = false
    delete_on_termination       = true
    security_groups             = sort(tolist(var.network.security_group_ids))
  }
  block_device_mappings {
    device_name = var.image.root_device_name
    ebs {
      volume_type           = "gp3"
      volume_size           = var.root_volume_gib
      encrypted             = true
      kms_key_id            = var.data_key_arn
      delete_on_termination = true
    }
  }
  monitoring {
    enabled = true
  }
  dynamic "tag_specifications" {
    for_each = toset(["instance", "volume"])
    content {
      resource_type = tag_specifications.value
      tags          = local.tags
    }
  }
  tags = { Name = "${local.prefix}-lt-${var.purpose}", service = "lt" }
}

data "aws_lb_target_group" "serving" {
  for_each = var.target_group_arns
  arn      = each.value

  lifecycle {
    postcondition {
      condition     = try(tonumber(self.deregistration_delay) <= 60, false)
      error_message = "The deregistration delay of a target group must be known and at most 60 seconds. With the default of 300 seconds an isolation stops before the standby."
    }
  }
}

resource "aws_autoscaling_group" "this" {
  name                      = local.name
  min_size                  = var.size.minimum
  max_size                  = var.size.maximum
  desired_capacity          = var.size.minimum
  vpc_zone_identifier       = sort(tolist(var.network.private_subnet_ids))
  health_check_type         = length(var.target_group_arns) == 0 ? "EC2" : "ELB"
  health_check_grace_period = 300
  default_instance_warmup   = 180
  target_group_arns         = sort(tolist(var.target_group_arns))
  max_instance_lifetime     = 2592000
  termination_policies      = ["OldestLaunchTemplate", "ClosestToNextInstanceHour"]
  launch_template {
    id      = aws_launch_template.this.id
    version = tostring(var.launch_template_version)
  }
  dynamic "tag" {
    for_each = local.tags
    content {
      key                 = tag.key
      value               = tag.value
      propagate_at_launch = false # the launch template already sets them
    }
  }

  lifecycle {
    ignore_changes = [desired_capacity]
  }
}

resource "aws_cloudwatch_metric_alarm" "recover" {
  for_each            = var.standalone_instance_ids
  alarm_name          = "${local.prefix}-alarm-recover-${each.key}"
  alarm_description   = "RB-06: system status check failed. CloudWatch recovers the instance on other hardware once."
  namespace           = "AWS/EC2"
  metric_name         = "StatusCheckFailed_System"
  dimensions          = { InstanceId = each.value }
  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 3
  threshold           = 0
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "missing"
  alarm_actions       = concat(["arn:aws:automate:${var.scope.region}:ec2:recover"], var.notification_topic_arn == null ? [] : [var.notification_topic_arn])
  tags                = { Name = "${local.prefix}-alarm-recover-${each.key}", service = "alarm" }
}
