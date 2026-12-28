# Offline plan of the certificate rotation with synthetic values and a mock provider.
mock_provider "aws" {}

variables {
  scope                = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  artifact             = { s3_bucket = "project-prod-s3-artifacts", s3_key = "lambda/certificate-rotation.zip", s3_object_version = "synthetic-v1" }
  evidence_bucket_name = "project-prod-s3-evidence"
  topic_arn            = "arn:aws:sns:ca-central-1:000000000000:project-prod-sns-security"
  keys = {
    evidence   = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000004"
    operations = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000003"
    logs       = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
  }
  sections = {
    origin-client = {
      authority_arn = "arn:aws:acm-pca:ca-central-1:000000000000:certificate-authority/00000000-0000-0000-0000-000000000011"
      template_arn  = "arn:aws:acm-pca:::template/EndEntityClientAuthCertificate/V1", leaf_days = 90, region = "us-east-1", common_name = "origin-client.project-prod"
    }
    backend-client = {
      authority_arn = "arn:aws:acm-pca:ca-central-1:000000000000:certificate-authority/00000000-0000-0000-0000-000000000012"
      template_arn  = "arn:aws:acm-pca:::template/EndEntityClientAuthCertificate/V1", leaf_days = 90, region = "ca-central-1", common_name = "backend-client.project-prod"
    }
  }
}

run "schedules_wait_for_the_activation" {
  command = plan
  assert {
    condition     = alltrue([for state in values(output.configured.rule_states) : state == "DISABLED"]) && !aws_cloudwatch_metric_alarm.silent.actions_enabled
    error_message = "Nothing is issued before the activation."
  }
  assert {
    condition     = join(",", keys(aws_ssm_parameter.origin_client)) == "origin-client" && output.configured.parameter_names["backend-client"] == "/project/prod/ca-central-1/pki/backend-client-certificate-arn"
    error_message = "This module owns the origin parameter only; the backend one exists already."
  }
}

run "issuing_switching_and_deleting_are_separate" {
  command = plan
  assert {
    condition = { for duty, p in output.role_policies : duty => length([for s in jsondecode(p.policy).Statement : s.Sid
      if length(setintersection(s.Action, ["acm-pca:IssueCertificate", "acm:DeleteCertificate", "ssm:PutParameter"])) > 0]) } == {
      cert-issue = 1, cert-observe = 0, cert-retire = 1, cert-switch = 1
    }
    error_message = "Each function holds at most one of the three rights."
  }
  assert {
    condition     = one([for s in jsondecode(output.role_policies["cert-issue"].policy).Statement : s.Condition.StringEquals["acm-pca:TemplateArn"] if s.Sid == "IssueClientCertificatesOnly"]) == "arn:aws:acm-pca:::template/EndEntityClientAuthCertificate/V1"
    error_message = "The issuing role cannot create a server certificate or a CA."
  }
}

run "shared_ca_is_refused" {
  command = plan
  variables {
    sections = {
      origin-client = {
        authority_arn = "arn:aws:acm-pca:ca-central-1:000000000000:certificate-authority/00000000-0000-0000-0000-000000000011"
        template_arn  = "arn:aws:acm-pca:::template/EndEntityClientAuthCertificate/V1", leaf_days = 90, region = "us-east-1", common_name = "origin-client.project-prod"
      }
      backend-client = {
        authority_arn = "arn:aws:acm-pca:ca-central-1:000000000000:certificate-authority/00000000-0000-0000-0000-000000000011"
        template_arn  = "arn:aws:acm-pca:::template/EndEntityClientAuthCertificate/V1", leaf_days = 90, region = "ca-central-1", common_name = "backend-client.project-prod"
      }
    }
  }
  expect_failures = [var.sections]
}

run "server_template_is_refused" {
  command = plan
  variables {
    sections = {
      origin-client = {
        authority_arn = "arn:aws:acm-pca:ca-central-1:000000000000:certificate-authority/00000000-0000-0000-0000-000000000011"
        template_arn  = "arn:aws:acm-pca:::template/EndEntityServerAuthCertificate/V1", leaf_days = 90, region = "us-east-1", common_name = "origin-client.project-prod"
      }
    }
  }
  expect_failures = [var.sections]
}

run "null_omits_origin_reads" {
  command = plan
  assert {
    condition     = alltrue([for p in values(output.role_policies) : !strcontains(p.policy, "-ddb-origin-") && !strcontains(p.boundary, "-ddb-origin-")])
    error_message = "The default grants no access to origin tables."
  }
}

run "origin_reads_are_isolated" {
  command = plan
  variables {
    origin_control = {
      target            = "origin.invalid"
      boundary_arn      = "arn:aws:iam::000000000000:policy/origin"
      administrator_arn = "arn:aws:iam::000000000000:role/origin"
      sender_table_arn  = "arn:aws:dynamodb:ca-central-1:000000000000:table/sender"
      sender_key        = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000005"
      bucket            = "project-prod-s3-artifacts"
      object_key        = "lambda/control.zip"
      object_version    = "synthetic-v1"
      code_hash         = "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="
    }
  }
  assert {
    condition = alltrue([for role, p in output.role_policies :
      alltrue([for doc in [p.policy, p.boundary] :
        length([for s in jsondecode(doc).Statement : s if strcontains(jsonencode(s.Resource), "-ddb-origin-")]) == (role == "cert-switch" ? 2 : 0) &&
        alltrue([for s in jsondecode(doc).Statement :
          s.Effect == "Allow" && join(",", s.Action) == "dynamodb:GetItem" && s.Condition.Null["dynamodb:LeadingKeys"] == "false"
          if strcontains(jsonencode(s.Resource), "-ddb-origin-")
        ])
      ])
    ])
    error_message = "Only cert-switch can read the two tables with explicit keys."
  }
}
