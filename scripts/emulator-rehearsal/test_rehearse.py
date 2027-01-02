#!/usr/bin/env python3
"""Offline negative and mutation tests for the Step 2 rehearsal gates.

Synthetic plan and refresh documents only: no emulator, Terraform, AWS call or
network access. Each mutation must be rejected with its specific gate label.
"""
import contextlib
import re
import copy
import io
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rehearse  # noqa: E402
from gates import Blocked  # noqa: E402
import summarize  # noqa: E402
import workflow_contract  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import tempfile  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(1, str(REPO / 'kubernetes/vendor/pyyaml'))
import yaml  # noqa: E402

_spec = importlib.util.spec_from_file_location('step2_prepare', HERE / 'prepare.py')
step2_prepare = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(step2_prepare)
WORKFLOW = REPO / '.github/workflows/aws-emulator-rehearsal.yml'

RUN_ID = '20261118000000-1'
M = rehearse.M


def harness(scenario='network-full'):
    r = rehearse.Rehearsal.__new__(rehearse.Rehearsal)
    r.run_id = RUN_ID
    r.scenario = r.name = scenario
    r.spec = rehearse.SCENARIOS[scenario]
    r.expected = rehearse.expected_for(scenario)
    r.controls = {str(i): 'NOT_TESTED' for i in range(1, 15)}
    r.root_controls = {}
    r.state_ids = {a: 'id-%d' % i for i, a in enumerate(sorted(r.expected))}
    return r


def tags(phase):
    return {'VerificationRun': RUN_ID, 'Phase': phase, 'project': rehearse.PROJECT, 'env': 'dev',
            'managed': 'terraform', 'Name': 'step2-dev-x', 'service': 'x'}


def plan(r, action, phase='create'):
    changes = []
    for address, kind in r.expected.items():
        taggable = kind not in r.spec['untagged']
        body = {'id': r.state_ids[address], 'cidr_block': '10.40.0.0/16'}
        before = dict(body, **({'tags_all': tags('create')} if taggable else {}))
        after = dict(body, **({'tags_all': tags(phase)} if taggable else {}))
        acts = {'create': ['create'], 'delete': ['delete'], 'no-op': ['no-op'],
                'update': ['no-op'] if not taggable else ['update']}[action]
        changes.append({'address': address, 'mode': 'managed', 'type': kind,
                        'module_address': r.spec['module'] or address.rsplit('.', 2)[0],
                        'provider_name': 'registry.terraform.io/hashicorp/aws',
                        'change': {'actions': acts, 'before': None if action == 'create' else before,
                                   'after': None if action == 'delete' else after}})
    endpoint = {'constant_value': rehearse.ENDPOINT}
    return {'terraform_version': '1.17.0', 'resource_changes': changes,
            'configuration': {'provider_config': {'aws': {'expressions': {
                'allowed_account_ids': {'constant_value': ['000000000000']},
                'endpoints': [{e: dict(endpoint) for e in r.spec['endpoints']}]}}}}}


def change(doc, address):
    return next(c for c in doc['resource_changes'] if c['address'] == address)


EIP = M + 'aws_eip.nat["ca-central-1a"]'
RTB = M + 'aws_route_table.private_by_az["ca-central-1a"]'
NAT = M + 'aws_nat_gateway.this["ca-central-1a"]'
VPC = M + 'aws_vpc.this'


def refresh(r):
    return {'output_changes': {'network': {'actions': ['no-op']}}, 'resource_drift': [
        {'address': EIP, 'change': {'actions': ['update'],
                                    'before': {'network_interface': '', 'private_ip': '', 'association_id': '', 'private_dns': ''},
                                    'after': {'network_interface': 'eni-1', 'private_ip': '10.40.10.4',
                                              'association_id': 'eipassoc-1', 'private_dns': 'ip-10-40-10-4'}}},
        {'address': RTB, 'change': {'actions': ['update'], 'before': {'route': []},
                                    'after': {'route': [{'cidr_block': '0.0.0.0/0', 'nat_gateway_id': r.state_ids[NAT]}]}}}]}


def nat(r):
    return {'NatGatewayId': r.state_ids[NAT], 'NatGatewayAddresses': [
        {'AllocationId': r.state_ids[EIP], 'NetworkInterfaceId': 'eni-1', 'PrivateIp': '10.40.10.4'}]}


class Quiet(unittest.TestCase):
    def run(self, result=None):
        with contextlib.redirect_stdout(io.StringIO()):
            return super().run(result)

    def rejects(self, label, func, *args):
        with self.assertRaises(Blocked) as caught:
            func(*args)
        self.assertEqual(str(caught.exception), label)


class InventoryTests(Quiet):
    def test_scenarios(self):
        self.assertEqual(len(rehearse.expected_for('network-full')), 26)
        self.assertEqual(len(rehearse.expected_for('tfstate')), 7)
        self.assertEqual(len(rehearse.expected_for('api')), 7)
        self.assertTrue(set(rehearse.ALL) <= set(rehearse.SCENARIOS) and not set(rehearse.ALL) & set(rehearse.KNOWN_GAPS))
        reduced = rehearse.expected_for('network')
        self.assertEqual(len(reduced), 16)
        self.assertFalse(set(reduced.values()) & rehearse.ENDPOINT_TYPES)
        self.rejects('scenario', rehearse.expected_for, 'everything')

    def test_normal_ignores_order_only(self):
        self.assertEqual(rehearse.normal({'a': [{'k': 2}, {'k': 1}]}), rehearse.normal({'a': [{'k': 1}, {'k': 2}]}))
        self.assertNotEqual(rehearse.normal({'a': [1]}), rehearse.normal({'a': [2]}))

    def test_redaction(self):
        rehearse.REDACT.append('SECRETVALUE123')
        try:
            self.assertNotIn('SECRETVALUE123', rehearse.safe('error near SECRETVALUE123'))
        finally:
            rehearse.REDACT.remove('SECRETVALUE123')


