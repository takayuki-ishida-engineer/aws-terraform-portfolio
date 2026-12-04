"""A6 existing ECR locked-purpose fixture; no image build, pull, registry or AWS operation."""
import copy
import hashlib
import json
import re
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[4]
LOCK_PATH = Path('kubernetes/images.lock.json')
LOCK_SHA256 = '3d85c268485169f46932c644b733f33f4f0b4d8e48b7d65a605fd46157826877'
PURPOSES = frozenset(('istio-pilot', 'istio-proxy', 'lbc'))
DIGEST = re.compile(r'sha256:[0-9a-f]{64}')


def strict_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('duplicate JSON key')
            result[key] = value
        return result
    def reject_constant(value):
        raise ValueError('non-JSON constant: ' + value)
    return json.loads(raw, object_pairs_hook=unique, parse_constant=reject_constant)


def parse_lock(raw):
    if not isinstance(raw, bytes) or hashlib.sha256(raw).hexdigest() != LOCK_SHA256:
        raise ValueError('image lock source digest')
    doc = strict_json(raw)
    if (not isinstance(doc, dict) or type(doc.get('lock_version')) is not int or
            doc['lock_version'] != 1 or doc.get('required_platform') != 'linux/amd64' or
            not isinstance(doc.get('images'), list)):
        raise ValueError('image lock shape')
    records = {}
    for row in doc['images']:
        if not isinstance(row, dict) or not isinstance(row.get('purpose'), str):
            raise ValueError('image lock entry')
        purpose = row['purpose']
        if purpose not in PURPOSES or purpose in records:
            raise ValueError('image lock purpose')
        path = 'kubernetes/image-manifests/' + purpose + '.index.json'
        platforms = row.get('platforms')
        child = platforms.get('linux/amd64') if isinstance(platforms, dict) else None
        if (row.get('manifest_file') != path or row.get('kind') != 'index' or
                not isinstance(child, dict) or not all(isinstance(v, str) and DIGEST.fullmatch(v)
                    for v in (row.get('digest'), child.get('digest')))):
            raise ValueError('image lock entry')
        records[purpose] = (path, row['digest'], child['digest'])
    if set(records) != PURPOSES:
        raise ValueError('image lock purpose')
    return records


def load_lock():
    return parse_lock((ROOT / LOCK_PATH).read_bytes())


def check_retained_manifests():
    records = load_lock()
    for path, digest, child in records.values():
        validate_manifest((ROOT / path).read_bytes(), digest, child)
    return records


def validate(records, image_lock, trusted_lock):
    if image_lock != trusted_lock:
        raise ValueError('locked image inventory changed')
    if not isinstance(records, dict) or set(records) != set(trusted_lock):
        raise ValueError('existing repository purposes changed')
    for purpose, record in records.items():
        expected = {'name': 'fixture-dev-ecr-' + purpose, 'encryption_type': 'AES256',
                    'image_tag_mutability': 'IMMUTABLE', 'force_delete': False, 'lifecycle_policy': None,
                    'repository_policy': None, 'scan_on_push': False}
        if not isinstance(record, dict) or record != expected or any(type(record[k]) is not bool for k in ('force_delete', 'scan_on_push')):
            raise ValueError('legacy repository invariant changed: ' + purpose)
    return True


def validate_manifest(raw, expected_digest, expected_platform_digest):
    if not isinstance(raw, bytes) or 'sha256:' + hashlib.sha256(raw).hexdigest() != expected_digest:
        raise ValueError('manifest digest')
    doc = strict_json(raw)
    if (not isinstance(doc, dict) or type(doc.get('schemaVersion')) is not int or
            doc['schemaVersion'] != 2 or not isinstance(doc.get('manifests'), list)):
        raise ValueError('manifest shape')
    linux_amd64 = []
    for entry in doc['manifests']:
        if (not isinstance(entry, dict) or not isinstance(entry.get('platform'), dict) or
                not isinstance(entry.get('digest'), str) or not DIGEST.fullmatch(entry['digest'])):
            raise ValueError('manifest entry')
        platform = entry['platform']
        if not all(isinstance(platform.get(key), str) and platform[key] for key in ('architecture', 'os')):
            raise ValueError('manifest entry')
        if platform['architecture'] == 'amd64' and platform['os'] == 'linux':
            linux_amd64.append(entry)
    if len(linux_amd64) != 1 or linux_amd64[0].get('digest') != expected_platform_digest:
        raise ValueError('manifest platform')
    return True


