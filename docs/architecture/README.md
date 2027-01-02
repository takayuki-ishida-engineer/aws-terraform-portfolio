# Reading the target architecture

Start with [the request paths](../../README.md#architecture) and follow the [request example](../production.md#follow-a-request-through-the-target-design). The reference is [commit 418f5407](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/tree/418f540774234c9537ca696085c1a0723c119351). It includes inactive configurations and templates. The [known limitations](../known-limitations.md) describe 227 correction groups and which of them were corrected later. No live deployment or complete system verification is claimed.

| Table | What to look up |
|---|---|
| [Relationships](relationships.md) | B001–B315 cover 125 DIRECT and 190 REFERENCE relationships. TR01–TR12 add 12 incident response references. |
| [External dependencies](external.md) | 17 dependencies across platform boundaries, including target registration, workload identity and GitOps. |
| [Image delivery](ecr.md) | Four relationships separate registry authorization, S3 layer retrieval, publishing and worker access. |
| [Technology choices](technology.md) | 22 capabilities. OR selects one primary option per capability. AND components can coexist. OPTIONAL extensions depend on their use case. CONTEXT entries add no selector. |

## Trace a request

Use B044 and B045 for DNS, then B046 for viewer HTTPS. B047 is a web ACL association. B048 and B053 describe certificates attached to endpoints. None of these controls forwards the request.

B049 describes the origin connection. B051 expands into two references in the diagram. A Lambda REQUEST authorizer evaluates the access token and origin proof. Cognito is the trusted token issuer. The private route follows B056–B058, B110 and B114. The load balancer passes TCP 443 through to gateway pods on 8443. Presentation of the backend stage client certificate remains unverified. B061 describes the separate HTTP API and Lambda path.

## Read the references

DIRECT and REFERENCE describe the original drawing plan. The integrated view has 128 connectors. Some expand a single relationship, while others show Kubernetes details such as ownership and selectors. The “Reading the overview” column identifies grouped connections, references and alternatives. An arrow toward a certificate or policy describes an association. Connector counts do not measure coverage or implementation.

Source paths are relative to the pinned repository. Flow IDs refer to the [network catalog](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/infra/catalog/network-flows.json). Empty source fields carry no implementation claim. The [PROD selection root](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/infra/services/prod/ca-central-1/technology-selection/main.tf) requires explicit Boolean inputs. Defaults and selections do not authorize activation.

TR01–TR12 explain the [incident response design](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/blob/418f540774234c9537ca696085c1a0723c119351/docs/threat-response.md). Signal intake and direct notification are separate. Decision and containment use different roles. The PROD input is held at null. Containment, notification delivery and recovery remain unverified.

## Read the symbols

To find the integrated AWS and Kubernetes diagram, open the [Architecture R6 pull request](https://github.com/takayuki-ishida-engineer/aws-terraform-portfolio/pulls?q=is%3Apr+in%3Atitle+%22Architecture+R6%22) and look for `Portfolio_Architecture_20270101_R6.pdf` in the comments. The PDF contains one zoomable page. Its bookmarks open the overview and 16 regions. Blue lines trace network or API calls. Green lines indicate data delivery. Gray dashes mark references, configuration and reconciliation. Red dashes mark conditional paths. A solid line carries no verification claim.

The EKS inset depicts a single cluster across zones. The namespace symbol identifies a namespace. Mixed-scope headings group resources by function. The unlettered puzzle symbol represents instances of custom resources. The policy, attachment and webhook configuration symbols stand for the Kubernetes objects identified by their captions. They introduce no additional cloud provider. The AWS load balancing symbol labeled “IP target group” refers to a registration target, not another load balancer.
