"""O2 synthetic alarm/event pattern and suppression fixtures; no AWS SDK or mutation."""
import copy
import unittest

ALARM = 'arn:aws:cloudwatch:ca-central-1:000000000000:alarm:fixture-alarm'


def classify(event, expected_alarm, seen_ids, suppressed):
    # Deliberately small candidate subset of alarm-state-change event matching.
    # Do not infer real EventBridge delivery or CloudWatch suppression semantics.
    if type(suppressed) is not bool or not isinstance(seen_ids, frozenset):
        raise ValueError('typed fixture context required')
    if (event.get('source') != 'aws.cloudwatch' or
        event.get('detail-type') != 'CloudWatch Alarm State Change' or
        event.get('account') != '000000000000' or event.get('region') != 'ca-central-1' or
        event.get('resources') != [expected_alarm]):
        return 'REJECTED_PATTERN'
    detail = event.get('detail')
    if not isinstance(detail, dict) or detail.get('state') != {'value': 'ALARM'}:
        return 'REJECTED_PATTERN'
    identity = event.get('id')
    if not isinstance(identity, str) or not identity:
        return 'REJECTED_PATTERN'
    if identity in seen_ids:
        return 'REPLAY_NO_MUTATION'
    if suppressed:
        return 'SUPPRESSED_NO_MUTATION'
    return 'MATCHED_FIXTURE_ONLY'


class Draft(unittest.TestCase):
    def setUp(self):
        self.event = {'id': 'fixture-1', 'source': 'aws.cloudwatch', 'detail-type': 'CloudWatch Alarm State Change',
                      'account': '000000000000', 'region': 'ca-central-1', 'resources': [ALARM],
                      'detail': {'state': {'value': 'ALARM'}}}

    def test_O2_D01_exact_pattern(self):
        self.assertEqual(classify(self.event, ALARM, frozenset(), False), 'MATCHED_FIXTURE_ONLY')

    def test_O2_D02_foreign_alarm(self):
        self.event['resources'] = [ALARM + '-foreign']
        self.assertEqual(classify(self.event, ALARM, frozenset(), False), 'REJECTED_PATTERN')

    def test_O2_D03_suppression(self):
        before = copy.deepcopy(self.event)
        self.assertEqual(classify(self.event, ALARM, frozenset(), True), 'SUPPRESSED_NO_MUTATION')
        self.assertEqual(self.event, before)

    def test_O2_D04_replay(self):
        before = copy.deepcopy(self.event)
        self.assertEqual(classify(self.event, ALARM, frozenset({'fixture-1'}), False), 'REPLAY_NO_MUTATION')
        self.assertEqual(self.event, before)


if __name__ == '__main__':
    unittest.main()
