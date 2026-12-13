# AppDynamics Controller configuration

**NOT_ACTIVATED / NOT_VERIFIED.** ADOT exports telemetry through OTIG to
the Controller using the existing Kubernetes templates. This Python standard
library tool separately describes two disabled Health Rules and one disabled
notification Policy in one dedicated Controller Application per environment.
It does not provision an Application, API client, Action, OTIG package or secret.

## Inputs and effective settings

| Input | Classification | Contract |
| --- | --- | --- |
| `schema`, `selection` | Fixed | `appdynamics-controller-config/v1`, `splunk_appdynamics`. No effective Selection or Handoff binding yet |
| `project`, `environment` | DUMMY / scope | Replace `project` and specify the approved `dev`, `stg` or `prod` scope |
| `application_id`, `application_name` | EXTERNAL INPUT | Positive integer and exact name of the same dedicated Application |
| `notification_action_name` | EXTERNAL INPUT | Operator must verify an existing EMAIL Action and its recipients before any future apply. The tool cannot verify or modify Actions |
| `rules.*.metric_path` | EXTERNAL INPUT | Use the Application's metric browser to confirm each BT metric and unit. Leave missing metrics unresolved |
| `error-ratio`, `p95-latency` | Fixed candidates | Strictly above 5 percent (0–100 scale) or 1000 ms respectively. No unit conversion |
| `evaluation_minutes`, `wait_after_violation_minutes` | Fixed | 10-minute evaluation window and 5-minute wait. The window does not require ten consecutive minutes of violations |
| `owned_ids` | EXTERNAL INPUT | Initially null for new objects. Record confirmed IDs in the approved local copy for later runs |

All business transactions in the dedicated Application are in scope.
No data evaluates false for this scaled-to-zero candidate. The cross-environment
no-data policy remains open. The Policy references just these two rules for
critical opens and upgrades. Both creates and updates keep all objects disabled.

## Offline preview and activation boundary

`configure_controller.py [plan|apply] [--config PATH]` defaults to `plan` and
the adjacent `controller-config.json`. Use a complete, approved non-secret
configuration outside the repository for overrides. Never commit tenant
values, contacts or credentials. The offline preview lists logical names,
scope, missing inputs, thresholds and candidate operations without reading
remote state or credentials. It cannot establish a remote difference.

`ACTIVATION_ALLOWED = False` blocks apply before credential access, client
construction or network traffic. No CLI, configuration or environment switch
can lift it. Future use requires separate Owner approval, a reviewed gate
change, explicit scope and complete inputs. Enabling rules or policies requires
a separate design and authorization.

Future OAuth client credentials belong only in the operator environment.
`APPD_CONTROLLER_URL` is an HTTPS origin without `/controller`. Supply the
client name in `APPD_CLIENT_ID`, account in `APPD_ACCOUNT_NAME` and secret in
`APPD_CLIENT_SECRET`. The client joins the names with `@` and refreshes the
in-memory bearer token before expiry. HTTPS verifies certificates and hostnames.
Proxies and redirects are disabled. Calls are spaced at least one second apart
with a 30-second timeout and a 2 MiB response limit.

## Future reconciliation

Use one writer per Controller and Application. The tool checks Application
identity and all three objects before writes. Duplicate identities, unowned
name matches, missing owned objects, mismatched IDs, enabled objects or
unexpected settings stop reconciliation. Adoption requires an Owner decision.
Equivalent owned objects yield NOOP after documented defaults are accounted
for. The tool creates missing unowned objects or updates matching owned IDs
with complete payloads, handling both rules before the Policy.

Failures stop processing without automatic write retries or rollback deletes.
Retain the accepted names and IDs. If a response is lost, the Owner must
confirm existence and IDs before resuming. Register new IDs manually in the
external configuration. The script never rewrites it. Concurrent safety and
exactly-once creation are unproven.

Tenant metrics, edition, licence, API normalization and matching criteria
remain unverified. OTIG distribution and secrets, notification Action creation,
effective selection and formal activation remain outside this implementation.

## API references

- [Health Rule API 26.11](https://help.splunk.com/en/appdynamics-saas/extend-splunk-appdynamics/26.11.0/extend-splunk-appdynamics/splunk-appdynamics-apis/alert-and-respond-api/health-rule-api)
- [Policy API 26.11](https://help.splunk.com/en/appdynamics-saas/extend-splunk-appdynamics/26.11.0/extend-splunk-appdynamics/splunk-appdynamics-apis/alert-and-respond-api/policy-api)
- [API Clients 26.4](https://help.splunk.com/en/appdynamics-saas/extend-splunk-appdynamics/26.4.0/extend-splunk-appdynamics/splunk-appdynamics-apis/api-clients)
- [Alert and Respond API 26.11](https://help.splunk.com/en/appdynamics-saas/extend-splunk-appdynamics/26.11.0/extend-splunk-appdynamics/splunk-appdynamics-apis/alert-and-respond-api)
- [Controller REST JSON 26.2](https://help.splunk.com/en/appdynamics-on-premises/extend-appdynamics/26.2.0/extend-splunk-appdynamics/splunk-appdynamics-apis/using-the-controller-apis)
