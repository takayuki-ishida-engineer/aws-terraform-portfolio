"""Archive objects made in memory: complete, cut, without origin and with a loop."""
import gzip
import json
import unittest

import read_archive


def record(**changes):
    value = {"messageType": "DATA_MESSAGE", "owner": "000000000000", "logGroup": "/project/prod/api", "logStream": "s-1", "subscriptionFilters": ["f"],
             "logEvents": [{"id": "1", "timestamp": 1, "message": "a"}, {"id": "2", "timestamp": 2, "message": "b"}], **changes}
    return gzip.compress(json.dumps(value).encode())


class ArchiveTests(unittest.TestCase):
    def read(self, data):
        return list(read_archive.events(data, "000000000000"))

    def test_records_one_after_the_other_keep_their_origin(self):
        rows = self.read(record() + record(messageType="CONTROL_MESSAGE", logEvents=[]) + record(logStream="s-2"))
        self.assertEqual([(row["log_stream"], row["id"]) for row in rows], [("s-1", "1"), ("s-1", "2"), ("s-2", "1"), ("s-2", "2")])

    def test_problems_stop_the_reader(self):
        for data, reason in ((record()[:-4], "CUT_RECORD"), (record() + b"plain text", "NOT_GZIP"), (gzip.compress(b"text"), "NOT_JSON"), (record(logGroup=""), "WITHOUT_ORIGIN"),
                             (gzip.compress(b'{"message": "extracted line"}'), "WITHOUT_ORIGIN"), (record(owner="111111111111"), "OTHER_ACCOUNT"), (record(logGroup="/aws/kinesisfirehose/x"), "ARCHIVES_ITSELF")):
            with self.subTest(reason=reason), self.assertRaisesRegex(read_archive.Broken, reason):
                self.read(data)


if __name__ == "__main__":
    unittest.main()
