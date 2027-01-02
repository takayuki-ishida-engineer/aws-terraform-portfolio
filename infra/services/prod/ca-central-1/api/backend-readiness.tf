# api:backend-ready. The stage may answer only when the private path behind it was read
# back: the VPC link is AVAILABLE and both zones have a healthy target. A link without
# traffic for 60 days becomes INACTIVE and drops requests, so an old readback is no proof.
#
# During a change of the link the old and the new one exist side by side
# (create_before_destroy). The readback names the link that the new stage uses.
#
# Evidence: API Gateway Developer Guide "Set up VPC links V2" (states PENDING, AVAILABLE,
# DELETING, FAILED, INACTIVE).

variable "backend_readback" {
  description = "Read-only readback of the private path: GetVpcLink, DescribeTargetHealth and the certificate reference. Null keeps the phase blocked."
  type = object({
    vpc_link_id             = string
    vpc_link_status         = string
    healthy_targets_by_zone = map(number)
    certificate_receipt     = string
    read_at                 = string
    evaluated_at            = string
    evidence_sha256         = string
  })
  default = null

  validation {
    condition = var.backend_readback == null ? true : try(
      contains(["AVAILABLE", "PENDING", "DELETING", "FAILED", "INACTIVE"], var.backend_readback.vpc_link_status) &&
      can(regex("^[a-z0-9]{4,32}$", var.backend_readback.vpc_link_id)) &&
      alltrue([for zone, count in var.backend_readback.healthy_targets_by_zone : contains(["cac1-az1", "cac1-az2"], zone) && count >= 0 && floor(count) == count]) &&
      timecmp(var.backend_readback.read_at, var.backend_readback.evaluated_at) <= 0 &&
      timecmp(var.backend_readback.evaluated_at, timeadd(var.backend_readback.read_at, "15m")) <= 0 &&
      can(regex("^[0-9a-f]{64}$", var.backend_readback.evidence_sha256)), false
    )
    error_message = "The readback needs a known link state, whole target counts of the two zones, an age of at most 15 minutes and the evidence digest."
  }
}

locals {
  backend_problems = var.backend_readback == null ? ["READBACK_MISSING"] : compact([
    var.backend_readback.vpc_link_status == "AVAILABLE" ? "" : "VPC_LINK_${var.backend_readback.vpc_link_status}",
    try(var.backend_readback.vpc_link_id == module.rest_private_integration["this"].vpc_link_id, true) ? "" : "OTHER_VPC_LINK",
    alltrue([for zone in ["cac1-az1", "cac1-az2"] : lookup(var.backend_readback.healthy_targets_by_zone, zone, 0) >= 1]) ? "" : "ZONE_WITHOUT_HEALTHY_TARGET",
    try(var.backend_readback.certificate_receipt == var.certificate_ref.receipt_sha256, false) ? "" : "CERTIFICATE_REFERENCE_MISSING_OR_OTHER",
    try(timecmp(var.backend_readback.evaluated_at, var.certificate_ref.not_after) < 0, false) ? "" : "CERTIFICATE_EXPIRED_OR_TIME_UNKNOWN",
  ])
}

output "backend_ready" {
  description = "Phase api:backend-ready. PATH_READY means only that the readback fits; activation stays a separate decision."
  value = {
    status               = length(local.backend_problems) == 0 ? "PATH_READY" : "BLOCKED"
    problems             = local.backend_problems
    activation_permitted = false
  }
}
