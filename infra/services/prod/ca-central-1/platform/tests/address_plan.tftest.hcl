# Offline plan of the PROD cluster with the static address budget. All identifiers are dummies.
mock_provider "aws" {
  override_during = plan
  mock_resource "aws_eks_cluster" {
    defaults = { "arn" : "arn:aws:eks:ca-central-1:000000000000:cluster/test-prod-eks", "id" : "test-prod-eks", "endpoint" : "https://TEST.gr7.ca-central-1.eks.amazonaws.com", "certificate_authority" : [{ "data" : "VEVTVC1QVUJMSUMtQ0E=" }], "identity" : [{ "oidc" : [{ "issuer" : "https://oidc.eks.ca-central-1.amazonaws.com/id/TESTISSUER" }] }], "vpc_config" : { "vpc_id" : "vpc-0123456789abcdef0", "cluster_security_group_id" : "sg-00000000000000003" } }
  }
}
override_resource {
  target          = module.eks_platform.aws_security_group.cluster
  override_during = plan
  values          = { "id" : "sg-00000000000000001" }
}
override_resource {
  target          = module.eks_platform.aws_security_group.nodes
  override_during = plan
  values          = { "id" : "sg-00000000000000002" }
}
override_resource {
  target          = module.eks_platform.aws_launch_template.nodes
  override_during = plan
  values          = { "id" : "lt-00000000000000001", "latest_version" : 1 }
}
override_resource {
  target          = module.eks_platform.aws_iam_openid_connect_provider.cluster
  override_during = plan
  values          = { "arn" : "arn:aws:iam::000000000000:oidc-provider/oidc.eks.ca-central-1.amazonaws.com/id/TESTISSUER" }
}
override_resource {
  target          = module.eks_platform.aws_eks_node_group.this
  override_during = plan
  values          = { "arn" : "arn:aws:eks:ca-central-1:000000000000:nodegroup/test-prod-eks/test-prod-ng/00000000-0000-0000-0000-000000000001" }
}
override_resource {
  target          = module.eks_platform.aws_cloudwatch_log_group.cluster
  override_during = plan
  values          = { "arn" : "arn:aws:logs:ca-central-1:000000000000:log-group:/aws/eks/test-prod-eks/cluster" }
}
override_resource {
  target          = module.eks_platform.aws_eks_access_entry.bootstrap
  override_during = plan
  values          = { "access_entry_arn" : "arn:aws:eks:ca-central-1:000000000000:access-entry/test-prod-eks/role/test-platform-bootstrap/00000000" }
}
override_resource {
  target          = module.eks_platform.aws_iam_role.cluster
  override_during = plan
  values          = { "arn" : "arn:aws:iam::000000000000:role/test-prod-role-eks-cluster" }
}
override_resource {
  target          = module.eks_platform.aws_iam_role.nodes
  override_during = plan
  values          = { "arn" : "arn:aws:iam::000000000000:role/test-prod-role-eks-node" }
}
override_resource {
  target          = module.eks_platform.aws_iam_role.cni
  override_during = plan
  values          = { "arn" : "arn:aws:iam::000000000000:role/test-prod-role-cni" }
}
override_resource {
  target          = module.eks_platform.aws_eks_addon.vpc_cni
  override_during = plan
  values          = { "arn" : "arn:aws:eks:ca-central-1:000000000000:addon/test-prod-eks/vpc-cni/00000000-0000-0000-0000-000000000001" }
}
override_resource {
  target          = module.eks_platform.aws_eks_addon.kube_proxy
  override_during = plan
  values          = { "arn" : "arn:aws:eks:ca-central-1:000000000000:addon/test-prod-eks/kube-proxy/00000000-0000-0000-0000-000000000001" }
}
override_resource {
  target          = module.eks_platform.aws_eks_addon.coredns
  override_during = plan
  values          = { "arn" : "arn:aws:eks:ca-central-1:000000000000:addon/test-prod-eks/coredns/00000000-0000-0000-0000-000000000001" }
}
override_resource {
  target          = module.eks_platform.aws_eks_access_entry.namespace["reader"]
  override_during = plan
  values          = { "access_entry_arn" : "arn:aws:eks:ca-central-1:000000000000:access-entry/test-prod-eks/role/test-reader/00000000" }
}
override_resource {
  target          = module.eks_platform.aws_eks_access_entry.namespace["deployer"]
  override_during = plan
  values          = { "access_entry_arn" : "arn:aws:eks:ca-central-1:000000000000:access-entry/test-prod-eks/role/test-deployer/00000000" }
}

