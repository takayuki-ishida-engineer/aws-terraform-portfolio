# Sumo Logic configuration

The root supplies the Sumo Logic provider and isolates the tenant, project,
environment and source scope. This module owns a UTC hosted collector,
security partition and log monitors. It accepts no source credentials or URL.

Required strings are the project token, environment (dev, stg or prod) and
`security_category` under `<project>/<environment>/`. The required
`log_monitors` map supplies names and single-line queries beginning with
`_sourceCategory=<category> | `. Review query scope and the actual ingestion
schema separately. The prefix cannot enforce isolation. Retention defaults
to 365 days (1–5000, subject to entitlement). Email recipients default to
`[]`. Logs above zero over 15 minutes trigger critical alerts, evaluated
every five minutes with five minutes of delay. Zero resolves the alert.

Log monitors do not produce native CSE signals. `cse_match_rules` defaults
to `{}`. Each stable key supplies a unique name, normalized-record expression,
name and description expressions, optional summary (null), nonempty entity
type/expression selectors and integer severity 1–10. Extra tags default to
`[]` alongside project, environment and managed tags. Suppression defaults
to 3600000 ms and must be a positive integer below 604800000 ms. Rules
are disabled and non-prototype with constant severity. Review tenant license,
record mapping, expression syntax, account scope and built-in overlap before
any separate activation. B06 must supply actual detection content.

Outputs are `collector_id`, `partition_name` and `cse_rule_ids` (empty
by default). Runtime behavior and delivery remain NOT_VERIFIED.
