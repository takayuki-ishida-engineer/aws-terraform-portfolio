variable "scope" {
  description = "Owning scope from the context module. Not authentication: the root restricts its provider."
  type        = object({ project = string, environment = string, partition = string, account_id = string, region = string })
  nullable    = false
  validation {
    condition     = var.scope.partition == "aws" && contains(["dev", "stg", "prod"], var.scope.environment) && can(regex("^[a-z]([a-z0-9-]{0,8}[a-z0-9])?$", var.scope.project)) && can(regex("^[0-9]{12}$", var.scope.account_id)) && can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]$", var.scope.region))
    error_message = "scope needs partition aws, environment dev, stg or prod, a project token, a 12-digit account ID and a Region name."
  }
}

variable "group" {
  description = "Own Auto Scaling group: name, tags of its readback, the floor of its minimum and the ceiling of its maximum."
  type        = object({ name = string, tag_keys = set(string), floor = number, ceiling = number })
  nullable    = false
  validation {
    condition     = startswith(var.group.name, "${var.scope.project}-${var.scope.environment}-asg-") && length([for key in var.group.tag_keys : key if startswith(key, "eks:") || startswith(key, "karpenter.") || startswith(key, "kubernetes.io/") || startswith(key, "k8s.io/")]) == 0
    error_message = "Only an own group of the project may be scheduled, never a group of EKS or Karpenter."
  }
  validation {
    condition     = var.group.floor >= (var.scope.environment == "prod" ? 2 : 1) && var.group.ceiling > var.group.floor
    error_message = "PROD keeps at least two instances, and the ceiling leaves room for a replacement."
  }
}

variable "schedules" {
  description = "Schedules by name: Unix cron expression, IANA time zone and the new limits. A pair of schedules raises and lowers the limits."
  type        = map(object({ recurrence = string, time_zone = optional(string, "America/Toronto"), minimum = number, maximum = number }))
  nullable    = false
  validation {
    condition     = length(var.schedules) >= 2 && alltrue([for name, s in var.schedules : can(regex("^[a-z][a-z0-9-]{1,20}$", name)) && length(split(" ", s.recurrence)) == 5 && can(regex("^[A-Za-z]+(/[A-Za-z_]+)+$", s.time_zone))])
    error_message = "schedules needs at least a raising and a lowering entry with a five-field cron expression and an IANA time zone."
  }
  validation {
    condition     = alltrue([for s in values(var.schedules) : s.minimum >= var.group.floor && s.maximum <= var.group.ceiling && s.minimum < s.maximum && floor(s.minimum) == s.minimum && floor(s.maximum) == s.maximum])
    error_message = "A schedule stays between floor and ceiling. Zero or -1 is refused, because the group would lose its limits."
  }
}
