"""S8 draft admission stays gated while exact inputs are absent."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[4]


class AdmissionDraft(unittest.TestCase):
    def test_no_unqualified_supply_chain_inputs_selected(self):
        decision = json.loads(Path(__file__).with_name("m2a-contract.json").read_text())
        images = json.loads((ROOT / "scripts/supply-chain/m2a-image-contract.json").read_text())
        self.assertFalse(decision["formal_writer"])
        self.assertEqual(decision["readiness"], "BLOCKED")
        self.assertTrue({"B-02", "B-03", "B-07"} <= set(decision["open_gates"]))
        self.assertTrue(all(row["status"] == "BLOCKED" and row["value"] is None for row in decision["binding_inputs"]))
        self.assertEqual(images["status"], "BLOCKED")
        self.assertTrue(all(row["digest"] is None and row["provenance"] is None for row in images["new_images"].values()))