class PlanTests(Quiet):
    def test_valid_plans_pass(self):
        for scenario in rehearse.SCENARIOS:
            r = harness(scenario)
            for action, phase in [('create', 'create'), ('update', 'updated'), ('no-op', 'updated'), ('delete', 'updated')]:
                r.inspect(plan(r, action, phase), action, phase)
        self.assertEqual(r.root_controls['11'], 'PASS')

    def test_rejections(self):
        r = harness()
        cases = []

        def case(label, action, phase, mutate):
            doc = plan(r, action, phase)
            mutate(doc)
            cases.append((label, doc, action, phase))

        case('plan-version', 'create', 'create', lambda d: d.update(terraform_version='1.16.0'))
        case('plan-errored-or-deferred', 'create', 'create', lambda d: d.update(errored=True))
        case('plan-drift', 'update', 'updated', lambda d: d.update(resource_drift=[{'address': VPC}]))
        case('provider-endpoint-guard', 'create', 'create', lambda d: d['configuration']['provider_config']['aws']['expressions']
             ['endpoints'][0]['ec2'].update(constant_value='https://ec2.ca-central-1.amazonaws.com'))
        case('provider-endpoint-guard', 'create', 'create', lambda d: d['configuration']['provider_config']['aws']['expressions']
             ['endpoints'][0].update(s3={'constant_value': rehearse.ENDPOINT}))
        case('provider-endpoint-guard', 'create', 'create', lambda d: d['configuration']['provider_config']['aws']['expressions']
             ['allowed_account_ids'].update(constant_value=['123456789012']))
        case('plan-resource-inventory', 'create', 'create', lambda d: d['resource_changes'].append(
            dict(copy.deepcopy(d['resource_changes'][0]), address=M + 'aws_instance.extra')))
        case('plan-resource-inventory', 'create', 'create', lambda d: d['resource_changes'].pop())
        case('plan-resource-identity', 'create', 'create', lambda d: change(d, VPC).update(type='aws_subnet'))
        case('plan-resource-identity', 'create', 'create', lambda d: change(d, VPC).update(mode='data'))
        case('plan-resource-identity', 'create', 'create', lambda d: change(d, VPC).update(provider_name='registry.example/aws'))
        case('plan-actions-create', 'create', 'create', lambda d: change(d, VPC)['change'].update(actions=['delete', 'create']))
        case('plan-tags', 'create', 'create', lambda d: change(d, VPC)['change']['after']['tags_all'].pop('VerificationRun'))
        case('plan-tags', 'create', 'create', lambda d: change(d, VPC)['change']['after'].pop('tags_all'))
        case('plan-tags', 'update', 'updated', lambda d: change(d, VPC)['change']['after']['tags_all'].update(Phase='create'))
        case('plan-actions-update', 'update', 'updated', lambda d: change(d, VPC)['change'].update(actions=['delete', 'create']))
        case('plan-actions-update', 'update', 'updated', lambda d: change(d, RTB.replace('aws_route_table.private_by_az', 'aws_route.private_nat'))
             ['change'].update(actions=['update']))
        case('update-changes-only-tags', 'update', 'updated', lambda d: change(d, VPC)['change']['after'].update(cidr_block='10.0.0.0/8'))
        case('plan-actions-no-op', 'no-op', 'updated', lambda d: change(d, VPC)['change'].update(actions=['update']))
        case('plan-actions-delete', 'delete', 'updated', lambda d: change(d, VPC)['change'].update(actions=['no-op']))
        case('destroy-target-identity', 'delete', 'updated', lambda d: change(d, VPC)['change']['before'].update(id='vpc-preexisting'))
        for label, doc, action, phase in cases:
            with self.subTest(label=label):
                self.rejects(label, r.inspect, doc, action, phase)
        self.assertGreaterEqual(len(cases), 20)


class RefreshTests(Quiet):
    def test_reviewed_convergence_passes(self):
        r = harness()
        doc = refresh(r)
        r.check_refresh(doc, r.drift_summary(doc), nat(r))
        empty = {'resource_drift': []}
        r.check_refresh(empty, [], nat(r))

    def test_rejections(self):
        r = harness()
        cases = [
            ('refresh-output-changes', lambda d, n: d['output_changes']['network'].update(actions=['update'])),
            ('refresh-nat-identity', lambda d, n: n.update(NatGatewayId='nat-other')),
            ('nat-eip-association', lambda d, n: n.update(NatGatewayAddresses=[])),
            ('refresh-drift-unexpected', lambda d, n: d['resource_drift'].append(
                {'address': VPC, 'change': {'actions': ['update'], 'before': {'cidr_block': 'a'}, 'after': {'cidr_block': 'b'}}})),
            ('refresh-drift-unexpected', lambda d, n: d['resource_drift'][0]['change']['after'].update(allocation_id='eipalloc-x')),
            ('refresh-drift-unexpected', lambda d, n: d['resource_drift'][0]['change'].update(actions=['delete', 'create'])),
            ('refresh-eip-values', lambda d, n: d['resource_drift'][0]['change']['after'].update(network_interface='eni-other')),
            ('refresh-eip-values', lambda d, n: d['resource_drift'][0]['change']['after'].update(private_ip='10.40.10.99')),
            ('refresh-route-values', lambda d, n: d['resource_drift'][1]['change']['after']['route'][0].update(nat_gateway_id='nat-other')),
            ('refresh-route-values', lambda d, n: d['resource_drift'][1]['change']['after']['route'].append(
                {'cidr_block': '10.0.0.0/8', 'nat_gateway_id': r.state_ids[NAT]})),
        ]
        for label, mutate in cases:
            with self.subTest(label=label):
                doc, nat_row = refresh(r), nat(r)
                mutate(doc, nat_row)
                self.rejects(label, r.check_refresh, doc, r.drift_summary(doc), nat_row)


POOL = rehearse.CA + 'aws_cognito_user_pool.this'
CLIENT = rehearse.CA + 'aws_cognito_user_pool_client.this'


def teardown_plan(r):
    doc = plan(r, 'no-op', 'updated')
    pool = change(doc, POOL)
    pool['change'].update(actions=['update'])
    pool['change']['before']['tags_all'] = dict(pool['change']['after']['tags_all'])
    pool['change']['before']['deletion_protection'] = 'ACTIVE'
    pool['change']['after']['deletion_protection'] = 'INACTIVE'
    return doc


