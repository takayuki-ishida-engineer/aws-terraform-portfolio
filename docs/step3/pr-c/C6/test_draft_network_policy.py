"""C6 draft preserves the activation boundary and its required edge."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[4]


class NetworkPolicyDraft(unittest.TestCase):
    def test_np2b_requires_exact_network_binding_without_activation(self):
        contract = json.loads(Path(__file__).with_name("m2a-contract.json").read_text())
        rows = json.loads((ROOT / "infra/catalog/routes.d/C6.json").read_text())
        self.assertEqual(contract["original_start_gate"], "NP-2B PAUSED")
        self.assertFalse(contract["formal_writer"])
        self.assertIn("B-05", contract["open_gates"])
        self.assertFalse(rows["authorizes_execution"])
        self.assertEqual(rows["effective_route"], "BLOCKED_PENDING_EFFECTIVE_BINDINGS")
        self.assertEqual({edge["edge_id"] for edge in rows["edge_contracts"]} | set(rows["unknown_edges"]),
                         set(contract["interface_edges"]))
