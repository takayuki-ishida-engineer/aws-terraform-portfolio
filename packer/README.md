# Packer images (pre-implementation, local Source candidates)

Nothing here has been built or run. FU A5 stays BLOCKED (`m2a-ami-contract.json`): the
Packer binary and plugin approvals, the reviewed source AMI, the signed RPM manifest and
the build itself are separate authorized steps. No AMI is published.

| Template | Image | Playbooks (in order) |
| --- | --- | --- |
| `ec2-service.pkr.hcl` | private EC2 service image | `prepare-ec2-service.yml` (signed local RPMs), `harden-al2023.yml` (pass 7) |
| `developer-access.pkr.hcl` (pass 7) | developer access host (`<project>-<env>-ami-bastion-<UTC timestamp>`) | `prepare-ec2-service.yml`, `cloudwatch-agent.yml`, `developer-tools.yml`, `harden-al2023.yml` |

## Values and reasons

| Setting | Value | Reason |
| --- | --- | --- |
| Packer / amazon plugin | `= 1.16.2` / `= 1.8.4` | Existing pins |
| Build access | private subnet, no public IP, `ssh_interface = session_manager`, IMDSv2 required, hop limit 1 | No inbound path; same access model as the host |
| Boot volume | encrypted with the given KMS key | Encryption at rest |
| Instance type (developer access build) | `t3.small` | Build only; the host size is the root's `instance_type` |
| Hardening | sysctl network/kernel set, no core dumps, sshd disabled and masked for the next boot (not stopped during the build: the Session Manager interface tunnels SSH), no authorized keys, Amazon Time Sync `169.254.169.123`, auditd rules (identity, privilege, time, modules, root exec), persistent bounded journald, umask 027, shadow/gshadow 0000, unused filesystems and protocols disabled, machine-id and cloud-init state cleared before capture | Baseline for an SSM-only host; no internet NTP; audit trail on the host |
| Patching | immutable images: rebuild from the patched source AMI and replace the host; SSM Patch Manager (O5) reports compliance between rebuilds | No package repository is enabled on the host |
| CloudWatch agent | from the signed local RPM set; memory, disk and swap metrics in `CWAgent`; audit, SSM agent and dnf logs to `/<project>/<env>/ec2/bastion` (retention owned by Terraform: 30 / 90 / 365 days DEV / STG / PROD) | Host logs off the instance |
| Developer tooling | Kubernetes client 1.35.12 (dl.k8s.io checksum, matches `kubernetes_version` 1.35) and Helm 3.22.1 (reviewed lock checksum) pinned; k9s and the PostgreSQL client stay `REQUIRED_*` placeholders that fail the build until filled from official releases | Offline, pinned, no download on the host; no credentials or kubeconfig in the image |

## Wiring into the developer-access root (APPROVAL_BLOCKED)

The Core `developer_access` module and root contracts are pinned by their checkers:
the root resolves the AL2023 public SSM parameter
(`check_root.py` requires that exact `ami_id` line), and the module allows exactly one
managed policy (`AmazonSSMManagedInstanceCore`), no inline role policy and no user data
(`check_developer_access.py`). Using this image therefore needs an authorized Core
change, prepared as candidate patch
[`0012`](../docs/preimplementation/ci-patches/0012-developer-access-hardened-image.patch)
and not applied (the checkers `check_root.py` and `check_developer_access.py` need the
matching updates in the same authorized change):

1. Root: an optional `hardened_ami_id` (null keeps the public parameter), with the
   checker updated to accept either source.
2. Module: a CloudWatch agent policy limited to `logs:CreateLogStream`,
   `logs:PutLogEvents` and `logs:DescribeLogStreams` on the Terraform-owned log group
   `/<project>/<env>/ec2/bastion`, and `cloudwatch:PutMetricData` with the condition
   `cloudwatch:namespace = CWAgent`; the log group with retention 30 / 90 / 365 days and
   an optional CMK. The checker's single-policy rule changes accordingly.
3. FU A5 approval of the source AMI, the RPM manifest (including
   `amazon-cloudwatch-agent`), the tool pins and the `ansible.posix` collection pin.

The instance schedule chain (developer-access `instance-schedule.tf`, controller,
SQS/DLQ, EventBridge Scheduler in O5) is independent of the image and unchanged.