class TeardownAndTagDriftTests(Quiet):
    def test_teardown_plan(self):
        r = harness('api')
        r.inspect(teardown_plan(r), 'teardown', 'updated')
        cases = [
            lambda d: change(d, POOL)['change']['after'].update(mfa_configuration='OFF'),
            lambda d: change(d, POOL)['change']['after'].update(deletion_protection='ACTIVE'),
            lambda d: change(d, POOL)['change']['before'].update(deletion_protection='INACTIVE'),
            lambda d: change(d, POOL)['change'].update(actions=['delete', 'create']),
            lambda d: change(d, CLIENT)['change'].update(actions=['update']),
        ]
        for mutate in cases:
            with self.subTest(mutate=mutate):
                doc = teardown_plan(r)
                mutate(doc)
                self.rejects('plan-actions-teardown', r.inspect, doc, 'teardown', 'updated')

    def test_tag_transition_drift(self):
        r = harness('api')
        good = [{'address': POOL, 'change': {'actions': ['update'], 'before': {'tags': {'Name': 'n'}, 'x': 1},
                                             'after': {'tags': {'Name': 'n', 'Phase': 'create'}, 'x': 1}}}]
        r.tag_transition_drift(good, 'update')
        r.tag_transition_drift([], 'create')
        for action in ('create', 'no-op', 'delete', 'teardown'):
            with self.subTest(action=action):
                self.rejects('plan-drift', r.tag_transition_drift, copy.deepcopy(good), action)
        for mutate in [lambda d: d[0]['change']['after']['tags'].update(Phase='updated'),
                       lambda d: d[0]['change']['after']['tags'].update(Owner='x'),
                       lambda d: d[0]['change']['after'].update(x=2),
                       lambda d: d[0].update(address=rehearse.CA + 'unknown.this'),
                       lambda d: d[0]['change'].update(actions=['delete', 'create']),
                       lambda d: d[0].pop('change')]:
            with self.subTest(mutate=mutate):
                doc = copy.deepcopy(good)
                mutate(doc)
                self.rejects('plan-drift', r.tag_transition_drift, doc, 'update')


def cognito_refresh():
    schema_before = [{'attribute_data_type': 'String', 'developer_only_attribute': None, 'mutable': True, 'name': 'email'}]
    schema_after = [{'attribute_data_type': 'String', 'developer_only_attribute': False, 'mutable': True, 'name': 'email'}]
    return {'output_changes': {}, 'resource_drift': [{'address': POOL, 'change': {'actions': ['update'],
            'before': {'domain': '', 'last_modified_date': 't1', 'auto_verified_attributes': None, 'schema': schema_before},
            'after': {'domain': 'step2-dev-auth', 'last_modified_date': 't2', 'auto_verified_attributes': [], 'schema': schema_after}}}]}


class CognitoRefreshTests(Quiet):
    def test_reviewed_convergence_and_rejections(self):
        r = harness('api')
        doc = cognito_refresh()
        r.check_refresh_api(doc, r.drift_summary(doc), 'step2-dev-auth')
        cases = [
            ('refresh-cognito-domain', 'step2-dev-other', lambda d: None),
            ('refresh-cognito-schema', 'step2-dev-auth', lambda d: d['resource_drift'][0]['change']['after']['schema'][0].update(mutable=False)),
            ('refresh-cognito-auto-verified', 'step2-dev-auth', lambda d: d['resource_drift'][0]['change']['after'].update(auto_verified_attributes=['email'])),
            ('refresh-drift-unexpected', 'step2-dev-auth', lambda d: d['resource_drift'][0]['change']['after'].update(mfa_configuration='OFF')),
            ('refresh-drift-unexpected', 'step2-dev-auth', lambda d: d['resource_drift'][0].update(address=CLIENT)),
            ('refresh-output-changes', 'step2-dev-auth', lambda d: d['output_changes'].update(x={'actions': ['update']})),
        ]
        for label, domain, mutate in cases:
            with self.subTest(label=label):
                doc = cognito_refresh()
                mutate(doc)
                self.rejects(label, r.check_refresh_api, doc, r.drift_summary(doc), domain)


NAT_KIND, ENDPOINT_KIND = 'aws_nat_gateway', 'aws_vpc_endpoint'


class Clock:
    """Time without waiting: every sleep only moves the clock."""
    def __init__(self):
        self.now = 0

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class DeletionTests(Quiet):
    """Nothing that is still being deleted counts as deleted, and the wait for it has an end."""
    def rows(self, r, *states):
        """An inventory that shows the next state at every read and then stays at the last one."""
        left = list(states)

        def read():
            state = left.pop(0) if len(left) > 1 else left[0]
            return {NAT_KIND: {}, ENDPOINT_KIND: {} if state is None else {'vpce-1': {
                'VpcEndpointId': 'vpce-1', 'State': state, 'Tags': [{'Key': 'VerificationRun', 'Value': RUN_ID}]}}}
        r.inventory, r.baseline, r.state_ids = read, {NAT_KIND: {}, ENDPOINT_KIND: {}}, {}
        return r

    def test_pending_deletion_is_waited_for_and_never_accepted(self):
        for states, label in [(('deleted',), None), ((None,), None), (('deleting', 'deleting', 'deleted'), None),
                              (('Deleting', None), None), (('deleting',), 'residual-resource:aws_vpc_endpoint'),
                              (('available',), 'residual-resource:aws_vpc_endpoint')]:
            with self.subTest(states=states), mock.patch.object(rehearse, 'time', Clock()) as clock:
                r = self.rows(harness(), *states)
                if label is None:
                    r.absence()
                else:
                    self.rejects(label, r.absence)
                self.assertEqual(clock.now, {1: 60 if states == ('deleting',) else 0}.get(len(states), 2 * (len(states) - 1)))

    def test_probe_endpoint_deletion(self):
        for states, label in [(('deleting', 'deleted'), None), ((None,), None),
                              (('deleting',), 'probe-endpoint-not-deleted'), (('available',), 'probe-endpoint-not-deleted')]:
            with self.subTest(states=states), mock.patch.object(rehearse, 'time', Clock()):
                r = self.rows(harness(), *states)
                r.probe_endpoint, r.aws = 'vpce-1', mock.Mock()
                if label is None:
                    r.delete_probe_endpoint()
                else:
                    self.rejects(label, r.delete_probe_endpoint)
                r.aws.assert_called_once_with('ec2', 'delete-vpc-endpoints', '--vpc-endpoint-ids', 'vpce-1')

    def test_a_resource_being_deleted_is_not_an_owned_resource(self):
        r = harness()
        address = next(a for a, k in r.expected.items() if k == ENDPOINT_KIND)
        r.expected = {address: ENDPOINT_KIND}
        attrs = {VPC: {'id': 'vpc-1'}, address: {'id': 'vpce-1', 'tags_all': tags('create')}}
        r.state_ids, r.baseline = {address: 'vpce-1'}, {ENDPOINT_KIND: {}}
        row = {'VpcId': 'vpc-1', 'ServiceName': 's', 'Tags': [{'Key': k, 'Value': v} for k, v in tags('create').items()]}
        r.api_check_ec2({ENDPOINT_KIND: {'vpce-1': dict(row, State='available')}, 'aws_security_group': {}}, attrs, 'create')
        for state in ('deleting', 'deleted'):
            self.rejects('api-missing:aws_vpc_endpoint', r.api_check_ec2,
                         {ENDPOINT_KIND: {'vpce-1': dict(row, State=state)}, 'aws_security_group': {}}, attrs, 'create')


