# One issuing CA per TLS section, below the workload root CA of the private_ca module.
# A certificate of one section is worthless in the others, because each consumer trusts
# only the CA of its section:
#
#   origin-client   CloudFront proves itself to the Regional API domain (truststore)
#   backend-client  API Gateway proves itself to the mesh ingress gateway (CA and pins)
#
# The third section, workloads inside the mesh, keeps the subordinate CA of the private_ca
# module with its own issuer role.
#
# The path length 0 of the issuing certificate forbids a further CA below it. The issuing
# role may use one end-entity template (output issuing_rules). The API Gateway truststore
# asks no revocation service, so revocation means: leaf lifetimes of 90 days, and in an
# emergency a new truststore version without the CA.
#
# Cost factor: each CA has a monthly price.
#
# Evidence: AWS Private CA User Guide "Certificate templates" (SubordinateCACertificate_
# PathLen0/V1, EndEntityClientAuthCertificate/V1); API Gateway Developer Guide
# "Mutual TLS for a REST API" (truststore object with a version, no CRL or OCSP check).

locals {
  prefix = "${var.scope.project}-${var.scope.environment}"
  rules = {
    origin-client  = { region = "us-east-1", consumer = "Regional API domain truststore" }
    backend-client = { region = var.scope.region, consumer = "Istio ingress gateway caCertCredentialName and SPKI pins" }
  }
}

resource "aws_acmpca_certificate_authority" "this" {
  for_each                        = var.authorities
  type                            = "SUBORDINATE"
  usage_mode                      = "GENERAL_PURPOSE"
  permanent_deletion_time_in_days = 30

  certificate_authority_configuration {
    key_algorithm     = "RSA_2048"
    signing_algorithm = "SHA256WITHRSA"
    subject {
      organization = each.value.organization
      common_name  = each.value.common_name
    }
  }
  tags = { Name = "${local.prefix}-pca-${each.key}", service = "pca" }

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_acmpca_certificate" "this" {
  for_each                    = aws_acmpca_certificate_authority.this
  certificate_authority_arn   = var.root_ca_arn
  certificate_signing_request = each.value.certificate_signing_request
  signing_algorithm           = "SHA256WITHRSA"
  template_arn                = "arn:aws:acm-pca:::template/SubordinateCACertificate_PathLen0/V1"
  validity {
    type  = "DAYS"
    value = var.authorities[each.key].validity_days
  }

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_acmpca_certificate_authority_certificate" "this" {
  for_each                  = aws_acmpca_certificate_authority.this
  certificate_authority_arn = each.value.arn
  certificate               = aws_acmpca_certificate.this[each.key].certificate
  certificate_chain         = aws_acmpca_certificate.this[each.key].certificate_chain
}

# Public CA certificates only. A new object version is a trust change: the api root names
# the version, so nothing is trusted before the reviewed change of that root.
resource "aws_s3_object" "truststore" {
  for_each               = var.truststore == null ? {} : { origin-client = var.truststore }
  bucket                 = each.value.bucket_name
  key                    = "truststore.pem"
  content                = join("\n", concat([trimspace(aws_acmpca_certificate.this[each.key].certificate)], [for pem in each.value.previous_ca_pem : trimspace(pem)], [""]))
  content_type           = "application/x-pem-file"
  server_side_encryption = "aws:kms"
  kms_key_id             = each.value.kms_key_arn
  checksum_algorithm     = "SHA256"
}
