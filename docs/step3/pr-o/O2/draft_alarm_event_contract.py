"""O2 synthetic alarm/event pattern and suppression fixtures; no AWS SDK or mutation."""
import copy
import unittest

ALARM = 'arn:aws:cloudwatch:ca-central-1:000000000000:alarm:fixture-alarm'


def classify(event, expected_alarm, seen_ids, suppressed):
    # Deliberately small candidate subset of alarm-state-change event matching.
    # Do not infer real EventBridge delivery or CloudWatch suppression semantics.
    if type(suppressed) is not bool or not isinstance(seen_ids, frozenset) or not all(isinstance(x, str) and x for x in seen_ids) or expected_alarm != ALARM:
        raise ValueError('typed fixture context required')
    if not isinstance(event, dict):
        return 'REJECTED_PATTERN'
    if (event.get('source') != 'aws.cloudwatch' or
        event.get('detail-type') != 'CloudWatch Alarm State Change' or
        event.get('account') != '000000000000' or event.get('region') != 'ca-central-1' or
        event.get('resources') != [expected_alarm]):
        return 'REJECTED_PATTERN'
    detail = event.get('detail')
    state = detail.get('state') if isinstance(detail, dict) else None
    if not isinstance(state, dict) or state.get('value') != 'ALARM':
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


    def test_O2_D05_malformed_event(self):
        self.assertEqual(classify(None, ALARM, frozenset(), False), 'REJECTED_PATTERN')

    def test_O2_D06_foreign_account_or_state(self):
        for key, value in (('account', '111111111111'), ('region', 'us-east-1'), ('detail', {'state': {'value': 'OK'}})):
            event = dict(self.event, **{key: value})
            with self.subTest(key=key):
                self.assertEqual(classify(event, ALARM, frozenset(), False), 'REJECTED_PATTERN')

    def test_O2_D07_untrusted_context(self):
        with self.assertRaisesRegex(ValueError, 'typed fixture context'):
            classify(self.event, ALARM + '-foreign', frozenset(), False)

    def test_O2_D08_state_metadata(self):
        self.event['detail']['state']['reason'] = 'fixture reason'
        self.assertEqual(classify(self.event, ALARM, frozenset(), False), 'MATCHED_FIXTURE_ONLY')

    def test_O2_D09_invalid_source_and_resource_shape(self):
        for key, value in (('source', 'foreign'), ('detail-type', 'foreign'),
                           ('resources', ALARM), ('resources', []), ('resources', [ALARM, ALARM])):
            with self.subTest(key=key, value=value):
                event = dict(self.event, **{key: value})
                self.assertEqual(classify(event, ALARM, frozenset(), False), 'REJECTED_PATTERN')

    def test_O2_D10_invalid_seen_ids(self):
        for seen in (set(), [], frozenset({1}), frozenset({''})):
            with self.subTest(seen=seen), self.assertRaisesRegex(ValueError, 'typed fixture context'):
                classify(self.event, ALARM, seen, False)


if __name__ == '__main__':
    unittest.main()