class RecoveryTests(Quiet):
    """Recovery changes nothing before every resource in State is proven to be this run's, and applies reviewed files only."""
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)
        patch = mock.patch.object(rehearse, 'WORK', self.work)
        patch.start()
        self.addCleanup(patch.stop)
        self.calls = []

    def recovering(self, owner=RUN_ID, baseline=(), swap=None):
        """The api root after a failed run: one protected user pool is left in State."""
        r = harness('api')
        pool = {'id': 'pool-1', 'deletion_protection': 'ACTIVE', 'tags_all': dict(tags('create'), VerificationRun=owner)}
        states = [{POOL: pool}, {POOL: dict(pool, deletion_protection='INACTIVE')}, {}]
        r.plans, r.probe, r.probe_endpoint, r.baseline = {}, None, None, {'aws_cognito_user_pool': dict.fromkeys(baseline)}
        r.state, r.variables, r.absence = (lambda: states[0]), mock.Mock(), mock.Mock()

        def tf(*args, **_):
            name = next((Path(a.split('=', 1)[-1]).name for a in args if a.endswith('.tfplan')), None)
            self.calls.append((args[0], name))
            if args[0] == 'plan':
                (self.work / name).write_bytes(b'reviewed')
            if args[0] == 'show':
                change = ({'actions': ['delete'], 'before': states[0][POOL], 'after': None} if name == 'api-recovery.tfplan'
                          else {'actions': ['update'], 'before': pool, 'after': states[1][POOL]})
                if swap == ('show', name):
                    (self.work / name).write_bytes(b'other')
                return mock.Mock(stdout=json.dumps({'resource_changes': [{'address': POOL, 'change': change}]}))
            if args[0] == 'apply':
                states.pop(0)
            return mock.Mock(stdout='{}')
        r.tf = tf
        return r

    def test_recovery_in_order(self):
        r = self.recovering()
        r.recover()
        self.assertEqual(self.calls, [(step, name) for name in ('api-recovery-teardown.tfplan', 'api-recovery.tfplan')
                                      for step in ('plan', 'show', 'apply')])
        r.absence.assert_called_once_with()

    def test_ownership_comes_before_any_change(self):
        for label, options in [('recovery-owner-tag', {'owner': 'another-run'}),
                               ('recovery-never-delete-preexisting', {'baseline': ['pool-1']})]:
            with self.subTest(label=label):
                r = self.recovering(**options)
                self.rejects(label, r.recover)
                self.assertEqual(self.calls, [])
                r.variables.assert_not_called()

    def test_only_the_reviewed_file_is_applied(self):
        for name in ('api-recovery-teardown.tfplan', 'api-recovery.tfplan'):
            with self.subTest(changed_while_shown=name):
                self.calls.clear()
                self.rejects('plan-changed-during-review', self.recovering(swap=('show', name)).recover)
                self.assertNotIn(('apply', name), self.calls)
        r = self.recovering()
        path = self.work / 'api-refresh.tfplan'
        path.write_bytes(b'reviewed')
        _, r.plans[str(path)] = r.saved_plan(path)
        self.calls.clear()
        path.write_bytes(b'other')
        self.rejects('reviewed-plan-hash', r.apply, path)
        self.rejects('reviewed-plan-hash', r.apply, self.recovered_file())
        self.assertEqual(self.calls, [])
        # No saved plan is applied past that check.
        source = (HERE / 'rehearse.py').read_text()
        self.assertEqual(source.count("self.tf('apply'"), 1)
        self.assertEqual(source.count("self.tf('show', '-json'"), 1)

    def recovered_file(self):
        path = self.work / 'never-reviewed.tfplan'
        path.write_bytes(b'x')
        return path


