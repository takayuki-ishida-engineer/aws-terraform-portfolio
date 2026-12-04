from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("datadog_endpoint_binding", Path(__file__).with_name("datadog_endpoint_binding.py"))
binding = importlib.util.module_from_spec(spec)
spec.loader.exec_module(binding)


class DatadogEndpoint(unittest.TestCase):
    def setUp(self):
        self.url = "https://otlp.us3.datadoghq.com/v1/traces"
        self.row = {"site": "US3", "signal": "OTLP_HTTP_TRACES", "host": "otlp.us3.datadoghq.com",
                    "url": self.url, "auth_header_name": "dd-api-key"}

    def check(self, rows, **delta):
        raw = json.dumps({"improved_rows": rows}).encode()
        return binding.trace_endpoint(raw, **dict(expected_sha256=sha256(raw).hexdigest(),
                                      site="US3", configured_url=self.url) | delta)

    def test_documented_trace_route_keeps_activation_blocked(self):
        self.assertEqual(self.check([self.row]), {"status": "DOCUMENTARY_ENDPOINT", "activation": "BLOCKED",
                                                  "url": self.url, "runtime": "NOT_TESTED"})

    def test_missing_or_duplicated_site_is_refused(self):
        for rows in ([], [self.row, self.row]):
            with self.subTest(rows=rows), self.assertRaisesRegex(ValueError, "endpoint-site-inventory"):
                self.check(rows)

    def test_downgrade_extra_path_cross_site_and_tampered_evidence_are_refused(self):
        for change in ({"configured_url": self.url.replace("https:", "http:")},
                       {"configured_url": self.url + "?extra=1"},
                       {"configured_url": self.url.replace("us3", "us5")},
                       {"expected_sha256": "0" * 64}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.check([self.row], **change)

    def test_noncanonical_host_and_wrong_header_are_refused(self):
        for row in (self.row | {"auth_header_name": "Authorization"},
                    self.row | {"host": "otlp.us3.datadoghq.com.example.invalid"}):
            with self.subTest(row=row), self.assertRaises(ValueError):
                self.check([row])
