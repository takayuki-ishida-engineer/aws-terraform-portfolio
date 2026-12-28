mock_provider "aws" {
  override_during = plan
  mock_resource "aws_eks_cluster" {
    defaults = { "arn" : "arn:aws:eks:ca-central-1:000000000000:cluster/test-eks", "id" : "test-eks", "endpoint" : "https://TEST.gr7.ca-central-1.eks.amazonaws.com", "certificate_authority" : [{ "data" : "VEVTVC1QVUJMSUMtQ0E=" }], "identity" : [{ "oidc" : [{ "issuer" : "https://oidc.eks.ca-central-1.amazonaws.com/id/TESTISSUER" }] }], "vpc_config" : { "vpc_id" : "vpc-0123456789abcdef0", "cluster_security_group_id" : "sg-00000000000000003" } }
  }
}
override_resource {
  target          = aws_security_group.cluster
  override_during = plan
  values          = { "id" : "sg-00000000000000001" }
}
override_resource {
  target          = aws_security_group.nodes
  override_during = plan
  values          = { "id" : "sg-00000000000000002" }
}
override_resource {
  target          = aws_launch_template.nodes
  override_during = plan
  values          = { "id" : "lt-00000000000000001", "latest_version" : 1 }
}
override_resource {
  target          = aws_iam_openid_connect_provider.cluster
  override_during = plan
  values          = { "arn" : "arn:aws:iam::000000000000:oidc-provider/oidc.eks.ca-central-1.amazonaws.com/id/TESTISSUER" }
}
override_resource {
  target          = aws_eks_node_group.this
  override_during = plan
  values          = { "arn" : "arn:aws:eks:ca-central-1:000000000000:nodegroup/test-eks/test-ng/00000000-0000-0000-0000-000000000001" }
}
override_resource {
  target          = aws_cloudwatch_log_group.cluster
  override_during = plan
  values          = { "arn" : "arn:aws:logs:ca-central-1:000000000000:log-group:/aws/eks/test-eks/cluster" }
}
override_resource {
  target          = aws_eks_access_entry.bootstrap
  override_during = plan
  values          = { "access_entry_arn" : "arn:aws:eks:ca-central-1:000000000000:access-entry/test-eks/role/test-platform-bootstrap/00000000" }
}
override_resource {
  target          = aws_iam_role.cluster
  override_during = plan
  values          = { "arn" : "arn:aws:iam::000000000000:role/test-role-eks-cluster" }
}
override_resource {
  target          = aws_iam_role.nodes
  override_during = plan
  values          = { "arn" : "arn:aws:iam::000000000000:role/test-role-eks-node" }
}
override_resource {
  target          = aws_iam_role.cni
  override_during = plan
  values          = { "arn" : "arn:aws:iam::000000000000:role/test-role-cni" }
}
override_resource {
  target          = aws_eks_addon.vpc_cni
  override_during = plan
  values          = { "arn" : "arn:aws:eks:ca-central-1:000000000000:addon/test-eks/vpc-cni/00000000-0000-0000-0000-000000000001" }
}
override_resource {
  target          = aws_eks_addon.kube_proxy
  override_during = plan
  values          = { "arn" : "arn:aws:eks:ca-central-1:000000000000:addon/test-eks/kube-proxy/00000000-0000-0000-0000-000000000001" }
}
override_resource {
  target          = aws_eks_addon.coredns
  override_during = plan
  values          = { "arn" : "arn:aws:eks:ca-central-1:000000000000:addon/test-eks/coredns/00000000-0000-0000-0000-000000000001" }
}
override_resource {
  target          = aws_eks_access_entry.namespace["reader"]
  override_during = plan
  values          = { "access_entry_arn" : "arn:aws:eks:ca-central-1:000000000000:access-entry/test-eks/role/test-reader/00000000" }
}
override_resource {
  target          = aws_eks_access_entry.namespace["deployer"]
  override_during = plan
  values          = { "access_entry_arn" : "arn:aws:eks:ca-central-1:000000000000:access-entry/test-eks/role/test-deployer/00000000" }
}

