# Image delivery

[Architecture guide](README.md) · [Known limitations](../known-limitations.md)

These entries describe the target design at `418f5407`. They do not establish live connectivity or authorize activation.

| ID | Relationship | Meaning | Scope | Related design IDs | Evidence at 418f5407 |
| --- | --- | --- | --- | --- | --- |
| ECR-01 | Worker → ECR API and Docker registry | Use the ecr.api endpoint for authorization and ecr.dkr for registry access. PROD requires matching policy bindings. | Design and source constraints. No successful publication or pull asserted. | B128–B133 | infra/services/prod/ca-central-1/network/variables.tf |
| ECR-02 | Worker → AWS-managed S3 layer bucket | Retrieve layers through the S3 gateway endpoint. Its route belongs to the private route tables. It has no interface ENI. | Design and source constraints. No successful publication or pull asserted. | B134–B137 | infra/modules/vpc/endpoints.tf |
| ECR-03 | Authorized publisher → ECR | The application publisher and mirror writer have separate repository scopes. Credential-free CI grants neither role. | Design and source constraints. No successful publication or pull asserted. | B011, B016, B018, B020, B021 | infra/services/prod/ca-central-1/registry/delivery.tf |
| ECR-04 | Managed and dynamic workers → registry and layers | Both worker types need the same access pattern. Karpenter installation is blocked. The Artifactory choice does not replace locked ECR dependencies or change the MWAA dbt repository check. | Design and source constraints. No successful publication or pull asserted. | B132, B133, B135, B137, B314, B315 | data/dags/warehouse_dbt.py |
