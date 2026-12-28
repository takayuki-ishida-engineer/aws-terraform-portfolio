"""Offline tests of the flow catalog: the committed Source agrees, and each kind of difference is refused."""
import copy
import json
from pathlib import Path
import unittest

import network_flows as subject

ROOT = Path(__file__).resolve().parents[2]
RULE = 'resource "aws_vpc_security_group_egress_rule" "web" {\n  cidr_ipv4 = "10.0.0.0/16"\n  from_port = 443\n  ip_protocol = "tcp"\n}\n'
NAME = "infra/modules/sample/main.tf#egress.web"


def catalog(**changes):
    flow = {"id": "FL-T-01", "source": "a", "destination": "b", "ports": [443], "protocols": ["tcp"], "path": "vpc-local",
            "dns": "none", "authentication": "IAM", "rules": [NAME], "policies": []}
    flow.update(changes)
    return {"schema": "network-flows-v1", "status": "x", "note": "x",
            "paths": {"vpc-local": "x", "inspected-egress": "x"}, "flows": [flow]}


class NetworkFlowTests(unittest.TestCase):
    def refused(self, reason, call, *arguments):
        with self.assertRaisesRegex(subject.FlowError, reason):
            call(*arguments)

    def test_committed_source_agrees(self):
        counts = subject.check(ROOT)
        self.assertGreaterEqual(counts["rules"], 40)
        self.assertGreaterEqual(counts["flows"], 25)

    def test_new_and_stale_rules_are_refused(self):
        rules = subject.terraform_rules({"infra/modules/sample/main.tf": RULE})
        self.assertEqual(subject.compare(catalog(), rules, set()), {"flows": 1, "rules": 1, "policies": 0})
        more = subject.terraform_rules({"infra/modules/sample/main.tf": RULE + RULE.replace('"web"', '"other"')})
        self.refused("rule_without_flow", subject.compare, catalog(), more, set())
        self.refused("flow_without_rule", subject.compare, catalog(), {}, set())
        self.refused("policy_difference", subject.compare, catalog(), rules, {"kubernetes/new.yaml"})

    def test_open_rules_need_the_inspected_path(self):
        opened = subject.terraform_rules({"infra/modules/sample/main.tf": RULE.replace("10.0.0.0/16", "0.0.0.0/0")})
        self.refused("open_rule", subject.compare, catalog(), opened, set())
        subject.compare(catalog(path="inspected-egress"), opened, set())
        other_port = {key: body.replace("443", "22") for key, body in opened.items()}
        self.refused("open_rule", subject.compare, catalog(path="inspected-egress"), other_port, set())
        everything = {key: body.replace('"tcp"', '"-1"') for key, body in subject.terraform_rules(
            {"infra/modules/sample/main.tf": RULE}).items()}
        self.refused("all_protocols", subject.compare, catalog(), everything, set())

    def test_inline_and_legacy_rules_are_refused(self):
        inline = 'resource "aws_security_group" "x" {\n  ingress {\n    from_port = 22\n  }\n}\n'
        self.refused("unsupported_rule_form", subject.terraform_rules, {"infra/modules/sample/main.tf": inline})
        self.refused("unsupported_rule_form", subject.terraform_rules,
                     {"infra/modules/sample/main.tf": 'resource "aws_security_group_rule" "x" {\n}\n'})
        self.refused("unsupported_rule_form", subject.terraform_rules, {"infra/modules/sample/main.tf.json": json.dumps(
            {"resource": {"aws_security_group": {"x": {"egress": []}}}})})

    def test_a_policy_alone_is_no_path_between_nodes(self):
        policy = {"rules": [], "policies": ["kubernetes/a.yaml"]}
        self.refused("flow_without_rule_or_reason", subject.load, json.dumps(catalog(**policy)))
        self.refused("flow_without_rule_or_reason", subject.load, json.dumps(catalog(no_rule="same node")))
        self.refused("no_rule_reason", subject.load, json.dumps(catalog(**policy, no_rule="later")))
        self.refused("no_rule_reason", subject.load, json.dumps(catalog(**policy, no_rule="no connection")))
        subject.load(json.dumps(catalog(**policy, no_rule="same node")))
        rules = subject.terraform_rules({"infra/modules/sample/main.tf": RULE})
        borrowed = catalog()
        borrowed["flows"].append(catalog(id="FL-T-02", rules=[], shared=[NAME])["flows"][0])
        subject.compare(subject.load(json.dumps(borrowed)), rules, set())
        borrowed["flows"][1]["shared"] = [NAME + "x"]
        self.refused("shared_rule_missing", subject.compare, borrowed, rules, set())

    def test_a_port_table_counts_row_by_row(self):
        path = "infra/services/prod/sample/flows.tf"
        table = ("locals {\n  workload_node_table = {\n    api  = { port = 8080, use = local.open }\n"
                 "    data = { port = 9090, use = local.open || local.more }\n  }\n}\n")
        out, back = (f'resource "aws_vpc_security_group_{way}_rule" "peer" {{\n  for_each = local.workload_node_rules\n  ip_protocol = "tcp"\n}}\n'
                     for way in ("egress", "ingress"))
        rules = subject.terraform_rules({path: table + out + back})
        names = [f"{path}#{way}.peer[{row}]" for way in ("egress", "ingress") for row in ("api", "data")]
        self.assertEqual(sorted(rules), sorted(names))
        both = {"ports": [8080, 9090]}
        subject.compare(catalog(**both, rules=names), rules, set())
        self.refused("port_difference", subject.compare, catalog(ports=[8080], rules=names), rules, set())
        self.refused("rule_without_flow", subject.compare, catalog(**both, rules=names[:3]), rules, set())
        single = subject.terraform_rules({path: table + out})
        self.refused("rule_without_counterpart", subject.compare, catalog(**both, rules=names[:2]), single, set())
        for broken in (table.replace("9090", "8080"), table.replace("port = 9090", "port = var.port"), table.replace("node_table", "other_table")):
            self.refused("rule_table", subject.terraform_rules, {path: broken + out + back})

    def test_catalog_shape(self):
        subject.load(json.dumps(catalog()))
        doubled = catalog()
        doubled["flows"].append(copy.deepcopy(doubled["flows"][0]))
        for reason, document in {"duplicate_flow": doubled, "unknown_path": catalog(path="internet"),
                                 "flow_without_source": catalog(rules=[]), "empty_field": catalog(authentication=""),
                                 "flow_fields": catalog(waiver="x")}.items():
            with self.subTest(reason):
                self.refused(reason, subject.load, json.dumps(document))


if __name__ == "__main__":
    unittest.main()
