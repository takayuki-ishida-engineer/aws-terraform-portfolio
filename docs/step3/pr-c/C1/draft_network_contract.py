"""C1 draft fixture only: no Terraform, AWS, State reads, or route operations."""
import copy
import hashlib
import json
import ipaddress
import re
from pathlib import Path
import unittest

SOURCE = Path('infra/catalog/interfaces/contracts.json')
SOURCE_SHA256 = 'c22815957ff6968aab68faca536e7f175b1c71d78b47463364cbd6844045808f'
SCHEMA_KEYS = ('network_v1_schema', 'network_v2_schema')
ROOT = Path(__file__).resolve().parents[4]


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


def schemas_from_bytes(raw):
    if not isinstance(raw, bytes) or hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError('network schema source digest')
    source = strict_json(raw)
    return tuple(source[key] for key in SCHEMA_KEYS)


def load_schemas():
    return schemas_from_bytes((ROOT / SOURCE).read_bytes())


def check_schema(value, schema, field):
    # Deliberately limited to the keyword vocabulary of the two pinned schemas.
    # Unknown keywords fail rather than silently broadening validation.
    allowed = {'type', 'const', 'enum', 'pattern', 'minLength', 'format', 'anyOf',
               'not', 'required', 'properties', 'additionalProperties', 'propertyNames', 'description'}
    if not isinstance(schema, dict) or set(schema) - allowed:
        raise ValueError('unsupported network schema: ' + field)
    def fail():
        raise ValueError('network schema: ' + field)
    def matches(v, rule):
        try:
            check_schema(v, rule, field)
        except ValueError as exc:
            if str(exc).startswith('network schema: '):
                return False
            raise
        return True
    kinds = {'object': dict, 'string': str, 'null': type(None), 'integer': int}
    if 'type' in schema:
        types = schema['type'] if isinstance(schema['type'], list) else [schema['type']]
        if any(t not in kinds for t in types):
            raise ValueError('unsupported network schema type: ' + field)
        if not any(type(value) is kinds[t] for t in types):
            fail()
    if 'const' in schema and (type(value) is not type(schema['const']) or value != schema['const']):
        fail()
    if 'enum' in schema and not any(type(value) is type(v) and value == v for v in schema['enum']):
        fail()
    if 'pattern' in schema and isinstance(value, str) and re.search(schema['pattern'], value) is None:
        fail()
    if 'minLength' in schema and isinstance(value, str) and len(value) < schema['minLength']:
        fail()
    if 'format' in schema:
        if schema['format'] != 'ipv4':
            raise ValueError('unsupported network schema format: ' + field)
        if isinstance(value, str):
            try:
                ipaddress.IPv4Address(value)
            except ValueError:
                fail()
    if 'anyOf' in schema and not any(matches(value, rule) for rule in schema['anyOf']):
        fail()
    if 'not' in schema and matches(value, schema['not']):
        fail()
    if isinstance(value, dict):
        if not all(isinstance(k, str) for k in value):
            fail()
        if not set(schema.get('required', ())) <= set(value):
            fail()
        props = schema.get('properties', {})
        extra = schema.get('additionalProperties', True)
        for key, child in value.items():
            if 'propertyNames' in schema:
                check_schema(key, schema['propertyNames'], field + '.propertyName')
            if key in props:
                check_schema(child, props[key], field + '.' + key)
            elif extra is False:
                fail()
            elif isinstance(extra, dict):
                check_schema(child, extra, field + '.' + key)


SCOPE = {'project': 'fixture', 'environment': 'dev', 'partition': 'aws',
         'region': 'ca-central-1', 'account_id': '000000000000'}


