# Pre-implementation native test candidate (not run). Mock provider only; synthetic
# account 000000000000.
mock_provider "aws" {}

variables {
  expected_scope   = { environment = "dev", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  name_prefix      = "test-dev"
  cluster_name     = "test-dev-eks"
  privateca_issuer = { ca_arn = "arn:aws:acm-pca:ca-central-1:000000000000:certificate-authority/00000000-0000-0000-0000-000000000001" }
  policy_controller = {
    repository_names = ["test-dev-ecr-sample-api"]
  }
}

run "roles_and_bindings" {
  command = plan

  assert {
    condition     = length(aws_iam_role.this) == 2 && aws_iam_role.this["privateca-issuer"].name == "test-dev-role-privateca-issuer"
    error_message = "Only configured add-ons get a role named <prefix>-role-<addon>."
  }
  assert {
    condition     = jsondecode(aws_iam_role.this["policy-controller"].assume_role_policy).Statement[0].Condition.StringEquals["aws:RequestTag/kubernetes-namespace"] == "cosign-system"
    error_message = "The trust is bound to the add-on namespace."
  }
  assert {
    condition     = jsondecode(aws_iam_role_policy.this["privateca-issuer"].policy).Statement[1].Condition.ArnLike["acm-pca:TemplateArn"][0] == "arn:aws:acm-pca:::template/EndEntityCertificate/V1"
    error_message = "Issuance is limited to end-entity certificates."
  }
}

run "rejects_foreign_ca" {
  command = plan
  variables {
    privateca_issuer = { ca_arn = "arn:aws:acm-pca:ca-central-1:111111111111:certificate-authority/00000000-0000-0000-0000-000000000001" }
  }
  expect_failures = [var.privateca_issuer]
}