class SequenceTests(Quiet):
    """One root after the other, and the exit code of the whole run."""
    def run_all(self, outcome, recovery=None, receipts=None, control=None):
        r = rehearse.Rehearsal.__new__(rehearse.Rehearsal)
        r.meta, r.run_id, r.scenario, r.root_names = {'sha': 'a' * 40}, RUN_ID, 'all', list(rehearse.ALL)
        r.prepared = {'versions': dict.fromkeys(('emulator', 'terraform', 'awscli', 'provider'), '1')}
        r.controls = {str(i): 'PASS' if i < 9 and str(i) != control else 'NOT_TESTED' for i in range(1, 15)}
        r.results, r.notes, r.spec, r.current = {}, [], None, 'setup'
        r.isolation = r.startup = r.authenticate = r.prepare_root = mock.Mock()
        r.cleanup = mock.Mock(return_value=dict({'material': 'PASS', 'process': 'PASS'}, **(receipts or {})))
        started = []

        def lifecycle():
            started.append(r.name)
            r.creation_attempted = True
            if r.name == 'network' and outcome is not None:
                raise outcome
            r.ops = dict.fromkeys(r.ops, 'PASS')
            r.root_controls = dict.fromkeys(('9', '10', '11', '12', '13'), 'PASS')
        r.lifecycle, r.recover = lifecycle, mock.Mock(side_effect=recovery)
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(rehearse, 'Rehearsal', return_value=r), \
                mock.patch.object(rehearse, 'WORK', Path(folder)), mock.patch.object(rehearse, 'EVIDENCE', Path(folder)), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            code = rehearse.main()
        rows = [json.loads(line) for line in out.getvalue().splitlines()]
        return code, started, rows[-2]['record'], rows[-1]

    def test_the_next_root_starts_only_after_a_clean_end(self):
        both, first = ['network', 'api'], ['network']
        command = rehearse.Failure('command-failed:terraform', 'CreateX')
        for outcome, recovery, expected in [(None, None, both), (command, None, both), (command, Blocked('residual-resource:x'), first),
                                            (Blocked('api-tags:aws_vpc'), None, first), (KeyError('x'), None, first)]:
            with self.subTest(outcome=outcome, recovery=recovery):
                code, started, record, last = self.run_all(outcome, recovery)
                self.assertEqual((started, code), (expected, 0 if outcome is None else 1))
                self.assertEqual(list(record['roots']), both)
                api = record['roots']['api']
                self.assertEqual(api['status'], 'PASS' if expected == both else 'NOT_TESTED')
                self.assertEqual(set(api['operations'].values()), {api['status']})
                self.assertEqual(set(api['operations']), {*summarize.REQUIRED_OPERATIONS, 'teardown_plan', 'teardown'})
                self.assertEqual(last['status'], 'PASS' if outcome is None else 'INCOMPLETE')

    def test_exit_code_includes_every_control_and_cleanup(self):
        for options in ({'receipts': {'material': 'FAIL'}}, {'receipts': {'process': 'FAIL'}}, {'control': '7'}):
            with self.subTest(options=options):
                code, started, record, last = self.run_all(None, **options)
                self.assertEqual((code, started, last['status']), (1, ['network', 'api'], 'INCOMPLETE'))
                self.assertEqual(record['controls']['14'], 'NOT_TESTED' if 'receipts' in options else 'PASS')


class AuthenticationTests(Quiet):
    def authenticate(self, code):
        """Answers of a CLI called with changed credentials. The wire check behind it would always confirm a rejection."""
        r = harness()
        r.credentials, r.env = {'aws_access_key_id': 'DUMMY', 'aws_secret_access_key': 'DUMMY'}, {'AWS_CA_BUNDLE': 'x'}
        r.spec = None
        r.aws = mock.Mock(return_value={'Account': '000000000000', 'Arn': 'arn:aws:iam::000000000000:user/emulator'})
        r.run = mock.Mock(return_value=mock.Mock(returncode=code, stdout='', stderr=''))

        def http(request, context):
            if request == 'real':
                return contextlib.nullcontext(mock.Mock(status=200, read=lambda n: b''))
            raise rehearse.urllib.error.HTTPError(None, 403, 'x', {}, io.BytesIO(b''))
        r.http = http
        signed = iter(['real', 'changed', 'real', 'changed'])
        context = mock.Mock(verify_mode=rehearse.ssl.CERT_REQUIRED, check_hostname=True)
        with mock.patch.object(rehearse.ssl, 'create_default_context', return_value=context), \
                mock.patch.multiple(rehearse, cli_error_code=mock.Mock(return_value=None), signed_sts_request=lambda *a: next(signed),
                                    signed_sts_identity=lambda *a: r.aws(), sts_rejection=lambda *a: True,
                                    unsigned_sts_rejected=lambda *a: True):
            r.authenticate()
        return r

    def test_accepted_changed_credentials_stop_the_run(self):
        self.assertEqual(self.authenticate(254).controls['3'], 'PASS')
        self.rejects('auth-request-accepted', self.authenticate, 0)


def workflow():
    return yaml.load(WORKFLOW.read_text(), Loader=yaml.BaseLoader)


