variable "expected_scope" {
  description = "Explicit workload scope; the root restricts the provider account and Region."
  type        = object({ environment = string, partition = string, region = string, account_id = string })
  nullable    = false
  validation {
    condition     = contains(["dev", "stg", "prod"], var.expected_scope.environment) && var.expected_scope.partition == "aws" && var.expected_scope.region == "ca-central-1" && can(regex("^[0-9]{12}$", var.expected_scope.account_id))
    error_message = "Expected scope must identify dev/stg/prod, aws, ca-central-1 and an explicit 12-digit account."
  }
}

variable "name_prefix" {
  description = "Required <project>-<env> naming prefix."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,18}[a-z0-9]$", var.name_prefix))
    error_message = "name_prefix must be 2-20 lowercase letters, digits or hyphens."
  }
}

variable "purpose" {
  description = "Abbreviated purpose of this node pool, used in every name (<prefix>-<az>-ng-<purpose>), for example sys or data. It must differ from the eks_platform group (<prefix>-ng)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[a-z][a-z0-9]{1,9}$", var.purpose))
    error_message = "purpose must be 2-10 lowercase letters or digits, starting with a letter."
  }
}

variable "cluster_name" {
  description = "Existing EKS cluster name (eks_platform output cluster_name)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^[0-9A-Za-z][A-Za-z0-9_-]{0,99}$", var.cluster_name))
    error_message = "cluster_name must be a valid EKS cluster name."
  }
}

variable "kubernetes_version" {
  description = "Kubernetes minor version of the node groups; must equal the cluster version (eks_platform kubernetes_version)."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^1\\.[0-9]{2}$", var.kubernetes_version))
    error_message = "kubernetes_version must be a 1.NN minor version."
  }
}

variable "node_role_arn" {
  description = "Existing EKS node role ARN (eks_platform output role_arns.nodes). Its EC2_LINUX access entry already exists through the platform node group."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^arn:aws:iam::${var.expected_scope.account_id}:role/([A-Za-z0-9_+=,.@-]+/)*[A-Za-z0-9_+=,.@-]{1,64}$", var.node_role_arn))
    error_message = "node_role_arn must be a same-account IAM role ARN."
  }
}

variable "node_security_group_id" {
  description = "Existing node security group (eks_platform output security_group_ids.nodes). The groups reuse the hardened platform node rules; no new ingress is opened."
  type        = string
  nullable    = false
  validation {
    condition     = can(regex("^sg-([0-9a-f]{8}|[0-9a-f]{17})$", var.node_security_group_id))
    error_message = "node_security_group_id must be a security group ID."
  }
}

variable "subnet_ids_by_az" {
  description = "Private subnet IDs per Availability Zone (network outputs). One managed node group, and therefore one Auto Scaling group, is created per AZ, so each ASG stays AZ-local."
  type        = map(list(string))
  nullable    = false
  validation {
    condition = length(var.subnet_ids_by_az) > 0 && alltrue([for az, ids in var.subnet_ids_by_az :
      can(regex("^${var.expected_scope.region}[a-z]$", az)) && length(ids) > 0 && alltrue([for id in ids : can(regex("^subnet-([0-9a-f]{8}|[0-9a-f]{17})$", id))])
    ])
    error_message = "subnet_ids_by_az needs at least one Region AZ, each with one or more subnet IDs."
  }
  validation {
    condition     = length(distinct(flatten(values(var.subnet_ids_by_az)))) == length(flatten(values(var.subnet_ids_by_az)))
    error_message = "A subnet may belong to only one AZ entry."
  }
}

