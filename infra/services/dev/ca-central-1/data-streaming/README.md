# DEV data-streaming draft

This root composes `msk_cluster`, `msk_connect`, `flink_application`, `firehose_stream`. Its input and output contracts are in [main.tf.json](main.tf.json) and [operator-contract.tf.json](operator-contract.tf.json).

| Value | Effective configuration | Source |
|---|---|---|
| Region and scope | DEV, ca-central-1, synthetic committed account | Root override in `terraform.tfvars` |
| State | Local and per-root | Root fixed in `backend.tf` |
| Tool declarations | Terraform 1.17.0 and AWS Provider 6.72.0 | Root fixed in `versions.tf` |
| Resource configuration | Null | Root fixed for the draft in `features.auto.tfvars` and validation |
| Operator contract | Typed optional input; unresolved values require scoped evidence | Root input |

Terraform supplies the default project, environment and managed tags. Child modules supply resource-specific Name and service tags on supported resources.

The root remains an offline candidate. Provider lock adoption, real scope binding and any use requiring the operator workflow remain subject to Q3 and the original gates.

## Streaming source contracts

The original null-only configuration and synthetic fixtures retain their
addresses and behavior. The cluster fixture creates only a registry. Fixture
versions, role names, endpoints and revisions grant no operational authority.
The root designs, stack and child prepared inputs and schema configuration
have separate null-only gates. Q3 and O-06 remain unresolved. No runtime
versions, capacity, topics, schema bodies or routes have been approved here.

| Relationships | Source and remaining dependency |
| --- | --- |
| B242–243 | Managed MSK uses private IAM/TLS brokers. The independent Strimzi alternative retains mTLS. B09 owns effective selection. |
| B244, B252 | Glue registry and schema resources use a separately pinned streaming_schema_design. Schema-only selection is independent of MSK. Producers and Flink still require verified serializers and compatible definitions. |
| B245, B253 | Connect binds the versioned ZIP, approved configuration digest, actual plugin revision and IAM bootstrap. The legacy connector hint cannot qualify an artifact. |
| B246, B253 | Flink binds a pinned JAR and separate SQL, connector and route review. Private VPC settings do not start the application or prove that code consumes the projected bindings. |
| B247 | Firehose uses one MSK topic, PRIVATE connectivity, the cluster CreateVpcConnection policy and distinct source and destination roles. No automatic Glue decoding or format conversion is implied. |
| B248 | Strimzi Connect compatibility remains open. Neither MSK Connect nor the managed Firehose path accepts that source. |
| B249–251 | Only reviewed raw or processed S3 destinations with disjoint prefixes are candidates. Firehose errors stay under a separate prefix in the selected bucket. Warehouse delivery needs an exact E069 match and separate copy role. |

The scoped network capacity projection supplies private subnets and actual AZ
identities. Platform compute metadata supplies the custom application node SG.
Data streaming owns broker ingress and dedicated Connect and Flink SGs. Only
selected clients have TCP 9098 rules. Platform owns node egress in a later
phase. Broker internals, multi-VPC availability and cost, PrivateLink, service
ENIs, DNS, HTTPS endpoint SGs, S3, STS, Glue, free IPs and workload policies
remain BLOCKED pending B08F/B09/B10 and authorized qualification.

Storage supplies actual bucket pairs. The data key is mandatory for selected
artifact and delivery storage, independent of optional MSK and Flink CMKs.
Access has no usable identity-ref yet. B08F/G/B11 must resolve separate role
trust, boundaries, topic and group permissions, bucket prefixes and KMS grants.
B08E owns the warehouse side. B11 must qualify plugin, JAR, recovery, replay
and mTLS compatibility.

The boundary and connection candidates never authorize activation. B10 must
corroborate provenance and digests, actual topics, application-owned route
catalogs, schema compatibility and phase receipts. Stream-ref v1 stays MSK-only.
Both legacy producer payloads remain null and BLOCKED. No runtime verification
or provider qualification has been performed for these additions.

## Scoped selection candidate (B09B)

Managed MSK inputs and managed egress require amazon_msk. Self-managed Kafka needs an explicit Strimzi route and topic contract. Do not duplicate delivery across backends. Flink and Firehose may serve independent sources. Downstream self-managed delivery remains BLOCKED_CONTEXT pending private endpoint, mTLS, artifact and transport binding in B10/B11. Existing null drafts and independent fixture inputs retain their boundaries.

The optional technology_selection_reference is compared with independently configured scope. A null reference preserves independent baseline inputs. effective_selection_candidate remains BLOCKED with activation_permitted=false. BOUND_OFFLINE describes input consistency only. V1 digest metadata cannot establish provenance. B10 trusted selection and Q3 activation remain pending.
