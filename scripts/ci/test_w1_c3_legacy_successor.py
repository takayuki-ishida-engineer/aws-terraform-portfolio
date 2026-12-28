"""Seven independent historical guarantees on the adopted W1 OFFLINE host.
The four suite rosters are separately reviewed; no live CLI, state, credential,
provider, os identity mutation or actual authorization is used by these tests.
"""
from copy import deepcopy
import json
from pathlib import Path
import unittest

import test_w1_c3_candidate_reader as passive
import test_w1_c3_registered_reader as registered
import test_w1_c3_state_serial as serial
import w1_c3_registered_reader as host


# An independent name -> edge manifest, deliberately not generated from the graph.
EXPECTED = {
    "artifactory": "E093", "data-streaming": "E094", "data-warehouse": "E095",
    "database": "E096", "external-services": "E097", "network-protection": "E098",
    "network": "E099", "observability": "E100", "ops-automation": "E101",
    "platform-addons": "E102", "platform": "E103", "registry": "E104",
    "security-baseline": "E105", "vault-config": "E106",
}
TOP = Path(__file__).resolve().parents[2]
BASE = "infra/services/prod/ca-central-1/"
KEYS = {"technology_selection_reference", "selection_receipt_candidate"}


class LegacySeven(unittest.TestCase):
    def setUp(self):
        _, self.b, self.p, self.a, self.g, self.c = registered.fixtures()
        self.now = host.utc(passive.NOW)

    def evaluate(self, *, physical=None, authority=None, batch=None):
        return host.validate_subject({"physical": self.p if physical is None else physical,
                                      "authority": self.a if authority is None else authority},
                                     self.b if batch is None else batch, self.g, self.c, self.now)

    def test_L01_serial_bounds_are_identical_on_both_hosts(self):
        snap = self.p["producer"]
        for value in (0, 9007199254740991, -1, 9007199254740992, True, False, "0", 0.0, None):
            good = type(value) is int and 0 <= value <= 9007199254740991
            with self.subTest(value=value, kind=type(value).__name__):
                self.assertIs(serial.preflight._valid_state_serial(value), good)
                v = deepcopy(snap); v["state"]["serial"] = value
                if good:
                    self.assertIsNone(host.snapshot(v, "technology-selection", self.a["scope"]))
                else:
                    with self.assertRaisesRegex(host.Refused, "^local-nonsecret-identity$"):
                        host.snapshot(v, "technology-selection", self.a["scope"])

    def test_L02_reviewed_fourteen_edge_bijection(self):
        _, _, roots, *_ = host.reg_view(self.g, self.c)
        entries = self.g["edges"]
        self.assertEqual(len(entries), 14)
        self.assertEqual({x["consumer"]: x["edge_id"] for x in entries},
                         {n + ":selection-bound": edge for n, edge in EXPECTED.items()})
        self.assertEqual(set(roots), set(EXPECTED) | {"technology-selection"})
        self.assertEqual(len(set(EXPECTED.values())), 14)

    def test_L03_valid_coordinates_confer_no_operation(self):
        pairs = self.evaluate()
        self.assertEqual(set(pairs), set(EXPECTED.values()))
        for name, edge in EXPECTED.items():
            path = BASE + name
            with self.subTest(name=name):
                self.assertEqual(self.g["roots"][name]["source_root"], path)
                self.assertEqual(self.p["consumers"][edge]["source"]["source_root"], path)
                directory = TOP / path
                self.assertEqual(directory.resolve(strict=True), directory)
                self.assertTrue(directory.is_dir())
                leaf = directory / "technology-selection-input.tf"
                self.assertFalse(leaf.is_symlink(), "expected a regular source entry")
                self.assertTrue(leaf.is_file())
                self.assertEqual(set(pairs[edge]), KEYS)
        # This design-only root is not added to the existing DEV operational host.
        old = json.loads((TOP / "scripts/local-workflow/root_catalog.json").read_bytes())
        self.assertEqual(old["version"], 1)
        self.assertNotIn("external-services", {x["root_id"] for x in old["roots"]})
        self.assertEqual(self.g["roots"]["external-services"]["backend_modes"], ["LOCAL"])
        self.assertIsNone(self.g["roots"]["external-services"]["s3_key_template"])
        self.assertFalse({"witness", "activation", "approval"} & set(pairs))

    def test_L04_reject_wrong_catalog_name_scope_and_extra(self):
        # A predecessor numeric version is not an authorization or a compatibility alias.
        for version in (2, 3, True):
            graph = deepcopy(self.g); graph["generation_schema"] = version
            with self.subTest(version=version), self.assertRaisesRegex(host.Refused, "^catalog-pin$"):
                host.reg_view(graph, self.c)
        altered = deepcopy(self.p)
        altered["consumers"]["E103"]["source"]["source_root"] = BASE + "unknown"
        with self.assertRaisesRegex(host.Refused, "^source$"):
            self.evaluate(physical=altered)
        for field, value, reason in (("environment", "dev", "scope"), ("region", "us-east-1", "scope"),
                                     ("partition", "aws-cn", "scope"), ("account_id", "000000000000", "scope-account"),
                                     ("project", "fixture-", "scope-project")):
            batch = deepcopy(self.b)
            row = batch["by_edge"]["E093"]; p = row["technology_selection_reference"]
            p["scope"][field] = value
            row["selection_receipt_candidate"]["payload_sha256"] = host.digest(p)
            with self.subTest(field=field), self.assertRaisesRegex(passive.CandidateRejected, "^" + reason + "$"):
                self.evaluate(batch=batch)
        auth = deepcopy(self.a); auth["scope"]["extra"] = "not-registered"
        with self.assertRaisesRegex(host.Refused, "^fields$"):
            self.evaluate(authority=auth)

    def test_L05_shortest_trusted_cap_allows_equality_only_offline(self):
        # The fixture's ticket end equals its issuer/reader/reservation/envelope/evidence
        # limit; the independently supplied approval lasts longer, and now < ticket end.
        pair = self.evaluate()["E106"]
        self.assertEqual(set(pair), KEYS)
        cap = self.b["by_edge"]["E106"]["observed_caps"]
        ticket_end = pair["selection_receipt_candidate"]["expires_at"]
        self.assertEqual(ticket_end, min(cap["approval_end"], cap["issuer_end"],
                         cap["reader_end"], cap["reservation_end"], cap["envelope_end"],
                         *cap["evidence_ends"].values()))
        self.assertLess(self.now, host.utc(ticket_end))
        self.assertEqual(cap["approval_end"], "2030-01-01T00:15:00Z")

        # Preserve the old two-evidence positive separately from the coequal case.
        # Authoritative input and physical envelope are built first, not from the batch.
        edge = "E106"
        phys, auth, batch = deepcopy(self.p), deepcopy(self.a), deepcopy(self.b)
        env = phys["envelopes"][edge]
        ctx = auth["contexts"][edge]
        first, = env["evidence_refs"]
        second = "EV-FIXTURE-E106-SECOND"
        earliest = "2030-01-01T00:06:00Z"
        later = "2030-01-01T00:07:00Z"
        catalog = ctx["evidence_catalog"]
        catalog[first]["expires_at"] = earliest
        catalog[second] = {**deepcopy(catalog[first]), "expires_at": later, "sha256": "7" * 64}
        env["evidence_refs"].append(second)
        ctx["retrieved_at"] = "2029-12-31T23:45:00Z"
        limits = auth["deadlines"][edge]
        limits.update(issuer_end="2030-01-01T00:11:00Z",
                      reservation_end="2030-01-01T00:12:00Z",
                      reader_end="2030-01-01T00:13:00Z")
        ctx.pop("context_sha256")
        ctx["context_sha256"] = host.digest(ctx)

        row = batch["by_edge"][edge]
        row["selection_receipt_candidate"]["expires_at"] = earliest
        other_caps = (limits["issuer_end"], limits["reader_end"], limits["reservation_end"],
                      ctx["approvals"][env["approval_ref"]]["expires_at"], env["expires_at"])
        self.assertLess(earliest, later)
        self.assertTrue(all(later < end for end in other_caps))
        row["observed_caps"] = {**limits, "approval_end": other_caps[3], "envelope_end": other_caps[4],
                                "context_retrieved_at": ctx["retrieved_at"],
                                "evidence_ends": {ref: catalog[ref]["expires_at"] for ref in env["evidence_refs"]}}
        pairs = self.evaluate(physical=phys, authority=auth, batch=batch)
        self.assertEqual(set(pairs), set(EXPECTED.values()))
        self.assertEqual(set(pairs[edge]), KEYS)
        self.assertEqual(pairs[edge]["selection_receipt_candidate"]["expires_at"], earliest)

        # A still-fresh but one-second-shorter trusted record invalidates the same
        # ticket. Stale submitted caps cannot supersede authority; matching caps
        # must also fail because the requested ticket now outlives the evidence.
        shorter = "2030-01-01T00:05:59Z"
        self.assertLess(self.now, host.utc(shorter))
        catalog[first]["expires_at"] = shorter
        ctx.pop("context_sha256")
        ctx["context_sha256"] = host.digest(ctx)
        with self.subTest(case="trusted-shorter-with-stale-submitter"):
            with self.assertRaisesRegex(host.Refused, "^authority-caps$"):
                self.evaluate(physical=phys, authority=auth, batch=batch)
        row["observed_caps"]["evidence_ends"][first] = shorter
        with self.subTest(case="trusted-shorter-with-matching-submitter"):
            with self.assertRaisesRegex(passive.CandidateRejected, "^evidence-deadline$"):
                self.evaluate(physical=phys, authority=auth, batch=batch)

    def test_L06_reject_every_untrusted_or_expired_window(self):
        # The positive fixture independently passed through the same API in L05.
        early = "2030-01-01T00:09:59Z"
        for key, value, why in (
                ("evidence_ends", {"a": passive.END, "b": early}, "evidence-deadline"),
                ("evidence_ends", {}, "evidence-set"), ("reader_end", early, "deadline"),
                ("issuer_end", early, "deadline"), ("reservation_end", early, "deadline"),
                ("approval_end", early, "deadline"), ("envelope_end", early, "deadline"),
                ("approval_end", "2030-01-01T00:15:01Z", "window"),
                ("approval_end", "2030-01-01T00:00:00Z", "window"),
                ("context_retrieved_at", "2029-12-31T23:39:59Z", "window"),
                ("issued_at", "2030-01-01T00:05:01Z", "window"),
                ("reader_end", "2030-01-01T00:10:00+00:00", "utc-second")):
            b = deepcopy(self.b); b["by_edge"]["E106"]["observed_caps"][key] = value
            with self.subTest(key=key, value=value), self.assertRaisesRegex(passive.CandidateRejected, "^" + why + "$"):
                self.evaluate(batch=b)
        self.now = host.utc(passive.END)
        with self.assertRaisesRegex(passive.CandidateRejected, "^window$"):
            self.evaluate()

    def test_L07_any_missing_observation_refuses_the_entire_projection(self):
        for name, edge in EXPECTED.items():
            for part in ("consumers", "envelopes", "contexts", "deadlines"):
                phys, auth = deepcopy(self.p), deepcopy(self.a)
                group = phys if part in ("consumers", "envelopes") else auth
                del group[part][edge]
                with self.subTest(root=name, missing=part), self.assertRaisesRegex(host.Refused, "^fields$"):
                    self.evaluate(physical=phys, authority=auth)
        with self.assertRaisesRegex(host.Refused, "^fields$"):
            self.evaluate(physical={}, authority={})


