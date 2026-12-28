# gate purpose_candidates.tf length(var.new_purposes) == 0
# gate purpose_candidates.tf var.registry_key_ref == null
# gate delivery.tf var.delivery == null
# Offline plan behind the gates: the repository of the application, its key and its delivery. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {}

override_resource {
  target          = module.new_repositories["application"].aws_ecr_repository.this
  override_during = plan
  values = {
    arn            = "arn:aws:ecr:ca-central-1:111111111111:repository/project-prod-ecr-synthetic-app"
    region         = "ca-central-1"
    registry_id    = "111111111111"
    repository_url = "111111111111.dkr.ecr.ca-central-1.amazonaws.com/project-prod-ecr-synthetic-app"
  }
}

override_resource {
  target          = module.repositories.aws_ecr_repository.this["istio-pilot"]
  override_during = plan
  values = {
    arn            = "arn:aws:ecr:ca-central-1:111111111111:repository/project-prod-ecr-istio-pilot"
    region         = "ca-central-1"
    registry_id    = "111111111111"
    repository_url = "111111111111.dkr.ecr.ca-central-1.amazonaws.com/project-prod-ecr-istio-pilot"
  }
}
override_resource {
  target          = module.repositories.aws_ecr_repository.this["istio-proxy"]
  override_during = plan
  values = {
    arn            = "arn:aws:ecr:ca-central-1:111111111111:repository/project-prod-ecr-istio-proxy"
    region         = "ca-central-1"
    registry_id    = "111111111111"
    repository_url = "111111111111.dkr.ecr.ca-central-1.amazonaws.com/project-prod-ecr-istio-proxy"
  }
}
override_resource {
  target          = module.repositories.aws_ecr_repository.this["lbc"]
  override_during = plan
  values = {
    arn            = "arn:aws:ecr:ca-central-1:111111111111:repository/project-prod-ecr-lbc"
    region         = "ca-central-1"
    registry_id    = "111111111111"
    repository_url = "111111111111.dkr.ecr.ca-central-1.amazonaws.com/project-prod-ecr-lbc"
  }
}

variables {
  project                        = "project"
  aws_account_id                 = "111111111111"
  w1_consumer_scope              = { project = "project", account_id = "111111111111" }
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "amazon_ecr", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a" } }
  selection_receipt_candidate    = { edge = "E104", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "b8ca0286b2a1ddd7ab7387c66a257c412729b6c12c631f07143a094edfedb76a", payload_sha256 = "0b42084af1f5f68666fde42dba530a54402df113ec21624bfd20c3a7d74902e3", expires_at = "2099-12-31T23:59:59Z" }
  new_purposes                   = ["synthetic-app"]
  registry_key_ref               = { keys = { logs = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000001", alias_name = "alias/project-prod-kms-logs" }, data = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000002", alias_name = "alias/project-prod-kms-data" }, ops = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000003", alias_name = "alias/project-prod-kms-ops" }, security = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004", alias_name = "alias/project-prod-kms-security" }, backup = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000005", alias_name = "alias/project-prod-kms-backup" }, eks-secrets = { key_arn = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000006", alias_name = "alias/project-prod-kms-eks-secrets" } } }
  delivery = {
    github_oidc = {
      existing_provider_arn = "arn:aws:iam::111111111111:oidc-provider/token.actions.githubusercontent.com"
      subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
    }
    app_release_purposes    = ["synthetic-app"]
    network                 = { vpc_id = "vpc-00000000000000001", vpc_cidr = "10.40.0.0/16", subnet_ids = ["subnet-00000000000000001"] }
    eks                     = { cluster_name = "project-prod-eks", cluster_arn = "arn:aws:eks:ca-central-1:111111111111:cluster/project-prod-eks", namespaces = ["project-app"] }
    signature_identity      = { certificate_identity = "https://github.com/example-owner/example-repo/.github/workflows/image-supply-chain.yml@refs/heads/main" }
    notification_topic_arn  = "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-operations"
    ecr_repository_arns     = ["arn:aws:ecr:ca-central-1:111111111111:repository/project-prod-ecr-synthetic-app"]
    release_verify_subjects = ["repo:example-owner/example-repo:environment:release-prod"]
  }
}

run "the_application_has_its_own_repository_and_delivery" {
  command = plan
  assert {
    condition     = module.new_repositories["application"].repositories["synthetic-app"].name == "project-prod-ecr-synthetic-app" && !contains(local.mirror_repository_arns, "arn:aws:ecr:ca-central-1:111111111111:repository/project-prod-ecr-synthetic-app")
    error_message = "The mirror never writes into the repository of the application."
  }
  assert {
    condition     = module.delivery["this"].deploy_project_name == "project-prod-codebuild-deploy" && output.effective_selection_candidate.input_status.repositories == "BOUND_OFFLINE"
    error_message = "The delivery uses the repository of the reviewed purpose."
  }
}

run "a_mirrored_image_is_no_application" {
  command = plan
  variables {
    delivery = {
      github_oidc = {
        existing_provider_arn = "arn:aws:iam::111111111111:oidc-provider/token.actions.githubusercontent.com"
        subjects              = ["repo:example-owner/example-repo:environment:image-publish"]
      }
      app_release_purposes   = ["synthetic-app"]
      network                = { vpc_id = "vpc-00000000000000001", vpc_cidr = "10.40.0.0/16", subnet_ids = ["subnet-00000000000000001"] }
      eks                    = { cluster_name = "project-prod-eks", cluster_arn = "arn:aws:eks:ca-central-1:111111111111:cluster/project-prod-eks", namespaces = ["project-app"] }
      signature_identity     = { certificate_identity = "https://github.com/example-owner/example-repo/.github/workflows/image-supply-chain.yml@refs/heads/main" }
      notification_topic_arn = "arn:aws:sns:ca-central-1:111111111111:project-prod-sns-operations"
      ecr_repository_arns    = ["arn:aws:ecr:ca-central-1:111111111111:repository/project-prod-ecr-lbc"]
    }
  }
  expect_failures = [var.delivery]
}