run "agent_is_managed_unless_excluded" {
  command = plan
  variables {
    expected_scope           = { "environment" : "dev", "partition" : "aws", "region" : "ca-central-1", "account_id" : "000000000000" }
    network_reference        = { "interface_version" : 1, "scope" : { "environment" : "dev", "partition" : "aws", "region" : "ca-central-1", "account_id" : "000000000000" }, "routing_mode" : "per_az", "vpc_id" : "vpc-0123456789abcdef0", "vpc_cidr" : "10.70.0.0/16", "private_subnet_ids" : { "private-a" : "subnet-00000000000000001", "private-b" : "subnet-00000000000000002" }, "public_subnet_ids" : { "public-a" : "subnet-00000000000000003" }, "subnet_azs" : { "private" : { "private-a" : "ca-central-1a", "private-b" : "ca-central-1b" } }, "private_route_table_ids_by_subnet" : { "private-a" : "rtb-00000000000000001", "private-b" : "rtb-00000000000000002" }, "public_route_table_id" : "rtb-00000000000000003", "nat_gateway_ids_by_az" : { "ca-central-1a" : "nat-00000000000000001" } }
    name_prefix              = "test"
    kubernetes_version       = "1.34"
    service_ipv4_cidr        = "172.20.0.0/16"
    cluster_subnet_keys      = ["private-a", "private-b"]
    node_group               = { "subnet_keys" : ["private-a"], "instance_type" : "m6i.large", "ami_type" : "AL2023_x86_64_STANDARD", "release_version" : "1.34.0-20260101", "disk_size_gib" : 30, "min_size" : 1, "desired_size" : 1, "max_size" : 2 }
    bootstrap_admin_role_arn = "arn:aws:iam::000000000000:role/test-platform-bootstrap"
    api_client_cidrs         = ["10.70.20.0/24"]
    node_https_egress_cidrs  = ["203.0.113.0/24"]
    addon_versions           = { "vpc_cni" : "v1.20.0-eksbuild.1", "coredns" : "v1.12.0-eksbuild.1", "kube_proxy" : "v1.34.0-eksbuild.1" }
  }
  assert {
    condition     = !contains(keys(aws_eks_cluster.this.tags), "GuardDutyManaged")
    error_message = "Without an exclusion the cluster stays covered by the automatic agent management."
  }
}

run "excluded_test_cluster_is_tagged" {
  command = plan
  variables {
    expected_scope            = { "environment" : "dev", "partition" : "aws", "region" : "ca-central-1", "account_id" : "000000000000" }
    network_reference         = { "interface_version" : 1, "scope" : { "environment" : "dev", "partition" : "aws", "region" : "ca-central-1", "account_id" : "000000000000" }, "routing_mode" : "per_az", "vpc_id" : "vpc-0123456789abcdef0", "vpc_cidr" : "10.70.0.0/16", "private_subnet_ids" : { "private-a" : "subnet-00000000000000001", "private-b" : "subnet-00000000000000002" }, "public_subnet_ids" : { "public-a" : "subnet-00000000000000003" }, "subnet_azs" : { "private" : { "private-a" : "ca-central-1a", "private-b" : "ca-central-1b" } }, "private_route_table_ids_by_subnet" : { "private-a" : "rtb-00000000000000001", "private-b" : "rtb-00000000000000002" }, "public_route_table_id" : "rtb-00000000000000003", "nat_gateway_ids_by_az" : { "ca-central-1a" : "nat-00000000000000001" } }
    name_prefix               = "test"
    kubernetes_version        = "1.34"
    service_ipv4_cidr         = "172.20.0.0/16"
    cluster_subnet_keys       = ["private-a", "private-b"]
    node_group                = { "subnet_keys" : ["private-a"], "instance_type" : "m6i.large", "ami_type" : "AL2023_x86_64_STANDARD", "release_version" : "1.34.0-20260101", "disk_size_gib" : 30, "min_size" : 1, "desired_size" : 1, "max_size" : 2 }
    bootstrap_admin_role_arn  = "arn:aws:iam::000000000000:role/test-platform-bootstrap"
    api_client_cidrs          = ["10.70.20.0/24"]
    node_https_egress_cidrs   = ["203.0.113.0/24"]
    addon_versions            = { "vpc_cni" : "v1.20.0-eksbuild.1", "coredns" : "v1.12.0-eksbuild.1", "kube_proxy" : "v1.34.0-eksbuild.1" }
    guardduty_agent_exclusion = "Short-lived test cluster without workloads"
  }
  assert {
    condition     = aws_eks_cluster.this.tags["GuardDutyManaged"] == "false"
    error_message = "The exclusion must be the documented cluster tag."
  }
}