# Independent, immutable review rosters. No scanning arbitrary repository files.
SUITES = (
    ("HOST7", LegacySeven, (
        "test_L01_serial_bounds_are_identical_on_both_hosts",
        "test_L02_reviewed_fourteen_edge_bijection",
        "test_L03_valid_coordinates_confer_no_operation",
        "test_L04_reject_wrong_catalog_name_scope_and_extra",
        "test_L05_shortest_trusted_cap_allows_equality_only_offline",
        "test_L06_reject_every_untrusted_or_expired_window",
        "test_L07_any_missing_observation_refuses_the_entire_projection",
    )),
    ("PASSIVE9", passive.W1PassiveCandidate, (
        "test_screens_full_set_but_returns_no_receipt",
        "test_unpinned_domain_source_is_refused",
        "test_requires_all_edges_and_no_foreign_edge",
        "test_no_duplicate_or_noncanonical_input_type",
        "test_raw_unexpected_and_missing_keys",
        "test_bad_selection_values_and_scope",
        "test_mixed_generations_and_wrong_edge",
        "test_last_row_each_deadline_is_binding",
        "test_utc_second_and_half_open_window",
    )),
    ("SERIAL3", serial.W1StateSerial, (
        "test_safe_integer_type_and_bound",
        "test_approval_and_observed_reject_bad_types_independently",
        "test_metadata_parser_with_mocked_process_only",
    )),
    ("REGISTERED14", registered.RegisteredReader, (
        "test_full_receipt_offline_only_and_readback_without_republication",
        "test_unregistered_and_wrong_role_and_generation",
        "test_issuer_cannot_receive_or_self_appoint",
        "test_omitted_edge_or_extra_receipt_field",
        "test_cross_scope_tree_state_and_input_mix",
        "test_envelope_approval_and_evidence_bind_subject",
        "test_revoke_is_terminal_and_observable",
        "test_requires_both_fresh_observations",
        "test_cutoff_equal_not_valid",
        "test_unique_approval_across_generation_rolls_back_no_subset",
        "test_legacy_graph_and_catalog_remain_separate",
        "test_locked_database_exposes_no_partial_receipt",
        "test_reject_clock_rollback_and_missing_guard_caps",
        "test_out_of_gen_prior_reg_and_author_alias_rejected",
    )),
)


class ExactResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.passed = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed.append(test.id())


def run_reviewed():
    for label, case, names in SUITES:
        observed = unittest.defaultTestLoader.getTestCaseNames(case)
        if len(names) != len(set(names)) or set(observed) != set(names) or len(observed) != len(names):
            raise SystemExit("W1 C3 fixed roster mismatch: " + label)
        suite = unittest.TestSuite(case(name) for name in names)
        identities = [test.id() for test in suite]
        result = unittest.TextTestRunner(verbosity=2, resultclass=ExactResult).run(suite)
        if (not result.wasSuccessful() or result.skipped or result.expectedFailures
                or result.unexpectedSuccesses or result.testsRun != len(names)
                or result.passed != identities or len(set(identities)) != len(names)):
            raise SystemExit("W1 C3 incomplete or unequal outcomes: " + label)
        print("W1 C3", label, "passed exactly", len(names), "approved identities")


if __name__ == "__main__":
    run_reviewed()