class WorkflowTests(Quiet):
    def test_committed_workflow_passes(self):
        workflow_contract.workflow_gate(workflow())

    def test_unsafe_mutations_rejected(self):
        def steps(w):
            return w['jobs']['rehearsal']['steps']

        def checkout(w, old, new):
            step = steps(w)[1]
            self.assertIn(old, step['run'])
            step['run'] = step['run'].replace(old, new, 1)

        def docker(w, old, new):
            s = steps(w)[3]
            assert old in s['run'], old
            s['run'] = s['run'].replace(old, new, 1)

        cases = [
            ('dispatch-only', lambda w: w['on'].update(pull_request={'branches': ['main']})),
            ('dispatch-only', lambda w: w['on'].update(pull_request_target={})),
            ('dispatch-only', lambda w: w['on'].update(push={'branches': ['main']})),
            ('dispatch-only', lambda w: w['on'].update(push={'branches': ['main'], 'paths': ['infra/**']})),
            ('dispatch-only', lambda w: w['on'].update(schedule=[{'cron': '0 0 * * 0'}])),
            ('permissions-concurrency', lambda w: w.update(permissions={'contents': 'write'})),
            ('permissions-concurrency', lambda w: w['concurrency'].update({'cancel-in-progress': 'true'})),
            ('standard-free-runner', lambda w: w['jobs']['rehearsal'].update({'runs-on': 'ubuntu-latest-8-cores'})),
            ('no-extra-runtime-privileges', lambda w: w['jobs']['rehearsal'].update(permissions={'id': 'write'})),
            ('job-env-contract', lambda w: w['jobs']['rehearsal']['env'].update(TARGET_SHA='${{ inputs.target_sha }}')),
            ('job-env-contract', lambda w: w['jobs']['rehearsal']['env'].update(AWS_ACCESS_KEY_ID='x')),
            ('dispatch-contract', lambda w: w['on']['workflow_dispatch']['inputs'].update(extra={'required': 'true'})),
            ('scenario-choice', lambda w: w['on']['workflow_dispatch']['inputs']['scenario'].update(options=['anything'])),
            ('consent-before-checkout', lambda w: steps(w).insert(0, steps(w).pop(1))),
            ('checkout-no-auth-lfs', lambda w: steps(w)[1].update({'with': {'persist-credentials': 'true'}})),
            ('checkout-no-auth-lfs', lambda w: checkout(w, 'ge 2.56.1', 'ge 2.18.0')),
            ('checkout-no-auth-lfs', lambda w: checkout(w, 'abi > minimum', 'abi >= minimum')),
            ('checkout-no-auth-lfs', lambda w: checkout(w, 'ldd "$helper"', 'true')),
            ('checkout-no-auth-lfs', lambda w: checkout(w, 'http.followRedirects=false', 'http.followRedirects=true')),
            ('checkout-no-auth-lfs', lambda w: checkout(w, 'workflow_dispatch)', 'push|workflow_dispatch)')),
            ('checkout-no-auth-lfs', lambda w: checkout(w, 'workflow_dispatch)', '*)')),
            ('checkout-no-auth-lfs', lambda w: checkout(w, 'refs/ci/event)', 'HEAD)')),
            ('checkout-no-auth-lfs', lambda w: checkout(w, '--no-recurse-submodules', '--recurse-submodules')),
            ('pinned-approved-checkout-only', lambda w: steps(w)[1].update(uses='actions/checkout@v4')),
            ('no-external-writes-or-host-network', lambda w: steps(w)[4].update(run=steps(w)[4]['run'] + '\n# actions/upload-artifact')),
            ('run-gate-e[\'ACTOR\']==e[\'OWNER\']', lambda w: steps(w)[0].update(
                run=steps(w)[0]['run'].replace("e['ACTOR']==e['OWNER']", 'True'))),
            ('run-gate-e[\'GITHUB_EVENT_NAME\']==\'workflow_dispatch\'', lambda w: steps(w)[0].update(
                run=steps(w)[0]['run'].replace("e['GITHUB_EVENT_NAME']=='workflow_dispatch'",
                                               "e['GITHUB_EVENT_NAME'] in ('push','workflow_dispatch')"))),
            ('run-gate-e[\'GITHUB_RUN_ATTEMPT\']==\'1\'', lambda w: steps(w)[0].update(
                run=steps(w)[0]['run'].replace("e['GITHUB_RUN_ATTEMPT']=='1'", 'True'))),
            ('run-gate-e[\'VISIBILITY\']==\'public\'', lambda w: steps(w)[0].update(
                run=steps(w)[0]['run'].replace("e['VISIBILITY']=='public'", 'True'))),
            ('docker-option-value', lambda w: docker(w, '--network none', '--network bridge')),
            ('unexpected-docker-option', lambda w: docker(w, '--read-only', '--read-only --ipc host')),
            ('docker-options-missing', lambda w: docker(w, ' --read-only', '')),
            ('docker-option-value', lambda w: docker(w, '--cap-drop ALL', '--cap-drop NET_RAW')),
            ('no-port-or-host-mount', lambda w: docker(w, '--rm', '--rm -v /:/host')),
            ('docker-tmpfs-bounds', lambda w: docker(w, 'size=3g', 'size=30g')),
            ('docker-image-and-report', lambda w: docker(w, '| tee "$RUNNER_TEMP/step2-safe-report.jsonl"', '')),
            ('strict-host-cleanup', lambda w: docker(w, 'trap cleanup EXIT', 'true')),
            ('summary-real-outcome', lambda w: steps(w)[4].pop('if')),
            ('verified-preparation-step', lambda w: steps(w)[2].update(run='python3 scripts/emulator-rehearsal/prepare.py')),
        ]
        for label, mutate in cases:
            with self.subTest(label=label):
                w = workflow()
                mutate(w)
                self.rejects(label, workflow_contract.workflow_gate, w)


GITHUB = {'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'workflow_dispatch', 'GITHUB_REF': 'refs/heads/main',
          'GITHUB_REPOSITORY': 'owner/repo',
          'GITHUB_WORKFLOW_REF': 'owner/repo/.github/workflows/aws-emulator-rehearsal.yml@refs/heads/main'}


