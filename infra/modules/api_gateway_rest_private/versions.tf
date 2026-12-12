terraform {
  required_version = ">= 1.17.0, < 2.0.0"
  required_providers {
    # Provider 6.72.0 schema (docs/v7-rest-private-integration-feasibility.md section 1):
    # aws_api_gateway_integration.integration_target, aws_apigatewayv2_vpc_link and
    # aws_api_gateway_stage.client_certificate_id (ACM ARN, GetStage read-back).
    aws = { source = "hashicorp/aws", version = ">= 6.72.0, < 7.0.0" }
  }
}
