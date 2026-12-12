# Pre-implementation pass 7 (local Source candidate, never run). Developer access host
# image: the approved signed RPM set (prepare-ec2-service.yml), baseline hardening
# (harden-al2023.yml), the CloudWatch agent and pinned developer tooling. FU A5 stays
# BLOCKED (m2a-ami-contract.json): binary, plugin, source AMI and package approvals,
# and the build itself, are separate authorized steps. The build runs only in a
# private subnet through Session Manager (no SSH key, no public IP).
packer {
  required_version = "= 1.16.2"
  required_plugins {
    amazon = {
      source  = "github.com/hashicorp/amazon"
      version = "= 1.8.4"
    }
  }
}

variable "region" {
  type = string
  validation {
    condition     = can(regex("^[a-z]{2}(-[a-z0-9]+)+-[0-9]+$", var.region))
    error_message = "An approved AWS Region is required."
  }
}

variable "environment" {
  type = string
  validation {
    condition     = contains(["dev", "stg", "prod"], var.environment)
    error_message = "environment must be dev, stg or prod."
  }
}

variable "project" {
  type = string
  validation {
    condition     = can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.project))
    error_message = "project follows the root project rule."
  }
}

variable "source_ami" {
  type = string
  validation {
    condition     = can(regex("^ami-[0-9a-f]{17}$", var.source_ami))
    error_message = "An exact reviewed source AMI is required."
  }
}

variable "source_ami_owner" {
  type = string
  validation {
    condition     = can(regex("^[0-9]{12}$", var.source_ami_owner))
    error_message = "The verified source AMI owner account is required."
  }
}

variable "subnet_id" { type = string }
variable "security_group_id" { type = string }
variable "instance_profile" { type = string }
variable "kms_key_id" { type = string }
variable "ssh_username" { type = string }
variable "rpm_directory" { type = string }
variable "tools_directory" { type = string }

variable "instance_type" {
  type    = string
  default = "t3.small"
}

variable "manifest_sha256" {
  type = string
  validation {
    condition     = can(regex("^[a-f0-9]{64}$", var.manifest_sha256))
    error_message = "The independently approved patch manifest SHA-256 is required."
  }
}

locals {
  # <project>-<env>-ami-<purpose>-<UTC timestamp>: AMI names must be unique per account
  # and region, so the build timestamp is the documented generated suffix.
  ami_name  = "${var.project}-${var.environment}-ami-bastion-${formatdate("YYYYMMDDhhmmss", timestamp())}"
  log_group = "/${var.project}/${var.environment}/ec2/bastion"
}

source "amazon-ebs" "developer_access" {
  region                      = var.region
  source_ami                  = var.source_ami
  subnet_id                   = var.subnet_id
  security_group_id           = var.security_group_id
  associate_public_ip_address = false
  instance_type               = var.instance_type
  iam_instance_profile        = var.instance_profile
  ssh_interface               = "session_manager"
  ssh_username                = var.ssh_username
  ami_name                    = local.ami_name
  encrypt_boot                = true
  kms_key_id                  = var.kms_key_id
  imds_support                = "v2.0"

  source_ami_filter {
    filters = {
      architecture        = "x86_64"
      root-device-type    = "ebs"
      virtualization-type = "hvm"
    }
    owners      = [var.source_ami_owner]
    most_recent = false
  }

  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }

  tags = {
    Name    = local.ami_name
    project = var.project
    env     = var.environment
    service = "ami"
    managed = "packer"
  }
}

build {
  sources = ["source.amazon-ebs.developer_access"]

  provisioner "shell" {
    inline = ["umask 077", "mkdir -m 0700 /var/tmp/approved-rpms /var/tmp/approved-tools /var/tmp/playbooks"]
  }

  provisioner "file" {
    source      = "${var.rpm_directory}/"
    destination = "/var/tmp/approved-rpms/"
  }

  provisioner "file" {
    source      = "${var.tools_directory}/"
    destination = "/var/tmp/approved-tools/"
  }

  provisioner "file" {
    source      = "${path.root}/../ansible/"
    destination = "/var/tmp/playbooks/"
  }

  provisioner "shell" {
    inline = [
      "set -eu",
      "cd /var/tmp/playbooks",
      "printf '%s  /var/tmp/approved-rpms/image-patch.json\n' '${var.manifest_sha256}' | sha256sum --check --strict",
      "ansible-playbook -i localhost, -c local prepare-ec2-service.yml --extra-vars @/var/tmp/approved-rpms/image-patch.json",
      "ansible-playbook -i localhost, -c local cloudwatch-agent.yml --extra-vars cloudwatch_log_group=${local.log_group}",
      "ansible-playbook -i localhost, -c local developer-tools.yml",
      "ansible-playbook -i localhost, -c local harden-al2023.yml",
      "cd /",
      "rm -r /var/tmp/approved-rpms /var/tmp/approved-tools /var/tmp/playbooks",
    ]
  }
}
