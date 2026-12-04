from types import SimpleNamespace
import unittest
from unittest.mock import patch

import empty_bucket
import preflight


class CliEndpointContract(unittest.TestCase):
    def test_CI10_CI12_G2006_force_ignore_profile_and_refuse_overrides(self):
        approved=["s3api","get-bucket-versioning","--bucket","fixture"]
        caller={"AWS_IGNORE_CONFIGURED_ENDPOINT_URLS":"false"}
        with patch("preflight.subprocess.run",return_value=SimpleNamespace(returncode=0,stdout="{}")) as execute:
            self.assertEqual(preflight.run_aws("fake-cli",approved,caller),{})
            self.assertEqual(execute.call_args.kwargs["env"]["AWS_IGNORE_CONFIGURED_ENDPOINT_URLS"],"true")
            self.assertEqual(empty_bucket.aws_json("fake-cli",approved,caller),{})
            self.assertEqual(execute.call_args.kwargs["env"]["AWS_IGNORE_CONFIGURED_ENDPOINT_URLS"],"true")
            for args,env,reason in ((approved+["--endpoint-url","https://fixture.invalid"],{},
                                    "argument_endpoint"), (approved+["--no-verify-ssl"],{},"argument_endpoint"),
                                    (approved,{"AWS_ENDPOINT_URL_S3":"https://fixture.invalid"},"environment_endpoint")):
                before=execute.call_count
                with self.subTest(reason=reason), self.assertRaisesRegex(preflight.Rejected,reason):
                    preflight.run_aws("fake-cli",args,env)
                self.assertEqual(execute.call_count,before)
