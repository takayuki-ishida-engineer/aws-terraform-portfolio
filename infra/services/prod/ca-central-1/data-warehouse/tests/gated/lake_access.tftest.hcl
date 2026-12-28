# gate lake-access.tf var.lake_access == null
# Offline plan behind the gate. The repository keeps the gate closed.
mock_provider "aws" {}

variables {
  scope = { project = "project", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
  lake_access = {
    administrator_role_arns = ["arn:aws:iam::000000000000:role/project-prod-role-deploy"]
    grants                  = { warehouse = { principal_arn = "arn:aws:iam::000000000000:role/project-prod-role-redshift-copy", database = "project_prod_raw", tables = ["orders"] } }
    security_lake_query     = { sources = ["VPC_FLOW"], external_id = "project-prod-warehouse" }
  }
}

run "rights_are_wired" {
  command = plan
  assert {
    condition     = output.lake_access_candidate.access.mode == "LAKE_FORMATION_ONLY" && length(output.lake_access_candidate.access.grants) == 1 && output.lake_access_candidate.access.security_lake.owner_of_tables == "Security Lake"
    error_message = "Only the reviewed grant exists, and the tables of Security Lake stay with their owner."
  }
}