class ContextTests(Quiet):
    def test_allowed_contexts(self):
        self.assertEqual(step2_prepare.execution_context(GITHUB), 'github-actions')
        self.assertEqual(step2_prepare.execution_context({}), 'local')

    def test_refused_contexts(self):
        for change in [{'GITHUB_EVENT_NAME': 'push'}, {'GITHUB_EVENT_NAME': 'pull_request'}, {'GITHUB_EVENT_NAME': 'schedule'},
                       {'GITHUB_REF': 'refs/heads/feature'}, {'GITHUB_REF': 'refs/pull/1/merge'},
                       {'GITHUB_WORKFLOW_REF': 'owner/repo/.github/workflows/terraform-offline-ci.yml@refs/heads/main'},
                       {'GITHUB_WORKFLOW_REF': 'owner/repo/.github/workflows/aws-emulator-rehearsal.yml@refs/heads/feature'},
                       {'GITHUB_REPOSITORY': 'fork/repo'}]:
            with self.subTest(change=change):
                self.assertIsNone(step2_prepare.execution_context(dict(GITHUB, **change)))
        self.assertIsNone(step2_prepare.execution_context({'CI': 'true'}))

    def test_preparation_deletes_nothing_and_needs_the_given_mirror(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder).resolve() / 'base'
            mirror = base / 'mirror/registry.terraform.io/hashicorp/aws'
            mirror.mkdir(parents=True)
            cases = [('step2-base-in-use', {}), ('step2-base-in-use', {'STEP2_PROVIDER_MIRROR': str(base / 'mirror')}),
                     ('provider-mirror-missing', {'STEP2_PROVIDER_MIRROR': str(base / 'absent')})]
            for label, change in cases:
                with self.subTest(label=label, change=sorted(change)), \
                        mock.patch.dict(os.environ, dict(change, STEP2_BASE=str(base)), clear=True), \
                        mock.patch.object(step2_prepare.repo_prepare, 'download', side_effect=AssertionError('download')), \
                        contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(step2_prepare.main([]), 1)
                self.assertEqual(json.loads(out.getvalue()), {'gate': label, 'status': 'BLOCKED'})
                self.assertTrue(mirror.is_dir())
            self.assertEqual([p.name for p in base.iterdir()], ['mirror'])
        # The launcher never deletes either, and an operator's own Python runs it.
        launcher = (HERE / 'launch.sh').read_text()
        self.assertNotRegex(launcher, r'rm -rf[^\n]*(?:\$T|/opt/step2)')
        self.assertNotIn('/usr/local/bin', launcher)

    def test_actions_preflight_refusals(self):
        head = 'a' * 40
        good = dict(GITHUB, ACTOR='owner', TRIGGERING_ACTOR='owner', OWNER='owner', VISIBILITY='public',
                    GITHUB_RUN_ATTEMPT='1', TARGET_SHA=head, GITHUB_SHA=head, RUNNER_KIND='self-hosted',
                    RUNNER_OS='Linux', RUNNER_ARCH='X64')
        # With a valid run identity the next gate (runner eligibility) is reached and refuses a self-hosted runner.
        self.assertEqual(step2_prepare.actions_preflight(good, head), 'runner-eligibility')
        for change in [{'ACTOR': 'someone'}, {'TRIGGERING_ACTOR': 'someone'}, {'VISIBILITY': 'private'},
                       {'GITHUB_REF': 'refs/heads/feature'}, {'GITHUB_RUN_ATTEMPT': '2'}, {'TARGET_SHA': 'b' * 40}]:
            with self.subTest(change=change):
                self.assertEqual(step2_prepare.actions_preflight(dict(good, **change), head), 'run-identity')
        self.assertEqual(step2_prepare.actions_preflight(good, 'c' * 40), 'run-identity')


def root_record(**override):
    base = {'description': 'network root', 'resources': 16, 'status': 'PASS',
            'operations': dict.fromkeys(summarize.REQUIRED_OPERATIONS, 'PASS'),
            'controls': {'9': 'PASS', '10': 'PASS', '11': 'PASS', '12': 'PASS', '13': 'PASS'}, 'resource_cleanup': 'PASS',
            'unsupported_apis': [], 'failure': None}
    base.update(override)
    return base


def record(roots=None, **override):
    base = {'run_id': '123-1', 'tested_sha': 'a' * 40, 'harness_sha256': 'b' * 64, 'scenario': 'all supported roots: network, api',
            'scenario_id': 'all',
            'versions': {'emulator': '1.0.385', 'terraform': '1.17.0', 'awscli': '2.35.0', 'provider': '6.72.0'},
            'execution': {'kind': 'github-actions', 'repository': 'owner/repo', 'run_id': '123', 'run_attempt': '1',
                          'event': 'workflow_dispatch',
                          'run_url': 'https://github.com/owner/repo/actions/runs/123',
                          'workflow_ref': 'owner/repo/.github/workflows/aws-emulator-rehearsal.yml@refs/heads/main',
                          'runner': 'ubuntu-24.04 (GitHub-hosted)'},
            'controls': {str(i): 'PASS' for i in range(1, 15)},
            'roots': roots if roots is not None else {
                'network': root_record(),
                'api': root_record(description='api root', resources=7, operations=dict(
                    dict.fromkeys(summarize.REQUIRED_OPERATIONS, 'PASS'), teardown_plan='PASS', teardown='PASS'))},
            'known_gaps': {'tfstate': 'S3 Control gap'},
            'material_cleanup': 'PASS', 'process_cleanup': 'PASS', 'failure': None}
    base.update(override)
    return base


SUMMARY_ENV = dict(GITHUB, GITHUB_RUN_ID='123', GITHUB_RUN_ATTEMPT='1', TARGET_SHA='a' * 40,
                   EXECUTION_STATUS='success', CONSENT_ACCEPTED='true', SCENARIO='all')


def report(rows):
    handle = tempfile.NamedTemporaryFile('w', suffix='.jsonl', delete=False)
    handle.write(''.join(json.dumps(r) + '\n' for r in rows))
    handle.close()
    return handle.name


