"""S2 typed ownership draft; no policy generation, authorization or IAM operation."""
import re
import unittest

SCOPE = {'project': 'fixture', 'environment': 'dev', 'partition': 'aws',
         'account_id': '000000000000', 'region': 'ca-central-1'}


def classify(scope, mode, writers, principal_arns, proposed_change, trusted_scope):
    if not isinstance(scope, dict) or not isinstance(trusted_scope, dict) or set(scope) != set(SCOPE) or not all(isinstance(v, str) and v for v in scope.values()) or scope != trusted_scope:
        raise ValueError('scope mismatch')
    if mode not in ('create', 'existing', 'disabled') or type(proposed_change) is not bool:
        raise ValueError('invalid typed mode')
    if not isinstance(writers, list) or len(writers) != 1 or not isinstance(writers[0], str) or not writers[0].strip():
        raise ValueError('exactly one writer required')
    if not isinstance(principal_arns, list) or not principal_arns or not all(isinstance(arn, str) for arn in principal_arns) or len(set(principal_arns)) != len(principal_arns):
        raise ValueError('principal inventory')
    pattern = 'arn:' + re.escape(scope['partition']) + ':iam::' + re.escape(scope['account_id']) + r':role/(?:[A-Za-z0-9_+=,.@-]+/)*[A-Za-z0-9_+=,.@-]{1,64}'
    if not all(isinstance(arn, str) and re.fullmatch(pattern, arn) for arn in principal_arns):
        raise ValueError('principal outside typed scope')
    if mode != 'create' and proposed_change:
        raise ValueError('existing or disabled must not mutate')
    # No output is permission to operate; this only classifies synthetic test inputs.
    return {'mode': mode, 'writer': writers[0], 'execution_authorized': False}


class Draft(unittest.TestCase):
    def setUp(self):
        self.principals = ['arn:aws:iam::000000000000:role/fixture-reader']

    def classify(self, mode, change=False, writers=None, principals=None):
        return classify(SCOPE.copy(), mode, ['fixture-writer'] if writers is None else writers,
                        self.principals if principals is None else principals, change, SCOPE)

    def test_S2_D01_existing_read_only(self):
        self.assertEqual(self.classify('existing')['execution_authorized'], False)

    def test_S2_D02_existing_disabled_change(self):
        for mode in ('existing', 'disabled'):
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, 'must not mutate'):
                self.classify(mode, True)

    def test_S2_D03_multiple_writers(self):
        with self.assertRaisesRegex(ValueError, 'exactly one writer'):
            self.classify('create', writers=['a', 'b'])

    def test_S2_D04_foreign_or_wildcard_principal(self):
        for arn in ('arn:aws:iam::111111111111:role/fixture', 'arn:aws:iam::000000000000:role/*'):
            with self.subTest(arn=arn), self.assertRaisesRegex(ValueError, 'outside typed scope'):
                self.classify('create', principals=[arn])


    def test_S2_D05_malformed_principal(self):
        with self.assertRaisesRegex(ValueError, 'principal inventory'):
            self.classify('create', principals=[{}])

    def test_S2_D06_blank_writer(self):
        with self.assertRaisesRegex(ValueError, 'exactly one writer'):
            self.classify('create', writers=[' '])

    def test_S2_D07_duplicate_principal(self):
        with self.assertRaisesRegex(ValueError, 'principal inventory'):
            self.classify('create', principals=self.principals * 2)

    def test_S2_D08_scope_mismatch(self):
        with self.assertRaisesRegex(ValueError, 'scope mismatch'):
            classify(dict(SCOPE, account_id='111111111111'), 'existing', ['fixture-writer'],
                     self.principals, False, SCOPE)

    def test_S2_D09_invalid_mode(self):
        with self.assertRaisesRegex(ValueError, 'invalid typed mode'):
            self.classify('unknown')

    def test_S2_D10_non_boolean_change(self):
        for change in (0, 1, 'false', None):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'invalid typed mode'):
                self.classify('existing', change=change)

    def test_S2_D11_empty_principals(self):
        with self.assertRaisesRegex(ValueError, 'principal inventory'):
            self.classify('existing', principals=[])


if __name__ == '__main__':
    unittest.main()
