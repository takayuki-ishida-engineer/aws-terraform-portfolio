"""Run the canary with a small double of the Synthetics library in Node.js. No network request leaves the machine."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

HERE = Path(__file__).resolve().parent
DRIVER = r"""
const Module = require('node:module');
const input = JSON.parse(process.argv[1]);
const seen = {};
const load = Module._load;
Module._load = function (name, ...rest) {
  if (name === '@aws/synthetics-puppeteer') {
    if (input.old) { const missing = new Error('missing'); missing.code = 'MODULE_NOT_FOUND'; throw missing; }
    seen.library = name;
  } else if (name === 'Synthetics') {
    seen.library = name;
  } else {
    return load.call(this, name, ...rest);
  }
  return { executeHttpStep: async (step, options, callback, config) => {
    Object.assign(seen, { step, options, config });
    const response = { statusCode: input.status, resume() { seen.resumed = true; }, destroy() { seen.destroyed = true; },
      async *[Symbol.asyncIterator]() { for (let i = 0; i < input.chunks; i += 1) { yield Buffer.alloc(1024, 'secret-body'); } } };
    await callback(response);
  } };
};
process.env.CANARY_ENDPOINT = input.endpoint;
require(process.argv[2]).handler().then(() => ({ ok: true }), error => ({ ok: false, message: error.message })).then(result => console.log(JSON.stringify({ ...result, seen })));
"""


def run(**changes):
    values = {"endpoint": "https://api.example.invalid/health", "status": 200, "chunks": 1, "old": False, **changes}
    done = subprocess.run([shutil.which("node"), "-e", DRIVER, json.dumps(values), str(HERE / "canary.js")], capture_output=True, text=True, timeout=30, check=True)
    return json.loads(done.stdout)


class CanaryTests(unittest.TestCase):
    def test_healthy_endpoint_without_headers_or_body_in_the_report(self):
        result = run()
        self.assertTrue(result["ok"])
        self.assertEqual((result["seen"]["library"], result["seen"]["options"]["hostname"], result["seen"]["options"]["port"]), ("@aws/synthetics-puppeteer", "api.example.invalid", 443))
        self.assertEqual(set(result["seen"]["config"].values()), {False})
        self.assertEqual(len(result["seen"]["config"]), 4)

    def test_older_runtime_name_still_works(self):
        self.assertEqual(run(old=True)["seen"]["library"], "Synthetics")

    def test_failure_text_holds_no_answer_and_no_address(self):
        for changes in ({"status": 503}, {"chunks": 65}):
            with self.subTest(changes=changes):
                result = run(**changes)
                self.assertFalse(result["ok"])
                self.assertNotRegex(result["message"], r"secret-body|example|https?:")

    def test_unsafe_addresses_are_refused_before_any_request(self):
        for endpoint in ("http://api.example.invalid/", "https://user:pw@api.example.invalid/", "https://api.example.invalid/?key=1", "https://192.0.2.1/", "https://localhost/", "https://api.example.invalid:8443/", ""):
            with self.subTest(endpoint=endpoint):
                result = run(endpoint=endpoint)
                self.assertFalse(result["ok"])
                self.assertNotIn("step", result["seen"])


if __name__ == "__main__":
    unittest.main()