def digest(value):
    # Deterministic ASCII fixture encoding, not an adopted production canonicalization.
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def validate(v1, v2, binding, trusted_scope, trusted_state):
    if not all(isinstance(x, dict) for x in (v1, v2, binding, trusted_scope, trusted_state)):
        raise ValueError('typed fixture mappings required')
    if type(v1.get('interface_version')) is not int or type(v2.get('interface_version')) is not int:
        raise ValueError('typed interface version')
    if set(binding) != {'deployment_scope', 'state_identity', 'vpc_id', 'v1_payload_sha256', 'v2_payload_sha256', 'subnet_bindings'}:
        raise ValueError('binding shape')
    schema_v1, schema_v2 = load_schemas()
    v1_keys, v2_keys = set(schema_v1['required']), set(schema_v2['required'])
    if set(v1) != v1_keys or set(v2) != v2_keys:
        raise ValueError('shape')
    projected_scope = {k: v for k, v in trusted_scope.items() if k != 'project'}
    if v1['interface_version'] != 1 or v2['interface_version'] != 2 or v2['scope'] != trusted_scope or v1['scope'] != projected_scope:
        raise ValueError('scope')
    check_schema(v1, schema_v1, 'v1')
    check_schema(v2, schema_v2, 'v2')
    if any(v1[k] != v2[k] for k in v1_keys - {'interface_version', 'scope'}):
        raise ValueError('legacy projection changed')
    if (binding['deployment_scope'] != trusted_scope or binding['state_identity'] != trusted_state or
        binding['vpc_id'] != v1['vpc_id'] or binding['v1_payload_sha256'] != digest(v1) or
        binding['v2_payload_sha256'] != digest(v2)):
        raise ValueError('binding')
    expected = {}
    for maps in (v1['subnet_azs'], v2['subnet_az_ids']):
        if not isinstance(maps, dict) or set(maps) != {'private', 'public'}:
            raise ValueError('subnet map shape')
    for tier in ('private', 'public'):
        ids, names, az_ids = v1[tier + '_subnet_ids'], v1['subnet_azs'][tier], v2['subnet_az_ids'][tier]
        if not all(isinstance(x, dict) for x in (ids, names, az_ids)) or not set(ids) == set(names) == set(az_ids):
            raise ValueError('subnet map shape')
        if not all(isinstance(x, str) and x for m in (ids, names, az_ids) for x in m.values()):
            raise ValueError('subnet map value')
        if tier == 'private' and (not isinstance(v1['private_route_table_ids_by_subnet'], dict) or set(v1['private_route_table_ids_by_subnet']) != set(ids)):
            raise ValueError('route map shape')
        for key, subnet_id in v1[tier + '_subnet_ids'].items():
            if key in expected:
                raise ValueError('ambiguous subnet')
            expected[key] = {'tier': tier, 'subnet_id': subnet_id, 'az_name': v1['subnet_azs'][tier][key],
                'az_id': v2['subnet_az_ids'][tier][key], 'route_table_id':
                    v1['private_route_table_ids_by_subnet'][key] if tier == 'private' else v1['public_route_table_id']}
    if not expected or binding['subnet_bindings'] != expected:
        raise ValueError('subnet binding')
    return copy.deepcopy(v1)