variable "node_pool" {
  description = "Node pool sizing per AZ group. Every AZ gets the same min/desired/max, so losing one AZ leaves the others at full capacity."
  type = object({
    ami_type        = optional(string, "AL2023_x86_64_STANDARD")
    release_version = optional(string)
    instance_types  = list(string)
    capacity_type   = optional(string, "ON_DEMAND")
    disk_size_gib   = optional(number, 50)
    min_size        = number
    desired_size    = number
    max_size        = number
  })
  nullable = false
  validation {
    condition     = contains(["AL2023_x86_64_STANDARD", "AL2023_ARM_64_STANDARD", "BOTTLEROCKET_x86_64", "BOTTLEROCKET_ARM_64"], var.node_pool.ami_type)
    error_message = "ami_type must be an AL2023 or Bottlerocket managed node AMI type."
  }
  validation {
    condition     = length(var.node_pool.instance_types) > 0 && length(var.node_pool.instance_types) <= 10 && alltrue([for t in var.node_pool.instance_types : can(regex("^[a-z][a-z0-9-]*\\.[a-z0-9]+$", t))])
    error_message = "instance_types needs 1-10 EC2 instance type names."
  }
  validation {
    condition     = contains(["ON_DEMAND", "SPOT"], var.node_pool.capacity_type)
    error_message = "capacity_type must be ON_DEMAND or SPOT."
  }
  validation {
    condition     = var.node_pool.disk_size_gib >= 20 && var.node_pool.disk_size_gib <= 1000 && floor(var.node_pool.disk_size_gib) == var.node_pool.disk_size_gib
    error_message = "disk_size_gib must be a whole number from 20 to 1000."
  }
  validation {
    condition     = alltrue([for size in [var.node_pool.min_size, var.node_pool.desired_size, var.node_pool.max_size] : floor(size) == size]) && var.node_pool.min_size >= 0 && var.node_pool.min_size <= var.node_pool.desired_size && var.node_pool.desired_size <= var.node_pool.max_size && var.node_pool.max_size >= 1 && var.node_pool.max_size <= 100
    error_message = "Sizing must satisfy 0 <= min <= desired <= max, 1 <= max <= 100."
  }
  validation {
    condition     = can(regex("^[0-9A-Za-z._-]{1,64}$", var.node_pool.release_version))
    error_message = "release_version must be an explicit AMI release version string."
  }
}

variable "ebs_kms_key_arn" {
  description = "Optional customer managed KMS key for node root volumes. null (Module Default) uses the account's EBS default encryption key; volumes are always encrypted."
  type        = string
  default     = null
  validation {
    condition     = var.ebs_kms_key_arn == null || can(regex("^arn:aws:kms:ca-central-1:${var.expected_scope.account_id}:key/[0-9a-f-]{36}$", var.ebs_kms_key_arn))
    error_message = "ebs_kms_key_arn must be null or a same-account ca-central-1 KMS key ARN."
  }
}

variable "kubernetes_labels" {
  description = "Kubernetes labels on every node of the pool (for example a role label that Karpenter NodePools avoid)."
  type        = map(string)
  default     = {}
  nullable    = false
  validation {
    condition = alltrue([for k, v in var.kubernetes_labels :
      can(regex("^([a-z0-9]([-a-z0-9]*[a-z0-9])?(\\.[a-z0-9]([-a-z0-9]*[a-z0-9])?)*/)?[A-Za-z0-9]([-A-Za-z0-9_.]{0,61}[A-Za-z0-9])?$", k)) &&
      !can(regex("^([^/]*\\.)?(kubernetes\\.io|k8s\\.io|eks\\.amazonaws\\.com)/", k)) &&
      can(regex("^([A-Za-z0-9]([-A-Za-z0-9_.]{0,61}[A-Za-z0-9])?)?$", v))
    ])
    error_message = "Labels need valid keys outside the reserved kubernetes.io, k8s.io and eks.amazonaws.com prefixes and valid values."
  }
}

variable "kubernetes_taints" {
  description = "Kubernetes taints on every node of the pool (at most 50)."
  type        = list(object({ key = string, value = optional(string), effect = string }))
  default     = []
  nullable    = false
  validation {
    condition = length(var.kubernetes_taints) <= 50 && alltrue([for t in var.kubernetes_taints :
      contains(["NO_SCHEDULE", "NO_EXECUTE", "PREFER_NO_SCHEDULE"], t.effect) &&
      can(regex("^([a-z0-9]([-a-z0-9]*[a-z0-9])?(\\.[a-z0-9]([-a-z0-9]*[a-z0-9])?)*/)?[A-Za-z0-9]([-A-Za-z0-9_.]{0,61}[A-Za-z0-9])?$", t.key))
    ])
    error_message = "Taints need valid keys and NO_SCHEDULE, NO_EXECUTE or PREFER_NO_SCHEDULE (at most 50)."
  }
}

variable "node_repair" {
  description = "EKS node auto repair. Module Default false (DEV); STG/PROD set true so unhealthy nodes are replaced without operator action."
  type        = bool
  default     = false
  nullable    = false
}

variable "default_tags" {
  description = "The root provider default_tags, applied explicitly to instances and volumes, which provider default_tags do not reach."
  type        = map(string)
  default     = {}
  nullable    = false
}

variable "tags" {
  description = "Additional resource tags."
  type        = map(string)
  default     = {}
  nullable    = false
}
