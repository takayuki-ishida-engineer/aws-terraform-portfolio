# Offline plan of the optional warehouse data source.
mock_provider "grafana" {}

variables {
  project         = "project"
  environment     = "prod"
  visualization   = "self_managed_grafana"
  metrics_storage = "self_managed_prometheus"
  expected_scope  = { environment = "prod", partition = "aws", region = "ca-central-1", account_id = "000000000000" }
  metrics_source  = { kind = "in_cluster", url = "http://kube-prometheus-stack-prometheus.monitoring.svc:9090" }
}

run "read_only_without_a_secret" {
  command = plan
  variables {
    redshift_source = { workgroup_name = "project-prod-warehouse", database = "analytics" }
  }
  assert {
    condition     = jsondecode(grafana_data_source.redshift["this"].json_data_encoded).authType == "default" && !jsondecode(grafana_data_source.redshift["this"].json_data_encoded).useManagedSecret
    error_message = "The data source uses the temporary credentials of its role."
  }
}

run "optional" {
  command = plan
  assert {
    condition     = length(grafana_data_source.redshift) == 0
    error_message = "Without a source nothing is created."
  }
}
