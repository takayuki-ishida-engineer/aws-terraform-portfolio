# Local Source candidate. Binary, plugin, source AMI and signed package approvals
# are established outside this file before a separately authorized build.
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

variable "ami_name" { type = string }
variable "subnet_id" { type = string }
variable "security_group_id" { type = string }
variable "instance_type" { type = string }
variable "instance_profile" { type = string }
variable "kms_key_id" { type = string }
variable "ssh_username" { type = string }
variable "input_directory" { type = string }

variable "manifest_sha256" {
  type = string
  validation {
    condition     = can(regex("^[a-f0-9]{64}$", var.manifest_sha256))
    error_message = "The independently approved patch manifest SHA-256 is required."
  }
}

source "amazon-ebs" "private_service" {
  region                      = var.region
  source_ami                  = var.source_ami
  subnet_id                   = var.subnet_id
  security_group_id           = var.security_group_id
  associate_public_ip_address = false
  instance_type               = var.instance_type
  iam_instance_profile        = var.instance_profile
  ssh_interface               = "session_manager"
  ssh_username                = var.ssh_username
  ami_name                    = var.ami_name
  encrypt_boot                = true
  kms_key_id                  = var.kms_key_id
  imds_support                = "v2.0"

  source_ami_filter {
    filters = {
      architecture          = "x86_64"
      root-device-type       = "ebs"
      virtualization-type    = "hvm"
    }
    owners      = [var.source_ami_owner]
    most_recent = false
  }

  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }
}

build {
  sources = ["source.amazon-ebs.private_service"]

  provisioner "shell" {
    inline = ["umask 077", "mkdir -m 0700 /var/tmp/approved-rpms"]
  }

  provisioner "file" {
    source      = "${var.input_directory}/"
    destination = "/var/tmp/approved-rpms/"
  }

  provisioner "file" {
    source      = "${path.root}/../ansible/prepare-ec2-service.yml"
    destination = "/var/tmp/approved-rpms/prepare-ec2-service.yml"
  }

  # Pass 7: baseline hardening (ansible/harden-al2023.yml) after the signed RPM set.
  provisioner "file" {
    source      = "${path.root}/../ansible/harden-al2023.yml"
    destination = "/var/tmp/approved-rpms/harden-al2023.yml"
  }

  provisioner "shell" {
    inline = [
      "set -eu",
      "cd /var/tmp/approved-rpms",
      "printf '%s  image-patch.json\n' '${var.manifest_sha256}' | sha256sum --check --strict",
      "ansible-playbook -i localhost, -c local prepare-ec2-service.yml --extra-vars @image-patch.json",
      "ansible-playbook -i localhost, -c local harden-al2023.yml",
      "cd /",
      "rm -r /var/tmp/approved-rpms",
    ]
  }
}
