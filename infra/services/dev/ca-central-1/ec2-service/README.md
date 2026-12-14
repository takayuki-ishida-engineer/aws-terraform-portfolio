# DEV ec2-service draft

This root composes `ec2_asg_service`. Its input and output contracts are in [main.tf.json](main.tf.json) and [operator-contract.tf.json](operator-contract.tf.json).

| Value | Effective configuration | Source |
|---|---|---|
| Region and scope | DEV, ca-central-1, synthetic committed account | Root override in `terraform.tfvars` |
| State | Local and per-root | Root fixed in `backend.tf` |
| Tool declarations | Terraform 1.17.0 and AWS Provider 6.72.0 | Root fixed in `versions.tf` |
| Resource configuration | Null | Root fixed for the draft in `features.auto.tfvars` and validation |
| Operator contract | Typed optional input; unresolved values require scoped evidence | Root input |

Terraform supplies the default project, environment and managed tags. Child modules supply resource-specific Name and service tags on supported resources.

The root remains an offline candidate. Provider lock adoption, real scope binding and any use requiring the operator workflow remain subject to Q3 and the original gates.

## Source integration constraints

Only a valid scoped and digest-pinned arm64 manifest can supply the offline AMI ID. The x86_64 Packer recipe conflicts with that contract. The synthetic t4g.micro fixture cannot resolve it. B11 and Owner A5/Q3 must reconcile recipe, architecture and instance compatibility before any nonfixture path. Instance type remains blocked. ASG creation stays disabled even for fixtures.

The launch template requires IMDSv2 with hop limit one, IPv6 metadata and metadata tags disabled, and a private primary interface. Independently establish encrypted boot snapshot and launch permissions. Packer encrypt_boot and candidate IDs prove no launch or runtime readiness. Developer access remains separate.