class SummaryTests(Quiet):
    def run_summary(self, rows, env=SUMMARY_ENV):
        path = report(rows)
        out = Path(tempfile.mkdtemp()) / 'summary.md'
        saved = dict(os.environ)
        try:
            os.environ.clear(); os.environ.update(env, GITHUB_STEP_SUMMARY=str(out))
            code = summarize.main([path])
        finally:
            os.environ.clear(); os.environ.update(saved)
            os.unlink(path)
        return code, out.read_text()

    def good(self, **override):
        return [{'gate': 'control-1', 'status': 'PASS'},
                {'gate': 'refresh-convergence', 'status': 'PASS', 'root': 'network', 'drift': [{'address': 'module.network.aws_eip.nat["ca-central-1a"]'}]},
                {'gate': 'summary-record', 'status': 'PASS', 'record': record(**override)},
                {'gate': 'host-cleanup', 'status': 'PASS'}]

    def test_complete_pass_names_the_ci_run(self):
        code, text = self.run_summary(self.good())
        self.assertEqual(code, 0)
        self.assertIn('**Result: PASS**', text)
        self.assertIn('https://github.com/owner/repo/actions/runs/123', text)
        self.assertIn('aws-emulator-rehearsal.yml@refs/heads/main', text)
        self.assertIn('manual dispatch by the Owner', text)
        self.assertIn('Owner decision 2026-11-20', text)
        self.assertEqual(sum(1 for line in text.splitlines() if re.fullmatch(r'\| \d+ \| .+ \| PASS \|', line)), 14)
        self.assertIn('; second refresh unchanged', text)
        # A run that stopped before the second refresh does not claim its result.
        unread = root_record(status='FAIL', operations=dict(dict.fromkeys(summarize.REQUIRED_OPERATIONS, 'PASS'), read='FAIL'))
        stopped = self.run_summary(self.good(roots=dict(record()['roots'], network=unread)))[1]
        self.assertIn('; second refresh not confirmed', stopped)
        self.assertNotIn('; second refresh unchanged', stopped)
        self.assertIn('| teardown | n/a | PASS |', text)
        self.assertIn('tfstate: S3 Control gap', text)
        self.assertEqual(summarize.SCOPES, {'all': set(rehearse.ALL), **{name: {name} for name in rehearse.SCENARIOS}})
        self.assertEqual(summarize.TEARDOWN_ROOTS, {n for n, spec in rehearse.SCENARIOS.items() if 'teardown' in spec})
        self.assertEqual(summarize.REQUIRED_OPERATIONS, rehearse.OPERATIONS)
        for name in rehearse.SCENARIOS:
            with self.subTest(scenario=name):
                rows = self.good(roots={name: record()['roots'].get(name, root_record())}, scenario_id=name, known_gaps={})
                self.assertEqual(self.run_summary(rows, dict(SUMMARY_ENV, SCENARIO=name))[0], 0)

    def test_incomplete_or_missing_evidence_fails(self):
        def roots(**over):
            return {'network': root_record(**over)}
        cases = [
            ('summary record missing', [r for r in self.good() if r['gate'] != 'summary-record']),
            ('host cleanup MISSING', self.good()[:-1]),
            ('host cleanup FAIL', self.good()[:-1] + [{'gate': 'host-cleanup', 'status': 'FAIL'}]),
            ('not every control PASS', self.good(controls=dict({str(i): 'PASS' for i in range(1, 15)}, **{'7': 'NOT_TESTED'}))),
            ('root network FAIL', self.good(roots=roots(status='FAIL'))),
            ('root network operations not all PASS', self.good(roots=roots(operations=dict(
                dict.fromkeys(summarize.REQUIRED_OPERATIONS, 'PASS'), destroy='FAIL')))),
            ('root network operations not all PASS', self.good(roots=roots(operations={'plan': 'PASS'}))),
            ('root network operations not all PASS', self.good(roots=roots(operations=dict(
                dict.fromkeys(summarize.REQUIRED_OPERATIONS, 'PASS'), teardown='FAIL')))),
            ('root network resource cleanup FAIL', self.good(roots=roots(resource_cleanup='FAIL'))),
            ('no root rehearsed', self.good(roots={})),
            ('material cleanup FAIL', self.good(material_cleanup='FAIL')),
            ('run identity mismatch', self.good(run_id='999-1')),
            ('run identity mismatch', self.good(tested_sha='c' * 40)),
            ('failure recorded', self.good(failure={'operation': 'setup', 'label': 'x', 'api': None})),
            ('summary gate failed', [dict(r, status='FAIL') if r['gate'] == 'summary-record' else r for r in self.good()]),
            ('host cleanup duplicated', self.good() + [{'gate': 'host-cleanup', 'status': 'PASS'}]),
            ('scenario roots mismatch', self.good(roots={'network': root_record()})),
            ('scenario roots mismatch', self.good(roots=dict(record()['roots'], tfstate=root_record()))),
            ('scenario roots mismatch', self.good(scenario_id='network')),
            ('run identity mismatch', self.good(execution=dict(record()['execution'], run_attempt='2'))),
            ('run identity mismatch', self.good(execution=dict(record()['execution'], repository='another/repo'))),
            ('run identity mismatch', self.good(execution=dict(record()['execution'], event='push'))),
            ('root api operation set mismatch', self.good(roots=dict(record()['roots'], api=root_record()))),
            ('root network controls incomplete', self.good(roots=dict(record()['roots'], network=root_record(controls={})))),
            ('root network failure recorded', self.good(roots=dict(record()['roots'], network=root_record(
                failure={'operation': 'plan', 'label': 'x', 'api': None})))),
        ]
        for problem, rows in cases:
            with self.subTest(problem=problem):
                code, text = self.run_summary(rows)
                self.assertEqual(code, 1)
                self.assertNotIn('**Result: PASS**', text)
                self.assertIn(problem, text)
        for scenario in ('', 'unknown', 'network'):
            code, text = self.run_summary(self.good(), dict(SUMMARY_ENV, SCENARIO=scenario))
            self.assertEqual(code, 1)
            self.assertIn('scenario roots mismatch', text)
        code, text = self.run_summary(self.good(), dict(SUMMARY_ENV, GITHUB_ACTIONS='false'))
        self.assertEqual(code, 1)
        self.assertIn('execution context mismatch', text)
        # Two failed roots still give the full list of problems and the tables.
        broken = root_record(status='FAIL', operations={}, controls={}, resource_cleanup='NOT_TESTED', failure={'operation': 'plan'})
        code, text = self.run_summary(self.good(roots={'network': broken, 'api': broken}))
        self.assertEqual(code, 1)
        self.assertIn('**Result: INCOMPLETE** (', text)
        self.assertIn('root api resource cleanup NOT_TESTED; root network operation set mismatch', text)
        code, text = self.run_summary(self.good(), dict(SUMMARY_ENV, EXECUTION_STATUS='failure'))
        self.assertEqual(code, 1)
        code, text = self.run_summary(self.good(), dict(SUMMARY_ENV, CONSENT_ACCEPTED=''))
        self.assertEqual(code, 1)
        code, text = self.run_summary(self.good() + [{'gate': 'summary-record', 'status': 'PASS', 'record': record()}])
        self.assertEqual(code, 1)

    def test_unsafe_text_blocks(self):
        for rows in (self.good(scenario='<script>'), self.good(roots=['network', 'api'])):
            code, text = self.run_summary(rows)
            self.assertEqual(code, 1)
            self.assertIn('**Result: BLOCKED**', text)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'rows.jsonl'
            path.write_text('{"gate":"summary-record","status":"PASS","record":{"scenario_id":"all","scenario_id":"api"}}\n')
            with self.assertRaisesRegex(summarize.Invalid, '^duplicate-json-key$'):
                summarize.load(path)


if __name__ == '__main__':
    unittest.main(verbosity=1)
