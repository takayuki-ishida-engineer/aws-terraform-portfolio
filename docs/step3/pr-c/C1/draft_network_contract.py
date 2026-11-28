"""C1 draft fixture only: no Terraform, AWS, State reads, or route operations."""
import copy
import hashlib
import json
import unittest

V1_KEYS = frozenset(('interface_version scope vpc_id vpc_cidr private_subnet_ids public_subnet_ids '
    'subnet_azs private_route_table_id private_route_table_ids_by_az private_route_table_ids_by_subnet '
    'public_route_table_id internet_gateway_id nat_gateway_ids_by_az nat_eips_by_az endpoint_ids routing_mode').split())
SCOPE = {'project': 'fixture', 'environment': 'dev', 'partition': 'aws',
         'region': 'ca-central-1', 'account_id': '000000000000'}


def digest(value):
    # Deterministic ASCII fixture encoding, not an adopted production canonicalization.
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def validate(v1, v2, binding, trusted_scope, trusted_state):
    if set(v1) != V1_KEYS or set(v2) != V1_KEYS | {'subnet_az_ids'}:
        raise ValueError('shape')
    projected_scope = {k: v for k, v in trusted_scope.items() if k != 'project'}
    if v1['interface_version'] != 1 or v2['interface_version'] != 2 or v2['scope'] != trusted_scope or v1['scope'] != projected_scope:
        raise ValueError('scope')
    if any(v1[k] != v2[k] for k in V1_KEYS - {'interface_version', 'scope'}):
        raise ValueError('legacy projection changed')
    if (binding['deployment_scope'] != trusted_scope or binding['state_identity'] != trusted_state or
        binding['vpc_id'] != v1['vpc_id'] or binding['v1_payload_sha256'] != digest(v1) or
        binding['v2_payload_sha256'] != digest(v2)):
        raise ValueError('binding')
    expected = {}
    for tier in ('private', 'public'):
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
        self.v1 = dict.fromkeys(V1_KEYS)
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


if __name__ == '__main__':
    unittest.main()