class Draft(unittest.TestCase):
    def setUp(self):
        self.state = {'root': 'network', 'backend_kind': 'LOCAL', 'state_key': 'fixture.tfstate', 'lineage': None}
        schema_v1, _ = load_schemas()
        self.v1 = dict.fromkeys(schema_v1['required'])
        self.v1.update(interface_version=1, scope={k: v for k, v in SCOPE.items() if k != 'project'},
                       vpc_id='vpc-00000000', vpc_cidr='10.0.0.0/16', private_subnet_ids={'a': 'subnet-00000000'},
                       public_subnet_ids={}, subnet_azs={'private': {'a': 'ca-central-1a'}, 'public': {}},
                       private_route_table_id='rtb-00000000', private_route_table_ids_by_az={'ca-central-1a': 'rtb-00000000'},
                       private_route_table_ids_by_subnet={'a': 'rtb-00000000'}, nat_gateway_ids_by_az={}, nat_eips_by_az={},
                       endpoint_ids={'gateway': {}, 'interface': {}}, routing_mode='legacy_shared')
        self.v2 = {**copy.deepcopy(self.v1), 'interface_version': 2, 'scope': SCOPE.copy(),
                   'subnet_az_ids': {'private': {'a': 'cac1-az1'}, 'public': {}}}
        self.binding = {'deployment_scope': SCOPE.copy(), 'state_identity': self.state.copy(), 'vpc_id': self.v1['vpc_id'],
                        'v1_payload_sha256': digest(self.v1), 'v2_payload_sha256': digest(self.v2),
                        'subnet_bindings': {'a': {'tier': 'private', 'subnet_id': 'subnet-00000000',
                            'az_name': 'ca-central-1a', 'az_id': 'cac1-az1', 'route_table_id': 'rtb-00000000'}}}

    def run_fixture(self):
        return validate(self.v1, self.v2, self.binding, SCOPE, self.state)

    def test_C1_D01_legacy_projection(self):
        self.assertEqual(self.run_fixture(), self.v1)

    def test_C1_D02_project_mismatch(self):
        self.v2['scope']['project'] = 'foreign'
        with self.assertRaisesRegex(ValueError, 'scope'):
            self.run_fixture()

    def test_C1_D03_route_change(self):
        self.v2['private_route_table_ids_by_subnet']['a'] = 'rtb-11111111'
        with self.assertRaisesRegex(ValueError, 'legacy projection changed'):
            self.run_fixture()

    def test_C1_D04_binding_rejected(self):
        self.binding['subnet_bindings']['a']['az_id'] = 'cac1-az2'
        with self.assertRaisesRegex(ValueError, 'subnet binding'):
            self.run_fixture()


    def test_C1_D05_malformed_mappings(self):
        with self.assertRaisesRegex(ValueError, 'typed fixture mappings'):
            validate(None, self.v2, self.binding, SCOPE, self.state)

    def test_C1_D06_extra_az_binding(self):
        self.v2['subnet_az_ids']['private']['extra'] = 'cac1-az2'
        self.binding['v2_payload_sha256'] = digest(self.v2)
        with self.assertRaisesRegex(ValueError, 'subnet map shape'):
            self.run_fixture()

    def test_C1_D07_binding_shape(self):
        del self.binding['state_identity']
        with self.assertRaisesRegex(ValueError, 'binding shape'):
            self.run_fixture()

    def test_C1_D08_retained_schema_and_digest(self):
        raw = (ROOT / SOURCE).read_bytes()
        v1, v2 = schemas_from_bytes(raw)
        self.assertEqual(len(v1['required']), 16)
        self.assertEqual(set(v2['required']) - set(v1['required']), {'subnet_az_ids'})
        with self.assertRaisesRegex(ValueError, 'schema source digest'):
            schemas_from_bytes(raw + b' ')

    def test_C1_D09_invalid_legacy_types_and_enum(self):
        for key, value in (('routing_mode', 'unknown'), ('vpc_id', 1),
                           ('internet_gateway_id', False), ('endpoint_ids', []),
                           ('private_route_table_id', 123)):
            with self.subTest(key=key):
                v1, v2 = copy.deepcopy(self.v1), copy.deepcopy(self.v2)
                v1[key] = v2[key] = value
                with self.assertRaisesRegex(ValueError, 'network schema'):
                    validate(v1, v2, self.binding, SCOPE, self.state)
        v1 = dict(self.v1, interface_version=True)
        with self.assertRaisesRegex(ValueError, 'typed interface version'):
            validate(v1, self.v2, self.binding, SCOPE, self.state)

    def test_C1_D10_invalid_nested_v2_types(self):
        for key, value in (('subnet_az_ids', {'private': {'a': 1}, 'public': {}}),
                           ('private_route_table_ids_by_subnet', {'a': 'not-a-route'}),
                           ('endpoint_ids', {'gateway': {}, 'interface': {'a': 'bad'}})):
            with self.subTest(key=key):
                v2 = dict(self.v2, **{key: value})
                with self.assertRaisesRegex(ValueError, 'network schema'):
                    validate(self.v1, v2, self.binding, SCOPE, self.state)


if __name__ == '__main__':
    unittest.main()