variables {
  network_reference                 = { "interface_version" : 1, "scope" : { "environment" : "prod", "partition" : "aws", "region" : "ca-central-1", "account_id" : "000000000000" }, "routing_mode" : "per_az", "vpc_id" : "vpc-0123456789abcdef0", "vpc_cidr" : "10.70.0.0/16", "private_subnet_ids" : { "private-a" : "subnet-00000000000000001", "private-b" : "subnet-00000000000000002" }, "public_subnet_ids" : { "public-a" : "subnet-00000000000000003" }, "subnet_azs" : { "private" : { "private-a" : "ca-central-1a", "private-b" : "ca-central-1b" } }, "private_route_table_ids_by_subnet" : { "private-a" : "rtb-00000000000000001", "private-b" : "rtb-00000000000000002" }, "public_route_table_id" : "rtb-00000000000000003", "nat_gateway_ids_by_az" : { "ca-central-1a" : "nat-00000000000000001", "ca-central-1b" : "nat-00000000000000002" } }
  project                           = "test"
  kubernetes_version                = "1.34"
  service_ipv4_cidr                 = "172.20.0.0/16"
  cluster_subnet_keys               = ["private-a", "private-b"]
  node_group                        = { "subnet_keys" : ["private-a", "private-b"], "instance_type" : "m6i.large", "ami_type" : "AL2023_x86_64_STANDARD", "release_version" : "1.34.0-20260101", "disk_size_gib" : 30, "min_size" : 2, "desired_size" : 2, "max_size" : 4 }
  bootstrap_admin_role_arn          = "arn:aws:iam::000000000000:role/test-platform-bootstrap"
  api_client_cidrs                  = ["10.70.20.0/24"]
  node_https_egress_cidrs           = ["203.0.113.0/24"]
  addon_versions                    = { "vpc_cni" : "v1.20.0-eksbuild.1", "coredns" : "v1.12.0-eksbuild.1", "kube_proxy" : "v1.34.0-eksbuild.1" }
  aws_account_id                    = "000000000000"
  cluster_kms_key_arn               = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000001"
  cluster_log_kms_key_arn           = "arn:aws:kms:ca-central-1:000000000000:key/00000000-0000-0000-0000-000000000002"
  active_workload_az                = "ca-central-1a"
  ingress_subnet_key                = "private-a"
  gateway_target_port               = 8443
  node_https_egress_prefix_list_ids = []
}
override_resource {
  target          = module.private_ingress.aws_lb.this
  override_during = plan
  values          = { "arn" : "arn:aws:elasticloadbalancing:ca-central-1:000000000000:loadbalancer/net/test-prod-nlb/0123456789abcdef", "dns_name" : "test-prod-nlb.example.elb.amazonaws.com", "zone_id" : "ZTESTZONE", "vpc_id" : "vpc-0123456789abcdef0" }
}

override_resource {
  target          = module.private_ingress.aws_lb_target_group.gateway
  override_during = plan
  values          = { "arn" : "arn:aws:elasticloadbalancing:ca-central-1:000000000000:targetgroup/test-prod-tg-gw/0123456789abcdef" }
}

override_resource {
  target          = module.private_ingress.aws_lb_listener.https_passthrough
  override_during = plan
  values          = { "arn" : "arn:aws:elasticloadbalancing:ca-central-1:000000000000:listener/net/test-prod-nlb/0123456789abcdef/0123456789abcdef" }
}

override_resource {
  target          = module.private_ingress.aws_security_group.nlb
  override_during = plan
  values          = { "id" : "sg-00000000000000101" }
}

override_resource {
  target          = module.private_ingress.aws_security_group.vpc_link_client
  override_during = plan
  values          = { "id" : "sg-00000000000000102" }
}
override_resource {
  target          = module.private_ingress.aws_iam_role.controller
  override_during = plan
  values          = { arn = "arn:aws:iam::000000000000:role/test-prod-role-lbc" }
}


run "the_node_group_fits_its_share" {
  command = plan
  variables {
    pod_addressing = { warm_ip_target = 2, minimum_ip_target = 10 }
    address_plan = {
      scope = { project = "test", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
      subnets = {
        "private/private1" = { tier = "private", subnet_id = "subnet-00000000000000001", planning_status = "within_static_ceiling", planned_non_network_peak_ipv4 = 160, planned_remaining_ipv4 = 70, required_free_ipv4 = 48 }
        "private/private2" = { tier = "private", subnet_id = "subnet-00000000000000002", planning_status = "within_static_ceiling", planned_non_network_peak_ipv4 = 160, planned_remaining_ipv4 = 70, required_free_ipv4 = 48 }
      }
    }
  }
  assert {
    condition     = module.address_plan["this"].result.needed_ipv4 == 49 && length(module.address_plan["this"].result.subnet_ids) == 2
    error_message = "Two nodes per zone, two more during an update and the interfaces of the control plane are counted."
  }
}

run "the_budget_needs_the_address_targets" {
  command = plan
  variables {
    address_plan = {
      scope   = { project = "test", environment = "prod", partition = "aws", account_id = "000000000000", region = "ca-central-1" }
      subnets = {}
    }
  }
  expect_failures = [var.address_plan]
}
