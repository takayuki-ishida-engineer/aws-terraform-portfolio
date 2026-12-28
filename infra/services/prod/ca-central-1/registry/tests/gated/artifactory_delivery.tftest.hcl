# gate delivery.tf var.delivery == null
# Offline plan behind the gate: delivery from the selected Artifactory. GitHub gets no right to push into ECR. The repository keeps every gate closed. All identifiers are dummies.
mock_provider "aws" {}

variables {
  project                        = "project"
  aws_account_id                 = "111111111111"
  w1_consumer_scope              = { project = "project", account_id = "111111111111" }
  technology_selection_reference = { cloud_provider = "aws", scope = { project = "project", environment = "prod", partition = "aws", account_id = "111111111111", region = "ca-central-1" }, selection = { interface_version = 1, environment = "prod", or = { apm = "datadog", log_analytics = "unselected", gitops = "eks_argocd_capability", artifact_registry = "jfrog_artifactory", event_streaming = "amazon_msk", metrics_storage = "amazon_managed_prometheus", visualization = "self_managed_grafana", secrets_management = "aws_secrets_manager", relational_database = "aurora_postgresql", ai_search = "unselected", siem = "unselected" }, and = { opentelemetry_adot = true, prometheus_collector = true, kustomize = false, sonarqube = false, trivy = true, pagerduty = false }, optional = { vault_dynamic_credentials = false, solarwinds_observability = false, bmc_helix = false }, sha256 = "ccd2c0ad614c780db5c11674ac4a9024ce711a8b5b473abca2b5701680ba202c" } }
  selection_receipt_candidate    = { edge = "E104", producer_commit = "0000000000000000000000000000000000000000", producer_tree = "0000000000000000000000000000000000000000", selection_sha256 = "ccd2c0ad614c780db5c11674ac4a9024ce711a8b5b473abca2b5701680ba202c", payload_sha256 = "913defe4b9e8938dd681ffb1d9e8ca87e07ea24427d9acb8d4e86ef68b05d6f9", expires_at = "2099-12-31T23:59:59Z" }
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
    ecr_repository_arns    = []
    artifactory = {
      host                  = "artifacts.example.invalid"
      repository_prefix     = "project-prod-docker-local/"
      username              = "project-reader"
      read_token_secret_arn = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:/project/prod/artifactory/read-AbCdEf"
      secret_kms_key_arn    = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004"
    }
  }
}

run "the_deploy_role_reads_one_token" {
  command = plan
  assert {
    condition     = module.delivery["this"].deploy_project_name == "project-prod-codebuild-deploy" && module.delivery["this"].github_publish_role_arn == null && module.delivery["this"].eks_access.mode == "gitops"
    error_message = "The release is verified here and pulled by the cluster. No role publishes into ECR."
  }
  assert {
    condition     = output.effective_selection_candidate.input_status.delivery == "BOUND_OFFLINE" && !output.effective_selection_candidate.activation_permitted
    error_message = "A complete input is no permission to activate anything."
  }
}

run "another_repository_of_the_vendor_is_refused" {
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
      ecr_repository_arns    = []
      artifactory = {
        host                  = "artifacts.example.invalid"
        repository_prefix     = "other-docker-local/"
        username              = "project-reader"
        read_token_secret_arn = "arn:aws:secretsmanager:ca-central-1:111111111111:secret:/project/prod/artifactory/read-AbCdEf"
        secret_kms_key_arn    = "arn:aws:kms:ca-central-1:111111111111:key/00000000-0000-0000-0000-000000000004"
      }
    }
  }
  expect_failures = [var.delivery]
}
