"""A6 existing ECR locked-purpose fixture; no image build, pull, registry or AWS operation."""
import copy
import unittest

# Fixed main image-lock source blob dcd7e9d5a355bc809b773fd70604ced3f2b8f871.
LOCKED = {'istio-pilot': 'sha256:5383df363d976589a51ab438831f82e9b5303dfc42128f2fb1f493b3f6acca78',
          'istio-proxy': 'sha256:b8d47c6d8d6e4b3fee7ae1e6f44339ec13091c24dc07f113a35efb0141a688d0',
          'lbc': 'sha256:fd51f0ec82f8d357837aa57fdfaa4fca7137b75f25a09b421d95c425c9dc2d94'}


def validate(records, image_lock, trusted_lock):
    if image_lock != trusted_lock:
        raise ValueError('locked image inventory changed')
    if not isinstance(records, dict) or set(records) != set(trusted_lock):
        raise ValueError('existing repository purposes changed')
    for purpose, record in records.items():
        expected = {'name': 'fixture-dev-ecr-' + purpose, 'encryption_type': 'AES256',
                    'image_tag_mutability': 'IMMUTABLE', 'force_delete': False, 'lifecycle_policy': None,
                    'repository_policy': None, 'scan_on_push': False}
        if record != expected or any(type(record[k]) is not bool for k in ('force_delete', 'scan_on_push')):
            raise ValueError('legacy repository invariant changed: ' + purpose)
    return True


class Draft(unittest.TestCase):
    def setUp(self):
        self.lock = LOCKED.copy()
        self.records = {p: {'name': 'fixture-dev-ecr-' + p, 'encryption_type': 'AES256',
            'image_tag_mutability': 'IMMUTABLE', 'force_delete': False, 'lifecycle_policy': None,
            'repository_policy': None, 'scan_on_push': False} for p in LOCKED}

    def test_A6_D01_existing_invariants(self):
        self.assertTrue(validate(self.records, self.lock, LOCKED))

    def test_A6_D02_replacement_or_delete(self):
        for key, value in (('encryption_type', 'KMS'), ('force_delete', True), ('lifecycle_policy', {})):
            records = copy.deepcopy(self.records)
            records['lbc'][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'legacy repository invariant'):
                validate(records, self.lock, LOCKED)

    def test_A6_D03_missing_purpose(self):
        del self.records['lbc']
        with self.assertRaisesRegex(ValueError, 'purposes changed'):
            validate(self.records, self.lock, LOCKED)

    def test_A6_D04_digest_drift(self):
        self.lock['lbc'] = 'sha256:' + '0' * 64
        with self.assertRaisesRegex(ValueError, 'inventory changed'):
            validate(self.records, self.lock, LOCKED)


if __name__ == '__main__':
    unittest.main()
