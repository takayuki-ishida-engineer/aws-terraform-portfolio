output "authority_arns" {
  description = "Issuing CA per section."
  value       = { for k, ca in aws_acmpca_certificate_authority.this : k => ca.arn }
}

output "issuing_rules" {
  description = "Only allowed end-entity template, leaf lifetime, Region of the ACM certificate and the one consumer that trusts the CA."
  value = { for k, ca in aws_acmpca_certificate_authority.this : k => {
    certificate_authority_arn = ca.arn
    template_arn              = "arn:aws:acm-pca:::template/EndEntityClientAuthCertificate/V1"
    leaf_days                 = 90
    region                    = local.rules[k].region
    consumer                  = local.rules[k].consumer
  } }
}

output "truststore" {
  description = "Object and version for the mutual TLS domain of the api root."
  value       = one([for o in aws_s3_object.truststore : { uri = "s3://${o.bucket}/${o.key}", version = o.version_id }])
}
