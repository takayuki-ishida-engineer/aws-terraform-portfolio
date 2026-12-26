#!/usr/bin/env python3
"""CI validation of the committed DEV values and the local workflow preflight.

For each DEV root, offline and credential-free:

1. Mock plan with the committed values. The root's own native test header
   (mock provider and computed-attribute overrides) is reused without its
   ``variables`` blocks, so every input comes from the committed
   ``terraform.tfvars`` and ``features.auto.tfvars``. This proves the committed
   values satisfy every variable validation and plan under mocks.
2. Preflight refusal. In a temporary sibling copy (committed files only,
   initialized with the local backend and the committed lock), the offline
   preflight must report exactly a missing ``local.auto.tfvars`` and a
   placeholder for every environment-specific input.
3. Preflight acceptance. A synthetic, non-placeholder ``local.auto.tfvars`` is
   added to the copy; the preflight must pass and Terraform must report the
   local values as effective, proving the override order.
4. Backend examples. For each root that may use the optional S3 backend, the
   tracked ``backend_override.tf.example`` and ``backend.s3.tfbackend.example``
   are installed in the copy with the synthetic project: Terraform must accept
   the override (fmt and validate, no backend initialization) and the preflight
   must accept the settings, while the unedited example must be refused. The
   tfstate bootstrap root must have no backend example at all.

The live preflight is never run here. No AWS API is called; the synthetic
account and identifiers are not real.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import preflight  # noqa: E402

ACCOUNT = "444455556666"
HEADERS = {
    "network": "network.tftest.hcl",
    "platform": "platform.tftest.hcl",
    "serverless-api": "root_integration.tftest.hcl",
    "api": "auth.tftest.hcl",
    "tfstate": "tfstate.tftest.hcl",
    "developer-access": "developer_access.tftest.hcl",
    "registry": "registry.tftest.hcl",
}
NETWORK_REFERENCE = """{
  interface_version = 1
  scope             = { environment = "dev", partition = "aws", region = "ca-central-1", account_id = "%s" }
  routing_mode      = "per_az"
  vpc_id            = "vpc-0a1b2c3d4e5f60718"
  vpc_cidr          = "10.40.0.0/16"
  private_subnet_ids = { private1 = "subnet-0a1b2c3d4e5f60711", private2 = "subnet-0a1b2c3d4e5f60712" }
  public_subnet_ids  = { public1 = "subnet-0a1b2c3d4e5f60713", public2 = "subnet-0a1b2c3d4e5f60714" }
  subnet_azs         = { private = { private1 = "ca-central-1a", private2 = "ca-central-1b" } }
  private_route_table_ids_by_subnet = { private1 = "rtb-0a1b2c3d4e5f60711", private2 = "rtb-0a1b2c3d4e5f60712" }
  public_route_table_id = "rtb-0a1b2c3d4e5f60713"
  nat_gateway_ids_by_az = { "ca-central-1a" = "nat-0a1b2c3d4e5f60711" }
}""" % ACCOUNT
SYNTHETIC_LOCAL = {
    "network": {},
    "platform": {"bootstrap_admin_role_arn": f'"arn:aws:iam::{ACCOUNT}:role/ci-eks-admin"', "network_reference": NETWORK_REFERENCE},
    "serverless-api": {"artifact_object_version": '"Ci3HL4kqtJlcpXroDTDmJrmSpXd3dIbrHY"'},
    "api": {"callback_urls": '["https://app.ci-check.dev/callback"]', "logout_urls": '["https://app.ci-check.dev/logout"]',
            "default_redirect_uri": '"https://app.ci-check.dev/callback"'},
    "tfstate": {},
    # The full network output, as an operator pastes it; extra fields are ignored.
    "developer-access": {"network_reference": NETWORK_REFERENCE},
    "registry": {},
}


def require(condition, code):
    if not condition:
        raise ValueError(code)



# GUARD-01 / X02: fixed design declarations and source-derived committed DEV
# instance expectations. Never derive these from a plan under test.
LEGACY_DECLARATIONS = {'api': ['module.api_gateway_rest.aws_api_gateway_authorizer.this',
         'module.api_gateway_rest.aws_api_gateway_rest_api.this',
         'module.cognito_auth.aws_cognito_managed_login_branding.this',
         'module.cognito_auth.aws_cognito_resource_server.this',
         'module.cognito_auth.aws_cognito_risk_configuration.this',
         'module.cognito_auth.aws_cognito_user_pool.this',
         'module.cognito_auth.aws_cognito_user_pool_client.this',
         'module.cognito_auth.aws_cognito_user_pool_domain.this'],
 'developer-access': ['module.developer_access.aws_iam_instance_profile.this',
                      'module.developer_access.aws_iam_role.this',
                      'module.developer_access.aws_iam_role_policy_attachment.ssm',
                      'module.developer_access.aws_instance.this',
                      'module.developer_access.aws_security_group.this',
                      'module.developer_access.aws_vpc_security_group_egress_rule.vpc_https'],
 'network': ['module.network.aws_eip.nat',
             'module.network.aws_internet_gateway.this',
             'module.network.aws_nat_gateway.this',
             'module.network.aws_route.firewall_nat',
             'module.network.aws_route.private_firewall',
             'module.network.aws_route.private_nat',
             'module.network.aws_route_table.firewall_by_az',
             'module.network.aws_route_table.private',
             'module.network.aws_route_table.private_by_az',
             'module.network.aws_route_table.public',
             'module.network.aws_route_table_association.firewall',
             'module.network.aws_route_table_association.private',
             'module.network.aws_route_table_association.public',
             'module.network.aws_security_group.endpoints',
             'module.network.aws_subnet.firewall',
             'module.network.aws_subnet.private',
             'module.network.aws_subnet.public',
             'module.network.aws_vpc.this',
             'module.network.aws_vpc_endpoint.gateway',
             'module.network.aws_vpc_endpoint.interface',
             'module.network.aws_vpc_security_group_ingress_rule.endpoints_https',
             'module.network.aws_vpc_security_group_ingress_rule.endpoints_https_scoped'],
 'platform': ['module.eks_platform.aws_cloudwatch_log_group.cluster',
              'module.eks_platform.aws_eks_access_entry.bootstrap',
              'module.eks_platform.aws_eks_access_entry.namespace',
              'module.eks_platform.aws_eks_access_policy_association.bootstrap',
              'module.eks_platform.aws_eks_access_policy_association.namespace',
              'module.eks_platform.aws_eks_addon.coredns',
              'module.eks_platform.aws_eks_addon.kube_proxy',
              'module.eks_platform.aws_eks_addon.vpc_cni',
              'module.eks_platform.aws_eks_cluster.this',
              'module.eks_platform.aws_eks_node_group.this',
              'module.eks_platform.aws_iam_openid_connect_provider.cluster',
              'module.eks_platform.aws_iam_role.cluster',
              'module.eks_platform.aws_iam_role.cni',
              'module.eks_platform.aws_iam_role.nodes',
              'module.eks_platform.aws_iam_role_policy.cluster',
              'module.eks_platform.aws_iam_role_policy_attachment.cni',
              'module.eks_platform.aws_iam_role_policy_attachment.nodes',
              'module.eks_platform.aws_launch_template.nodes',
              'module.eks_platform.aws_security_group.cluster',
              'module.eks_platform.aws_security_group.nodes',
              'module.eks_platform.aws_vpc_security_group_egress_rule.cluster_nodes',
              'module.eks_platform.aws_vpc_security_group_egress_rule.nodes_cluster',
              'module.eks_platform.aws_vpc_security_group_egress_rule.nodes_dns',
              'module.eks_platform.aws_vpc_security_group_egress_rule.nodes_https',
              'module.eks_platform.aws_vpc_security_group_egress_rule.nodes_https_prefix_list',
              'module.eks_platform.aws_vpc_security_group_egress_rule.nodes_peer_dns',
              'module.eks_platform.aws_vpc_security_group_ingress_rule.cluster_clients',
              'module.eks_platform.aws_vpc_security_group_ingress_rule.cluster_nodes',
              'module.eks_platform.aws_vpc_security_group_ingress_rule.nodes_cluster',
              'module.eks_platform.aws_vpc_security_group_ingress_rule.nodes_dns',
              'module.private_ingress.aws_iam_role.controller',
              'module.private_ingress.aws_iam_role_policy.controller',
              'module.private_ingress.aws_lb.this',
              'module.private_ingress.aws_lb_listener.https_passthrough',
              'module.private_ingress.aws_lb_target_group.gateway',
              'module.private_ingress.aws_security_group.nlb',
              'module.private_ingress.aws_security_group.vpc_link_client',
              'module.private_ingress.aws_vpc_security_group_egress_rule.client_nlb',
              'module.private_ingress.aws_vpc_security_group_egress_rule.cluster_istio_webhook',
              'module.private_ingress.aws_vpc_security_group_egress_rule.cluster_webhook',
              'module.private_ingress.aws_vpc_security_group_egress_rule.nlb_targets',
              'module.private_ingress.aws_vpc_security_group_egress_rule.nodes_istiod',
              'module.private_ingress.aws_vpc_security_group_ingress_rule.nlb_clients',
              'module.private_ingress.aws_vpc_security_group_ingress_rule.nodes_istio_webhook',
              'module.private_ingress.aws_vpc_security_group_ingress_rule.nodes_istiod',
              'module.private_ingress.aws_vpc_security_group_ingress_rule.nodes_targets',
              'module.private_ingress.aws_vpc_security_group_ingress_rule.nodes_webhook'],
 'registry': ['module.repositories.aws_ecr_repository.this'],
 'serverless-api': ['module.artifact_bucket.aws_s3_bucket.this',
                    'module.artifact_bucket.aws_s3_bucket_ownership_controls.this',
                    'module.artifact_bucket.aws_s3_bucket_policy.this',
                    'module.artifact_bucket.aws_s3_bucket_public_access_block.this',
                    'module.artifact_bucket.aws_s3_bucket_server_side_encryption_configuration.this',
                    'module.artifact_bucket.aws_s3_bucket_versioning.this',
                    'module.http_api.aws_apigatewayv2_api.this',
                    'module.http_api.aws_apigatewayv2_integration.this',
                    'module.http_api.aws_apigatewayv2_route.this',
                    'module.http_api.aws_apigatewayv2_stage.this',
                    'module.http_api.aws_cloudwatch_log_group.this',
                    'module.http_api.aws_lambda_permission.this',
                    'module.lambda_workload.aws_cloudwatch_log_group.this',
                    'module.lambda_workload.aws_iam_role.this',
                    'module.lambda_workload.aws_iam_role_policy.this',
                    'module.lambda_workload.aws_lambda_function.this',
                    'module.secret_metadata.aws_secretsmanager_secret.this'],
 'tfstate': ['module.state_bucket.aws_s3_bucket.this',
             'module.state_bucket.aws_s3_bucket_lifecycle_configuration.this',
             'module.state_bucket.aws_s3_bucket_ownership_controls.this',
             'module.state_bucket.aws_s3_bucket_policy.this',
             'module.state_bucket.aws_s3_bucket_public_access_block.this',
             'module.state_bucket.aws_s3_bucket_server_side_encryption_configuration.this',
             'module.state_bucket.aws_s3_bucket_versioning.this']}

LEGACY_INSTANCES = {'api': ['module.api_gateway_rest.aws_api_gateway_authorizer.this',
         'module.api_gateway_rest.aws_api_gateway_rest_api.this',
         'module.cognito_auth.aws_cognito_managed_login_branding.this',
         'module.cognito_auth.aws_cognito_resource_server.this',
         'module.cognito_auth.aws_cognito_user_pool.this',
         'module.cognito_auth.aws_cognito_user_pool_client.this',
         'module.cognito_auth.aws_cognito_user_pool_domain.this'],
 'developer-access': ['module.developer_access.aws_iam_instance_profile.this',
                      'module.developer_access.aws_iam_role.this',
                      'module.developer_access.aws_iam_role_policy_attachment.ssm',
                      'module.developer_access.aws_instance.this',
                      'module.developer_access.aws_security_group.this',
                      'module.developer_access.aws_vpc_security_group_egress_rule.vpc_https'],
 'network': ['module.network.aws_eip.nat["ca-central-1a"]',
             'module.network.aws_internet_gateway.this[0]',
             'module.network.aws_nat_gateway.this["ca-central-1a"]',
             'module.network.aws_route.private_nat["ca-central-1a"]',
             'module.network.aws_route_table.private_by_az["ca-central-1a"]',
             'module.network.aws_route_table.private_by_az["ca-central-1b"]',
             'module.network.aws_route_table.public[0]',
             'module.network.aws_route_table_association.private["private1"]',
             'module.network.aws_route_table_association.private["private2"]',
             'module.network.aws_route_table_association.public["public1"]',
             'module.network.aws_route_table_association.public["public2"]',
             'module.network.aws_security_group.endpoints[0]',
             'module.network.aws_subnet.private["private1"]',
             'module.network.aws_subnet.private["private2"]',
             'module.network.aws_subnet.public["public1"]',
             'module.network.aws_subnet.public["public2"]',
             'module.network.aws_vpc.this',
             'module.network.aws_vpc_endpoint.interface["ec2"]',
             'module.network.aws_vpc_endpoint.interface["ec2messages"]',
             'module.network.aws_vpc_endpoint.interface["ecr.api"]',
             'module.network.aws_vpc_endpoint.interface["ecr.dkr"]',
             'module.network.aws_vpc_endpoint.interface["elasticloadbalancing"]',
             'module.network.aws_vpc_endpoint.interface["logs"]',
             'module.network.aws_vpc_endpoint.interface["ssm"]',
             'module.network.aws_vpc_endpoint.interface["ssmmessages"]',
             'module.network.aws_vpc_endpoint.interface["sts"]',
             'module.network.aws_vpc_security_group_ingress_rule.endpoints_https[0]'],
 'platform': ['module.eks_platform.aws_cloudwatch_log_group.cluster',
              'module.eks_platform.aws_eks_access_entry.bootstrap',
              'module.eks_platform.aws_eks_access_policy_association.bootstrap',
              'module.eks_platform.aws_eks_addon.coredns',
              'module.eks_platform.aws_eks_addon.kube_proxy',
              'module.eks_platform.aws_eks_addon.vpc_cni',
              'module.eks_platform.aws_eks_cluster.this',
              'module.eks_platform.aws_eks_node_group.this',
              'module.eks_platform.aws_iam_openid_connect_provider.cluster',
              'module.eks_platform.aws_iam_role.cluster',
              'module.eks_platform.aws_iam_role.cni',
              'module.eks_platform.aws_iam_role.nodes',
              'module.eks_platform.aws_iam_role_policy.cluster',
              'module.eks_platform.aws_iam_role_policy_attachment.cni',
              'module.eks_platform.aws_iam_role_policy_attachment.nodes["AmazonEC2ContainerRegistryPullOnly"]',
              'module.eks_platform.aws_iam_role_policy_attachment.nodes["AmazonEKSWorkerNodePolicy"]',
              'module.eks_platform.aws_launch_template.nodes',
              'module.eks_platform.aws_security_group.cluster',
              'module.eks_platform.aws_security_group.nodes',
              'module.eks_platform.aws_vpc_security_group_egress_rule.cluster_nodes["dns_tcp"]',
              'module.eks_platform.aws_vpc_security_group_egress_rule.cluster_nodes["dns_udp"]',
              'module.eks_platform.aws_vpc_security_group_egress_rule.cluster_nodes["https"]',
              'module.eks_platform.aws_vpc_security_group_egress_rule.cluster_nodes["kubelet"]',
              'module.eks_platform.aws_vpc_security_group_egress_rule.nodes_cluster',
              'module.eks_platform.aws_vpc_security_group_egress_rule.nodes_dns["tcp"]',
              'module.eks_platform.aws_vpc_security_group_egress_rule.nodes_dns["udp"]',
              'module.eks_platform.aws_vpc_security_group_egress_rule.nodes_https["10.40.0.0/16"]',
              'module.eks_platform.aws_vpc_security_group_egress_rule.nodes_https_prefix_list["pl-7da54014"]',
              'module.eks_platform.aws_vpc_security_group_egress_rule.nodes_peer_dns["tcp"]',
              'module.eks_platform.aws_vpc_security_group_egress_rule.nodes_peer_dns["udp"]',
              'module.eks_platform.aws_vpc_security_group_ingress_rule.cluster_clients["10.40.1.0/24"]',
              'module.eks_platform.aws_vpc_security_group_ingress_rule.cluster_nodes',
              'module.eks_platform.aws_vpc_security_group_ingress_rule.nodes_cluster["dns_tcp"]',
              'module.eks_platform.aws_vpc_security_group_ingress_rule.nodes_cluster["dns_udp"]',
              'module.eks_platform.aws_vpc_security_group_ingress_rule.nodes_cluster["https"]',
              'module.eks_platform.aws_vpc_security_group_ingress_rule.nodes_cluster["kubelet"]',
              'module.eks_platform.aws_vpc_security_group_ingress_rule.nodes_dns["tcp"]',
              'module.eks_platform.aws_vpc_security_group_ingress_rule.nodes_dns["udp"]',
              'module.private_ingress.aws_iam_role.controller',
              'module.private_ingress.aws_iam_role_policy.controller',
              'module.private_ingress.aws_lb.this',
              'module.private_ingress.aws_lb_listener.https_passthrough',
              'module.private_ingress.aws_lb_target_group.gateway',
              'module.private_ingress.aws_security_group.nlb',
              'module.private_ingress.aws_security_group.vpc_link_client',
              'module.private_ingress.aws_vpc_security_group_egress_rule.client_nlb',
              'module.private_ingress.aws_vpc_security_group_egress_rule.cluster_istio_webhook',
              'module.private_ingress.aws_vpc_security_group_egress_rule.cluster_webhook',
              'module.private_ingress.aws_vpc_security_group_egress_rule.nlb_targets',
              'module.private_ingress.aws_vpc_security_group_egress_rule.nodes_istiod',
              'module.private_ingress.aws_vpc_security_group_ingress_rule.nlb_clients',
              'module.private_ingress.aws_vpc_security_group_ingress_rule.nodes_istio_webhook',
              'module.private_ingress.aws_vpc_security_group_ingress_rule.nodes_istiod',
              'module.private_ingress.aws_vpc_security_group_ingress_rule.nodes_targets',
              'module.private_ingress.aws_vpc_security_group_ingress_rule.nodes_webhook'],
 'registry': ['module.repositories.aws_ecr_repository.this["istio-pilot"]',
              'module.repositories.aws_ecr_repository.this["istio-proxy"]',
              'module.repositories.aws_ecr_repository.this["lbc"]'],
 'serverless-api': ['module.artifact_bucket.aws_s3_bucket.this',
                    'module.artifact_bucket.aws_s3_bucket_ownership_controls.this',
                    'module.artifact_bucket.aws_s3_bucket_policy.this',
                    'module.artifact_bucket.aws_s3_bucket_public_access_block.this',
                    'module.artifact_bucket.aws_s3_bucket_server_side_encryption_configuration.this',
                    'module.artifact_bucket.aws_s3_bucket_versioning.this',
                    'module.http_api.aws_apigatewayv2_api.this',
                    'module.http_api.aws_apigatewayv2_integration.this',
                    'module.http_api.aws_apigatewayv2_route.this',
                    'module.http_api.aws_apigatewayv2_stage.this',
                    'module.http_api.aws_cloudwatch_log_group.this',
                    'module.http_api.aws_lambda_permission.this',
                    'module.lambda_workload.aws_cloudwatch_log_group.this',
                    'module.lambda_workload.aws_iam_role.this',
                    'module.lambda_workload.aws_iam_role_policy.this',
                    'module.lambda_workload.aws_lambda_function.this',
                    'module.secret_metadata.aws_secretsmanager_secret.this'],
 'tfstate': ['module.state_bucket.aws_s3_bucket.this',
             'module.state_bucket.aws_s3_bucket_lifecycle_configuration.this',
             'module.state_bucket.aws_s3_bucket_ownership_controls.this',
             'module.state_bucket.aws_s3_bucket_policy.this',
             'module.state_bucket.aws_s3_bucket_public_access_block.this',
             'module.state_bucket.aws_s3_bucket_server_side_encryption_configuration.this',
             'module.state_bucket.aws_s3_bucket_versioning.this']}

LEGACY_MODULES = {'api': {'api_gateway_rest': 'api_gateway_rest', 'cognito_auth': 'cognito_auth'},
 'developer-access': {'developer_access': 'developer_access'},
 'network': {'network': 'vpc'},
 'platform': {'eks_platform': 'eks_platform', 'private_ingress': 'private_ingress'},
 'registry': {'repositories': 'ecr_repository'},
 'serverless-api': {'artifact_bucket': 's3_artifact_bucket',
                    'http_api': 'api_gateway_http',
                    'lambda_workload': 'lambda_workload',
                    'secret_metadata': 'secrets_manager'},
 'tfstate': {'state_bucket': 'tfstate_bucket'}}

LEGACY_BACKEND_KEYS = {'api': '{project}/{environment}/{region}/api/terraform.tfstate',
 'developer-access': '{project}/{environment}/{region}/developer-access/terraform.tfstate',
 'network': '{project}/{environment}/{region}/network/terraform.tfstate',
 'platform': '{project}/{environment}/{region}/platform/terraform.tfstate',
 'registry': '{project}/{environment}/{region}/registry/terraform.tfstate',
 'serverless-api': '{project}/{environment}/{region}/serverless-api/terraform.tfstate',
 'tfstate': None}

LEGACY_PROVIDER_REGIONS = {'api': '"ca-central-1"',
 'developer-access': 'local.region',
 'network': 'local.region',
 'platform': 'local.region',
 'registry': 'local.region',
 'serverless-api': 'local.region',
 'tfstate': 'local.region'}

LEGACY_HISTORICAL_MOVES = [{'file': 'infra/modules/vpc/main.tf',
  'from': 'aws_route_table.private',
  'to': 'aws_route_table.private[0]'},
 {'file': 'infra/services/dev/ca-central-1/serverless-api/moved.tf',
  'from': 'module.lambda_function.aws_lambda_function.this',
  'to': 'module.lambda_workload.aws_lambda_function.this'},
 {'file': 'infra/services/dev/ca-central-1/serverless-api/moved.tf',
  'from': 'module.lambda_execution_role.aws_iam_role.this',
  'to': 'module.lambda_workload.aws_iam_role.this'},
 {'file': 'infra/services/dev/ca-central-1/serverless-api/moved.tf',
  'from': 'module.lambda_execution_role.aws_iam_role_policy.this',
  'to': 'module.lambda_workload.aws_iam_role_policy.this'},
 {'file': 'infra/services/dev/ca-central-1/serverless-api/moved.tf',
  'from': 'module.lambda_logs.aws_cloudwatch_log_group.this',
  'to': 'module.lambda_workload.aws_cloudwatch_log_group.this'},
 {'file': 'infra/services/dev/ca-central-1/serverless-api/moved.tf',
  'from': 'module.api_access_logs.aws_cloudwatch_log_group.this',
  'to': 'module.http_api.aws_cloudwatch_log_group.this'}]

LEGACY_FUTURE_MOVES = [{'from': 'module.artifact_bucket', 'to': 'module.serverless_api.module.artifact_bucket'},
 {'from': 'module.secret_metadata', 'to': 'module.serverless_api.module.secret_metadata'},
 {'from': 'module.lambda_workload', 'to': 'module.serverless_api.module.lambda_workload'},
 {'from': 'module.http_api', 'to': 'module.serverless_api.module.http_api'}]

def canonical_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()


def normalized_address(address):
    """Only a managed address with optional JSON index on each segment is accepted."""
    require(isinstance(address, str), "address_type")
    identifier = r"[A-Za-z_][A-Za-z0-9_-]*"
    index = r'\[(?:0|[1-9][0-9]*|"(?:[^"\\\x00-\x1f]|\\["\\/bfnrt]|\\u[0-9a-fA-F]{4})*")\]'
    require(re.fullmatch(r"(?:module\." + identifier + r"(?:" + index + r")?\.)*" +
                         identifier + r"\." + identifier + r"(?:" + index + r")?", address),
            "address_shape:" + address)
    return re.sub(index, "", address)


def successor_serverless_address(address):
    for move in LEGACY_FUTURE_MOVES:
        old = move["from"]
        if address.startswith(old + ".") or address.startswith(old + "["):
            return move["to"] + address[len(old):]
    raise ValueError("unregistered_serverless_address:" + address)


def expected_addresses(name, source_addresses, nested):
    addresses = source_addresses[name]
    if nested and name == "serverless-api":
        return {successor_serverless_address(address) for address in addresses}
    return set(addresses)


def verify_mock_plan_event(name, events, *, nested=False):
    """Read the Terraform 1.17 test renderer's plan, not a saved-plan show document.

    The fresh mock run has no real state. A zero-count declaration is checked
    by verify_legacy_source, not invented as a resource instance. Only address
    metadata is returned; provider schemas and planned values are not retained.
    """
    require(name in LEGACY_INSTANCES, "unknown_legacy_root:" + name)
    plans = [e for e in events if e.get("type") == "test_plan"]
    require(len(plans) == 1 and not any(e.get("type") == "test_state" for e in events),
            "test_plan_inventory:" + name)
    event = plans[0]
    require(event.get("@testrun") == "committed_values" and
            isinstance(event.get("@testfile"), str) and
            Path(event["@testfile"]).name == "committed.tftest.hcl", "test_plan_identity:" + name)
    plan = event.get("test_plan")
    require(isinstance(plan, dict) and isinstance(plan.get("plan_format_version"), str) and
            plan["plan_format_version"].split(".")[0] == "1", "test_plan_format:" + name)
    require(not any(plan.get(k) for k in ("resource_drift", "deferred_changes", "action_invocations")),
            "test_plan_unexpected_effect:" + name)
    changes = plan.get("resource_changes")
    require(isinstance(changes, list), "test_plan_changes_missing:" + name)
    managed = set()
    declarations = expected_addresses(name, LEGACY_DECLARATIONS, nested)
    for change in changes:
        require(isinstance(change, dict) and change.get("mode") in ("managed", "data"), "resource_mode:" + name)
        action = change.get("change", {}).get("actions")
        if change["mode"] == "data":
            require(action in (["read"], ["no-op"]), "data_mutation:" + name)
            continue
        address = change.get("address")
        declaration = normalized_address(address)
        require(declaration in declarations and address not in managed,
                "unknown_or_duplicate_address:" + name + ":" + address)
        require(change.get("provider_name") == "registry.terraform.io/hashicorp/aws" and
                action == ["create"] and not change.get("deposed") and
                change.get("previous_address", address) == address, "fresh_mock_action:" + name + ":" + address)
        managed.add(address)
    expected = expected_addresses(name, LEGACY_INSTANCES, nested)
    require(managed == expected, "instance_inventory:" + name + ":missing=" +
            repr(sorted(expected - managed)) + ":extra=" + repr(sorted(managed - expected)))
    instances = sorted(managed)
    return {"instance_addresses": instances, "planned_instance_count": len(instances),
            "active_normalized_addresses": sorted({normalized_address(a) for a in instances}),
            "addresses_sha256": canonical_digest(instances)}


def tf_sources(directory):
    """Only ordinary checked-in HCL files in the root/module directory."""
    directory = Path(directory)
    require(directory.is_dir() and not directory.is_symlink(), "source_directory:" + str(directory))
    require(not list(directory.glob("*.tf.json")), "unexpected_tf_json:" + str(directory))
    files = sorted(directory.glob("*.tf"))
    require(files and all(p.is_file() and not p.is_symlink() for p in files), "source_file_inventory:" + str(directory))
    return {p: p.read_text(encoding="utf-8") for p in files}


def verify_legacy_source(name, root, catalog):
    """Finite-scope source inventory for the approved direct-child legacy layout.

    This is not a general-purpose HCL parser. Nonmatching or additional
    root/module declarations fail closed; the Terraform plan is a separate
    runtime check. No state is read.
    """
    require(name in LEGACY_MODULES, "unknown_legacy_root:" + name)
    root = Path(root)
    entries = [r for r in catalog["roots"] if r["root_id"] == name]
    require(len(entries) == 1 and entries[0]["legacy"] is True and
            entries[0]["s3_key_template"] == LEGACY_BACKEND_KEYS[name], "legacy_state_key:" + name)
    require(entries[0]["backend_modes"] == (["LOCAL"] if name == "tfstate" else ["LOCAL", "S3"]),
            "legacy_backend_modes:" + name)
    repository = preflight.REPOSITORY.resolve()
    require(root.resolve() == (repository / entries[0]["dev_path"]).resolve(), "legacy_root_path:" + name)
    sources = tf_sources(root)
    text = "\n".join(sources.values())
    require(not re.search(r"(?m)^\s*resource\s+", text), "unexpected_root_resource:" + name)
    nested = name == "serverless-api" and bool(re.search(r'^module "serverless_api" \{', text, re.M))
    context = root / "context.tf"
    # Select an exact checked-in layout. Each recognized module still binds a local source.
    expected_modules = {"serverless_api": "stacks/serverless-api"} if nested else {
        label: "modules/" + target for label, target in LEGACY_MODULES[name].items()}
    if context in sources:
        region = re.escape(LEGACY_PROVIDER_REGIONS[name])
        require(re.fullmatch(r'\s*module "context" \{\s*source\s*=\s*"../../../../modules/context"\s*'
                             r'scope\s*=\s*\{\s*project\s*=\s*var.project\s*'
                             r'environment\s*=\s*local.environment\s*partition\s*=\s*"aws"\s*'
                             r'account_id\s*=\s*var.aws_account_id\s*region\s*=\s*' + region + r'\s*\}\s*\}\s*',
                             sources[context]), "context_scope_contract:" + name)
        expected_modules["context"] = "modules/context"
    require(not nested or context in sources, "serverless_context_missing")
    declarations = []

    def check_modules(directory, module_sources, modules, prefix):
        combined = "\n".join(module_sources.values())
        headers = re.findall(r'(?m)^module\s+"([A-Za-z_][A-Za-z0-9_-]*)"\s*\{', combined)
        blocks = re.findall(r'(?ms)^module\s+"([A-Za-z_][A-Za-z0-9_-]*)"\s*\{(.*?)^\}', combined)
        require(len(headers) == len(blocks) == len(set(headers)) and set(headers) == set(modules),
                "legacy_module_inventory:" + name)
        for call, body in blocks:
            target = repository / "infra" / modules[call]
            source = re.findall(r'(?m)^\s+source\s*=\s*"([^"\n]+)"\s*$', body)
            require(len(source) == 1 and not Path(source[0]).is_absolute()
                    and (directory / source[0]).resolve() == target.resolve(),
                    "legacy_module_source:" + name + ":" + call)
            require(not re.search(r"(?m)^\s+(?:count|for_each)\s*=", body), "legacy_module_instance_change:" + call)
            child_prefix = prefix + "module." + call + "."
            child = tf_sources(target)
            if call == "serverless_api" and nested and not prefix:
                require(not any(re.search(r"(?m)^\s*resource\s+", value) for value in child.values()),
                        "unexpected_serverless_stack_resource")
                check_modules(target, child, {label:"modules/" + module for label, module in LEGACY_MODULES[name].items()},
                              child_prefix)
            else:
                for path, content in child.items():
                    require(not re.search(r"(?m)^\s*module\s+", content), "unexpected_nested_module:" + call)
                    headers = re.findall(r'(?m)^resource\s+"([A-Za-z0-9_-]+)"\s+"([A-Za-z0-9_-]+)"\s*\{', content)
                    require(len(headers) == len(re.findall(r"(?m)^\s*resource\s+", content)),
                            "resource_declaration_shape:" + str(path))
                    declarations.extend(child_prefix + kind + "." + key for kind, key in headers)
            sources.update(child)

    check_modules(root, dict(sources), expected_modules, "")
    require(len(declarations) == len(set(declarations)) and
            set(declarations) == expected_addresses(name, LEGACY_DECLARATIONS, nested),
            "legacy_declaration_inventory:" + name)
    provider_labels = re.findall(r'(?m)^provider\s+"([^"]+)"\s*\{', text)
    require(provider_labels == ["aws"] and not re.search(r"(?m)^\s*alias\s*=", text) and
            re.search(r"(?m)^\s+region\s*=\s*" + re.escape(LEGACY_PROVIDER_REGIONS[name]) + r"\s*$", text) and
            re.search(r"\bdefault_tags\s*\{", text), "legacy_provider:" + name)
    require(re.findall(r'\bbackend\s+"([^"]+)"\s*\{', text) == ["local"], "legacy_backend:" + name)
    require(not (root / preflight.BACKEND_OVERRIDE).exists() and not (root / preflight.BACKEND_CONFIG).exists(),
            "unexpected_backend_override:" + name)
    moves = []
    for path, content in sources.items():
        blocks = re.findall(r"(?ms)^moved\s*\{(.*?)^\}", content)
        require(len(blocks) == len(re.findall(r"(?m)^\s*moved\s*\{", content)), "moved_block_shape:" + str(path))
        for body in blocks:
            before = re.findall(r"(?m)^\s+from\s*=\s*(\S+)\s*$", body)
            after = re.findall(r"(?m)^\s+to\s*=\s*(\S+)\s*$", body)
            require(len(before) == len(after) == 1, "moved_block_fields:" + str(path))
            moves.append({"file": path.relative_to(repository).as_posix(), "from": before[0], "to": after[0]})
    expected_moves = [m for m in LEGACY_HISTORICAL_MOVES
                      if (name == "network" and m["file"].startswith("infra/modules/vpc/")) or
                      (name == "serverless-api" and "/serverless-api/" in m["file"])]
    if nested:
        move_file = (root / "moved.tf").relative_to(repository).as_posix()
        expected_moves += [{"file": move_file, **move} for move in LEGACY_FUTURE_MOVES]
    sort_key = lambda m: (m["file"], m["from"], m["to"])
    require(sorted(moves, key=sort_key) == sorted(expected_moves, key=sort_key), "legacy_moved_inventory:" + name)
    return {"declared_address_count": len(declarations),
            "historical_moved_blocks": [move for move in moves if move in LEGACY_HISTORICAL_MOVES],
            "applied_module_moves": [move for move in moves if move not in LEGACY_HISTORICAL_MOVES],
            "backend": "LOCAL", "optional_s3_key_template": LEGACY_BACKEND_KEYS[name],
            "provider": "aws"}


def clean_environment(extra=None):
    env = {key: val for key, val in os.environ.items() if not key.startswith(("AWS_", "TF_VAR_", "TF_CLI_ARGS", "TF_DATA_DIR"))}
    env.update(TF_INPUT="0", TF_IN_AUTOMATION="1", AWS_EC2_METADATA_DISABLED="true",
               AWS_SHARED_CREDENTIALS_FILE="/dev/null", AWS_CONFIG_FILE="/dev/null")
    env.update(extra or {})
    return env


def committed_plan(name, root, terraform, *, nested=False):
    """Mock plan of the root with only the committed values as inputs."""
    header = (root / "tests" / HEADERS[name]).read_text(encoding="utf-8").split('\nrun "', 1)[0]
    header, removed = re.subn(r"(?m)^variables \{[^}]*\}\n", "", header)
    require("mock_provider" in header and "variables {" not in header, "committed_header:" + name)
    # The native headers give computed attributes the synthetic test identity
    # (account 000000000000, project "test"). Re-key them to the committed
    # placeholder identity so the root's identity postconditions see one account.
    committed = (root / "terraform.tfvars").read_text(encoding="utf-8")
    project = re.search(r'(?m)^project\s*=\s*"([a-z0-9]+)"', committed)
    account = re.search(r'(?m)^aws_account_id\s*=\s*"([0-9]{12})"', committed)
    require(project and account, "committed_identity:" + name)
    for old, new in (("000000000000", account.group(1)), ("test-dev", project.group(1) + "-dev"),
                     ("/test/dev/", "/" + project.group(1) + "/dev/"), ('project = "test"', 'project = "' + project.group(1) + '"')):
        header = header.replace(old, new)
    with tempfile.TemporaryDirectory(prefix=".committed-values-", dir=root / "tests") as temporary:
        folder = Path(temporary)
        (folder / "committed.tftest.hcl").write_text(header + '\nrun "committed_values" {\n  command = plan\n}\n', encoding="utf-8")
        process = subprocess.run([terraform, "test", "-json", "-verbose", "-no-color", "-test-directory=" + str(folder.relative_to(root))],
                                 cwd=root, env=clean_environment(), capture_output=True, text=True, check=False)
    events = [json.loads(line) for line in process.stdout.splitlines() if line.startswith("{")]
    summaries = [event["test_summary"] for event in events if event.get("type") == "test_summary"]
    runs = [event["test_run"] for event in events if event.get("type") == "test_run" and "status" in event.get("test_run", {})]
    errors = [event["diagnostic"].get("summary", "") + ": " + event["diagnostic"].get("detail", "")[:300]
              for event in events if event.get("type") == "diagnostic" and event["diagnostic"].get("severity") == "error"]
    require(process.returncode == 0 and not process.stderr.strip()
            and summaries == [{"status": "pass", "passed": 1, "failed": 0, "errored": 0, "skipped": 0}]
            and [(run["run"], run["status"]) for run in runs] == [("committed_values", "pass")],
            "committed_plan_failed:" + name + ":" + "; ".join(errors or [process.stderr.strip()[:300]]))
    witness = verify_mock_plan_event(name, events, nested=nested)
    return {"mock_plan": "pass", "header_variable_blocks_removed": removed, **witness}


def preflight_copy(name, root, terraform):
    """Run the offline preflight against a committed-files copy, then with local values."""
    with tempfile.TemporaryDirectory(prefix="." + name + "-committed-", dir=root.parent) as temporary:
        copy = Path(temporary)
        backend_file = root / "backend.tf"
        require(backend_file.is_file() and not backend_file.is_symlink() and
                re.fullmatch(r"(?:[ \t]*#[^\n]*\n)*terraform\s*\{\s*backend\s+\"local\"\s*\{\s*\}\s*\}\s*",
                             backend_file.read_text(encoding="utf-8")), "unexpected_console_backend:" + name)
        # Keep the full input validation graph. Omit only the reviewed backend
        # declaration from the console copy so no backend metadata is created.
        for source in list(root.glob("*.tf")) + [root / "terraform.tfvars", root / "features.auto.tfvars", root / ".terraform.lock.hcl"]:
            if source != backend_file and source.is_file():
                shutil.copy2(source, copy / source.name)
        env = clean_environment({"TF_DATA_DIR": str(copy / ".terraform")})
        init = subprocess.run([terraform, "init", "-backend=false", "-input=false", "-lockfile=readonly", "-no-color"],
                              cwd=copy, env=env,
                              capture_output=True, text=True, check=False)
        require(init.returncode == 0, "copy_init_failed:" + name + ":" + init.stderr.strip()[:300])
        refused = preflight.preflight(name, terraform, live=False, env=env, root=copy)
        expected = ["local_tfvars_missing"] + ["placeholder:" + key for key in preflight.ENVIRONMENT_INPUTS[name]]
        require(refused["status"] == "failed" and refused["findings"] == expected,
                "committed_values_not_refused:" + name + ":" + ",".join(refused["findings"]))
        local = {"project": '"ciproj"', "aws_account_id": f'"{ACCOUNT}"', **SYNTHETIC_LOCAL[name]}
        require(set(local) == set(preflight.ENVIRONMENT_INPUTS[name]), "synthetic_coverage:" + name)
        (copy / preflight.LOCAL_FILE).write_text("".join(f"{key} = {value}\n" for key, value in local.items()), encoding="utf-8")
        accepted = preflight.preflight(name, terraform, live=False, env=env, root=copy)
        require(accepted["status"] == "passed" and accepted["findings"] == [],
                "synthetic_values_refused:" + name + ":" + ",".join(accepted["findings"]))
        values = preflight.effective_values(copy, terraform, env)
        require(values["project"] == "ciproj" and values["aws_account_id"] == ACCOUNT, "local_override_not_effective:" + name)
        shutil.copy2(backend_file, copy / backend_file.name)
        backend = backend_examples(name, root, copy, terraform, env)
    return {"committed_values_refused": expected, "synthetic_local_values": "passed", "local_override_effective": True,
            "backend_examples": backend}


def backend_examples(name, root, copy, terraform, env):
    """Install the tracked backend examples in the copy and check them offline."""
    override, config = root / (preflight.BACKEND_OVERRIDE + ".example"), root / (preflight.BACKEND_CONFIG + ".example")
    if name not in preflight.BACKEND_ROOTS:
        require(not override.exists() and not config.exists(), "bootstrap_backend_example:" + name)
        return "none (bootstrap root stays local)"
    shutil.copy2(override, copy / preflight.BACKEND_OVERRIDE)
    (copy / preflight.BACKEND_CONFIG).write_text(config.read_text(encoding="utf-8"), encoding="utf-8")
    _settings, unedited = preflight.backend_state(name, copy, "ciproj")
    require(unedited == ["backend_bucket_mismatch", "backend_key_mismatch"], "unedited_backend_example_accepted:" + name)
    filled = config.read_text(encoding="utf-8").replace('"project-dev-s3-tfstate"', '"ciproj-dev-s3-tfstate"').replace(
        '"project/dev/', '"ciproj/dev/')
    (copy / preflight.BACKEND_CONFIG).write_text(filled, encoding="utf-8")
    settings, findings = preflight.backend_state(name, copy, "ciproj")
    require(findings == [] and settings == {"bucket": "ciproj-dev-s3-tfstate", "key": f"ciproj/dev/ca-central-1/{name}/terraform.tfstate",
                                            "region": "ca-central-1", "use_lockfile": True, "encrypt": True},
            "backend_example_refused:" + name + ":" + ",".join(findings))
    for arguments in (["fmt", "-check", "-no-color", preflight.BACKEND_OVERRIDE], ["validate", "-no-color"]):
        process = subprocess.run([terraform] + arguments, cwd=copy, env=env, capture_output=True, text=True, check=False)
        require(process.returncode == 0, "backend_override_" + arguments[0] + ":" + name + ":" + process.stderr.strip()[:300])
    return "valid"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--terraform", default="terraform")
    parser.add_argument("roots", nargs="*", choices=list(HEADERS), help="default: all DEV roots")
    args = parser.parse_args()
    reports = []
    try:
        selected = args.roots or list(HEADERS)
        require(len(set(selected)) == len(selected), "duplicate_root_selection")
        source_reports = {}
        catalog = preflight.load_root_catalog()
        for name in selected:
            root = preflight.root_directory(name)
            source_reports[name] = verify_legacy_source(name, root, catalog)
            require((root / ".terraform").is_dir(), "root_not_initialized:" + name)
            require(not (root / preflight.LOCAL_FILE).exists(), "unexpected_local_tfvars_in_checkout:" + name)
            reports.append({"root": name, **committed_plan(name, root, args.terraform, nested=bool(source_reports[name]["applied_module_moves"])), **preflight_copy(name, root, args.terraform)})
    except (ValueError, KeyError, OSError, preflight.PreflightError) as error:
        print("Committed-values validation failed: " + str(error), file=sys.stderr)
        return 1
    complete = set(selected) == set(LEGACY_DECLARATIONS)
    witness = {"status": "passed" if complete else "partial_root_selection",
               "source_reports": source_reports,
               "historical_moved_blocks": LEGACY_HISTORICAL_MOVES,
               "future_moved_blocks_not_executed": LEGACY_FUTURE_MOVES,
               "declared_address_count": sum(x["declared_address_count"] for x in source_reports.values()),
               "planned_instance_count": sum(x["planned_instance_count"] for x in reports)}
    if complete:
        # 101 historical declarations, the six optional inspection declarations of the network module and the optional
        # risk configuration of the sign-in module. LEGACY_INSTANCES stays unchanged, so the DEV plan itself must not change.
        require(witness["declared_address_count"] == 108 and
                sum(len(x["historical_moved_blocks"]) for x in source_reports.values()) == 6,
                "legacy_complete_inventory")
        witness["addresses_sha256"] = canonical_digest({x["root"]: x["instance_addresses"] for x in reports})
    print(json.dumps({"status": "passed", "aws_api_calls": 0, "roots": reports, "legacy_address_witness": witness,
                      "limitations": ["Mock plans and placeholder checks only; real values, real AWS reachability "
                                      "and the live preflight are verified on the operator workstation."]}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