class Draft(unittest.TestCase):
    def setUp(self):
        self.trusted = {purpose: record[1] for purpose, record in load_lock().items()}
        self.lock = self.trusted.copy()
        self.records = {p: {'name': 'fixture-dev-ecr-' + p, 'encryption_type': 'AES256',
            'image_tag_mutability': 'IMMUTABLE', 'force_delete': False, 'lifecycle_policy': None,
            'repository_policy': None, 'scan_on_push': False} for p in self.trusted}

    def test_A6_D01_existing_invariants(self):
        self.assertTrue(validate(self.records, self.lock, self.trusted))

    def test_A6_D02_replacement_or_delete(self):
        for key, value in (('encryption_type', 'KMS'), ('force_delete', True), ('lifecycle_policy', {})):
            records = copy.deepcopy(self.records)
            records['lbc'][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'legacy repository invariant'):
                validate(records, self.lock, self.trusted)

    def test_A6_D03_missing_purpose(self):
        del self.records['lbc']
        with self.assertRaisesRegex(ValueError, 'purposes changed'):
            validate(self.records, self.lock, self.trusted)

    def test_A6_D04_digest_drift(self):
        self.lock['lbc'] = 'sha256:' + '0' * 64
        with self.assertRaisesRegex(ValueError, 'inventory changed'):
            validate(self.records, self.lock, self.trusted)


    def test_A6_D05_manifest_digest_and_platform(self):
        child = 'sha256:' + 'a' * 64
        raw = json.dumps({'schemaVersion': 2, 'manifests': [{'platform': {'architecture': 'amd64', 'os': 'linux'}, 'digest': child}]}).encode()
        digest = 'sha256:' + hashlib.sha256(raw).hexdigest()
        self.assertTrue(validate_manifest(raw, digest, child))
        with self.assertRaisesRegex(ValueError, 'manifest digest'):
            validate_manifest(raw + b' ', digest, child)
        with self.assertRaisesRegex(ValueError, 'manifest platform'):
            validate_manifest(raw, digest, 'sha256:' + 'b' * 64)

    def test_A6_D06_malformed_record(self):
        self.records['lbc'] = None
        with self.assertRaisesRegex(ValueError, 'legacy repository invariant'):
            validate(self.records, self.lock, self.trusted)

    def test_A6_D07_actual_retained_lock_and_manifests(self):
        records = check_retained_manifests()
        self.assertEqual(set(records), PURPOSES)
        self.assertEqual({p: row[1] for p, row in records.items()}, self.trusted)

    def test_A6_D08_malformed_manifest_types(self):
        child = 'sha256:' + 'a' * 64
        for value in ([], {'schemaVersion': 2, 'manifests': [None]},
                      {'schemaVersion': 2, 'manifests': [{'platform': [], 'digest': child}]},
                      {'schemaVersion': 2, 'manifests': [{'platform': {'architecture': 'amd64', 'os': 'linux'}, 'digest': 1}]}):
            with self.subTest(value=value):
                raw = json.dumps(value).encode()
                with self.assertRaisesRegex(ValueError, 'manifest (shape|entry)'):
                    validate_manifest(raw, 'sha256:' + hashlib.sha256(raw).hexdigest(), child)

    def test_A6_D09_duplicate_amd64_descriptor(self):
        child = 'sha256:' + 'a' * 64
        entry = {'platform': {'architecture': 'amd64', 'os': 'linux'}, 'digest': child}
        second = dict(entry, platform=dict(entry['platform'], variant='v1'))
        raw = json.dumps({'schemaVersion': 2, 'manifests': [entry, second]}).encode()
        with self.assertRaisesRegex(ValueError, 'manifest platform'):
            validate_manifest(raw, 'sha256:' + hashlib.sha256(raw).hexdigest(), child)

    def test_A6_D10_tampered_retained_bytes(self):
        raw = (ROOT / LOCK_PATH).read_bytes()
        with self.assertRaisesRegex(ValueError, 'image lock source digest'):
            parse_lock(raw + b' ')
        for path, digest, child in load_lock().values():
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, 'manifest digest'):
                validate_manifest((ROOT / path).read_bytes() + b' ', digest, child)


if __name__ == '__main__':
    unittest.main()
