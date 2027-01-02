#!/usr/bin/env python3
"""Offline negative, mutation and tamper tests for the emulator run evidence ledger.

Synthetic logs and the committed ledger only: no network, GitHub API, emulator or
Terraform. Every mutation must be rejected with its specific label, and no run
without complete structured evidence may become PASS.
"""
import copy
import io
import contextlib
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'ci')]
import harvest  # noqa: E402
from harvest import Invalid  # noqa: E402
import ledger_run_list as run_list  # noqa: E402

REPO = HERE.parents[1]
LEDGER = REPO / 'docs/evidence/emulator-runs'
REHEARSAL = '.github/workflows/aws-emulator-rehearsal.yml'
REPRESENTATIVE = '.github/workflows/aws-emulator-verification.yml'
SHA = 'a' * 40
RUN_ID = 900000000001

HARNESS = b'''
M = 'module.network.'
SERVICES = ['sts']
EXPECTED = {
    M + 'aws_vpc.this': 'aws_vpc',
    M + 'aws_subnet.private["private1"]': 'aws_subnet',
    M + 'aws_security_group.endpoints[0]': 'aws_security_group',
    **{M + f'aws_vpc_endpoint.interface["{s}"]': 'aws_vpc_endpoint' for s in SERVICES},
}
ENDPOINT_TYPES = {'aws_security_group', 'aws_vpc_security_group_ingress_rule', 'aws_vpc_endpoint'}
OPERATIONS = ['plan', 'create', 'api_create', 'read', 'update_plan', 'update', 'api_update', 'no_op',
              'destroy_plan', 'destroy', 'state_empty', 'api_absence', 'baseline_preserved']
'''
HARNESS_SHA256 = hashlib.sha256(HARNESS).hexdigest()
LIFECYCLE = b'# lifecycle\n'
GATES = ('OPERATIONS = ' + repr(harvest.REPRESENTATIVE_OPERATIONS) + '\n').encode()
ADDRESSES = ['module.network.aws_subnet.private["private1"]', 'module.network.aws_vpc.this']
TEST_HARNESSES = {
    HARNESS_SHA256: {'kind': 'step2-rehearsal', 'format': 'test', 'records_counts': True, 'root_controls': False,
                     'operations': list(harvest.STEP2_BASE_OPERATIONS),
                     'scenarios': {'no-interface-endpoints': {'network': {
                         'resources': 2, 'inventory_sha256': harvest.inventory_digest(ADDRESSES),
                         'operations': list(harvest.STEP2_BASE_OPERATIONS), 'api_ids': ['vpc_id']}}}},
    hashlib.sha256(LIFECYCLE).hexdigest(): {
        'kind': 'representative', 'format': 'test', 'records_counts': False, 'root_controls': False,
        'operations': list(harvest.REPRESENTATIVE_OPERATIONS),
        'scenarios': {'aws_vpc.proof': {'representative-vpc-proof': {
            'resources': 1, 'inventory_sha256': harvest.inventory_digest(['aws_vpc.proof']),
            'operations': list(harvest.REPRESENTATIVE_OPERATIONS), 'api_ids': ['vpc_id']}}}},
}
# The real consolidated (multi-root) harness of this branch, served for SHA_V2.
SHA_V2 = 'c' * 40
HARNESS_V2 = (REPO / 'scripts/emulator-rehearsal/rehearse.py').read_bytes()
HARNESS_V2_SHA256 = hashlib.sha256(HARNESS_V2).hexdigest()
ADAPTER = b'resource "aws_vpc" "proof" {\n  cidr_block = "10.0.0.0/16"\n}\n'
WORKFLOW_SOURCE = '\n'.join('      - name: ' + n for n in [
    'Require main, the Owner and a public repository', 'Checkout reviewed target without credentials',
    'Prepare verified packages, provider mirror and image context',
    'Build temporary image and run the isolated rehearsal', 'Nonsecret summary',
    'Require owner cost confirmation and reviewed main SHA', 'Prepare verified packages and offline dependencies',
    'Build temporary image and run isolated verification']).encode()
OPS = ['plan', 'create', 'api_create', 'read', 'update_plan', 'update', 'api_update', 'no_op', 'destroy_plan',
       'destroy', 'state_empty', 'api_absence', 'baseline_preserved']


def fake_git(repo, sha, path):
    if repo is not None and sha == SHA_V2:
        return {'scripts/emulator-rehearsal/rehearse.py': HARNESS_V2, REHEARSAL: WORKFLOW_SOURCE}.get(path)
    if repo is None or sha != SHA:
        return None
    return {'scripts/emulator-rehearsal/rehearse.py': HARNESS,
            'scripts/emulator-verification/lifecycle.py': LIFECYCLE,
            'scripts/emulator-verification/gates.py': GATES,
            'scripts/emulator-verification/adapter/main.tf': ADAPTER,
            REHEARSAL: WORKFLOW_SOURCE, REPRESENTATIVE: WORKFLOW_SOURCE}.get(path)


def steps(conclusions, names=None):
    names = names or ['Require main, the Owner and a public repository', 'Checkout reviewed target without credentials',
                      'Prepare verified packages, provider mirror and image context',
                      'Build temporary image and run the isolated rehearsal', 'Nonsecret summary']
    out = [{'number': 1, 'name': 'Set up job', 'conclusion': 'success'}]
    out += [{'number': i + 2, 'name': n, 'conclusion': c} for i, (n, c) in enumerate(zip(names, conclusions))]
    return out + [{'number': 13, 'name': 'Complete job', 'conclusion': 'success'}]


def meta(workflow=REHEARSAL, conclusion='success', lines=None, kind='full', step_conclusions=None):
    run = {'id': RUN_ID, 'attempt': 1, 'number': 7, 'event': 'push', 'head_branch': 'main', 'head_sha': SHA,
           'status': 'completed', 'conclusion': conclusion, 'created_at': '2026-11-20T01:00:00Z',
           'updated_at': '2026-11-20T01:05:00Z', 'actor_is_repository_owner': True,
           'triggering_actor_is_repository_owner': True}
    names = None if workflow == REHEARSAL else [
        'Require owner cost confirmation and reviewed main SHA', 'Checkout reviewed target without credentials',
        'Prepare verified packages and offline dependencies', 'Build temporary image and run isolated verification',
        'Nonsecret summary']
    job = {'id': 900000000002, 'name': 'rehearsal' if workflow == REHEARSAL else 'representative',
           'conclusion': conclusion, 'runner_label': 'ubuntu-24.04', 'started_at': '2026-11-20T01:00:05Z',
           'completed_at': '2026-11-20T01:04:59Z',
           'steps': steps(step_conclusions or ['success'] * 5, names)}
    return {'workflow': workflow, 'run': run, 'job': job, 'log': {'kind': kind, 'lines': lines or 0}}


def record(**changes):
    rec = {'run_id': '%d-1' % RUN_ID, 'tested_sha': SHA, 'harness_sha256': HARNESS_SHA256,
           'execution': {'kind': 'github-actions', 'repository': harvest.REPOSITORY,
                         'workflow_ref': harvest.REPOSITORY + '/' + REHEARSAL + '@refs/heads/main', 'event': 'push',
                         'run_id': str(RUN_ID), 'run_attempt': '1', 'run_url': harvest.RUN_URL + str(RUN_ID),
                         'runner': 'ubuntu-24.04 (GitHub-hosted)'},
           'scenario': 'network root without interface_endpoints',
           'versions': {'emulator': '1.0.385', 'terraform': '1.17.0', 'awscli': '2.35.0', 'provider': '6.72.0'},
           'controls': {k: 'PASS' for k in harvest.CONTROLS}, 'operations': {k: 'PASS' for k in OPS},
           'resource_cleanup': 'PASS', 'material_cleanup': 'PASS', 'process_cleanup': 'PASS', 'unsupported_apis': [],
           'scenario_id': 'no-interface-endpoints', 'notes': [], 'failure': None}
    rec.update(changes)
    return rec


def log(rows, extra=()):
    lines = ['2026-11-20T01:00:06.0000000Z   TARGET_SHA: ' + SHA]
    lines += ['2026-11-20T01:01:00.%07dZ %s' % (i, json.dumps(r)) for i, r in enumerate(rows)]
    lines += list(extra)
    return '\n'.join(lines) + '\n'


def step2_rows(rec=None, plan=2, extra=(), drop=()):
    rows = [{'gate': 'plan', 'status': 'PASS', 'resources': plan},
            {'gate': 'api-identity-create', 'status': 'PASS', 'vpc_id': 'vpc-0000000000000009c', 'owned': 2},
            {'gate': 'api-identity-updated', 'status': 'PASS', 'vpc_id': 'vpc-0000000000000009c', 'owned': 2}]
    return [r for r in rows if r['gate'] not in drop] + [
            *extra,
            {'gate': 'summary-record', 'status': 'PASS', 'record': rec or record()},
            {'gate': 'host-cleanup', 'status': 'PASS'}]


class Harvest(unittest.TestCase):
    def setUp(self):
        self.original = harvest.git_show
        self.pinned = dict(harvest.KNOWN_HARNESSES)
        harvest.git_show = fake_git
        harvest.KNOWN_HARNESSES.update(copy.deepcopy(TEST_HARNESSES))

    def tearDown(self):
        harvest.git_show = self.original
        harvest.KNOWN_HARNESSES.clear()
        harvest.KNOWN_HARNESSES.update(self.pinned)

    def build(self, rows, m=None, text=None):
        text = text if text is not None else log(rows)
        m = m or meta(lines=len(text.splitlines()))
        return harvest.build(m, text, REPO, '2026-11-20T02:00:00Z')

    def rejects(self, label, fn, *args):
        with self.assertRaises(Invalid) as caught:
            fn(*args)
        self.assertEqual(str(caught.exception), label)


class Step2Build(Harvest):
    def test_complete_record_is_pass_with_reviewed_addresses(self):
        entry = self.build(step2_rows())
        self.assertEqual(entry['result']['overall'], 'PASS')
        self.assertEqual(entry['roots'][0]['resource_addresses'],
                         ['module.network.aws_subnet.private["private1"]', 'module.network.aws_vpc.this'])
        self.assertTrue(entry['tested']['harness_verified_against_git'])
        self.assertEqual([r['status'] for r in entry['out_of_scope_roots'] if r['name'] == 'tfstate'],
                         ['EMULATOR_COMPATIBILITY_BLOCKED'])

    def assert_insufficient(self, entry, reason):
        self.assertEqual(entry['result']['overall'], 'INSUFFICIENT_EVIDENCE')
        self.assertEqual(entry['roots'][0]['result'], 'INSUFFICIENT_EVIDENCE')
        self.assertTrue(any(reason in gap for gap in entry['evidence_gaps']), entry['evidence_gaps'])

    def test_missing_required_operation_key_is_never_pass(self):
        for op in ('destroy', 'api_absence', 'baseline_preserved'):
            ops = {k: 'PASS' for k in OPS if k != op}
            with self.subTest(op=op):
                self.assert_insufficient(self.build(step2_rows(record(operations=ops))),
                                         'Required operations not recorded: ' + op)

    def test_missing_independent_api_or_plan_evidence_is_never_pass(self):
        self.assert_insufficient(self.build(step2_rows(drop=('api-identity-create', 'api-identity-updated'))),
                                 'Independent API resource ID missing')
        self.assert_insufficient(self.build(step2_rows(drop=('api-identity-updated',))),
                                 'Independent API identity counts missing')
        self.assert_insufficient(self.build(step2_rows(drop=('plan',))), 'Plan gate evidence missing')

    def test_unpinned_harness_version_is_never_pass(self):
        harvest.KNOWN_HARNESSES.pop(HARNESS_SHA256)
        self.assert_insufficient(self.build(step2_rows()), 'Harness version not pinned')

    def test_pinned_operation_list_must_match_the_harness(self):
        harvest.KNOWN_HARNESSES[HARNESS_SHA256]['operations'] = OPS[:-1]
        self.assert_insufficient(self.build(step2_rows()), 'differs from the pinned list')

    def test_pinned_inventory_must_match_the_harness(self):
        harvest.KNOWN_HARNESSES[HARNESS_SHA256]['scenarios']['no-interface-endpoints']['network']['inventory_sha256'] = '0' * 64
        self.assert_insufficient(self.build(step2_rows()), 'Resource inventory differs')

    def test_registration_kind_defaults_to_regular_and_is_validated(self):
        text = log(step2_rows())
        m = meta(lines=len(text.splitlines()))
        self.assertEqual(self.build(step2_rows())['harvest']['registration'], 'regular')
        self.assertEqual(harvest.build(m, text, REPO, '2026-11-20T02:00:00Z', 'initial-backfill')['harvest']['registration'],
                         'initial-backfill')
        self.rejects('registration', harvest.build, m, text, REPO, '2026-11-20T02:00:00Z', 'late')

    def test_multi_root_keys_are_refused_on_a_single_root_record(self):
        self.rejects('summary-record-keys', self.build, step2_rows(record(known_gaps={})))

    def test_failed_control_or_operation_is_never_pass(self):
        for rec in (record(controls=dict({k: 'PASS' for k in harvest.CONTROLS}, **{'7': 'FAIL'})),
                    record(operations=dict({k: 'PASS' for k in OPS}, destroy='FAIL')),
                    record(resource_cleanup='FAIL')):
            text = log(step2_rows(rec))
            entry = self.build(None, meta(conclusion='failure', lines=len(text.splitlines()),
                                          step_conclusions=['success'] * 3 + ['failure', 'failure']), text)
            self.assertEqual(entry['result']['overall'], 'FAIL')
            self.assertEqual(entry['roots'][0]['result'], 'FAIL')

    def test_success_conclusion_with_failed_record_is_still_fail(self):
        rec = record(controls=dict({k: 'PASS' for k in harvest.CONTROLS}, **{'7': 'FAIL'}))
        text = log(step2_rows(rec))
        self.assertEqual(self.build(None, meta(lines=len(text.splitlines())), text)['result']['overall'], 'FAIL')

    def test_record_identity_and_shape_mutations(self):
        cases = [
            ('summary-record-count', step2_rows() + [{'gate': 'summary-record', 'status': 'PASS', 'record': record()}]),
            ('summary-record-keys', step2_rows(dict(record(), state={'serial': 1}))),
            ('summary-identity', step2_rows(record(run_id='1-1'))),
            ('summary-identity', step2_rows(record(execution=dict(record()['execution'], run_attempt='2')))),
            ('summary-identity', step2_rows(record(execution=dict(record()['execution'],
                                                                 workflow_ref='x/y/.github/workflows/z.yml@refs/heads/main')))),
            ('summary-execution-keys', step2_rows(record(execution=dict(record()['execution'], token='x')))),
            ('summary-tested-sha', step2_rows(record(tested_sha='b' * 40))),
            ('summary-event', step2_rows(record(execution=dict(record()['execution'], event='workflow_dispatch')))),
            ('summary-harness-hash-mismatch', step2_rows(record(harness_sha256='0' * 64))),
            ('summary-plan-count', step2_rows(plan=3)),
            ('summary-versions', step2_rows(record(versions={'emulator': '1'}))),
            ('summary-controls', step2_rows(record(controls={'1': 'PASS'}))),
            ('summary-operations', step2_rows(record(operations={'apply_everything': 'PASS'}))),
            ('summary-scenario', step2_rows(record(scenario_id='all-roots'))),
        ]
        for label, rows in cases:
            with self.subTest(label=label):
                self.rejects(label, self.build, rows)

    def test_sensitive_values_in_records_are_rejected(self):
        for text, label in [('AKIA' + 'ABCDEFGHIJKLMNOP', 'entry-aws-access-key-id'),
                            ('-----BEGIN RSA PRIVATE KEY', 'entry-private-key'),
                            ('aws_secret_access_key=x', 'entry-aws-secret-field'),
                            ('owner@example.com', 'entry-email-address'),
                            ('account 123456789012', 'entry-real-account-id'),
                            ('ghp_' + 'a' * 30, 'entry-github-token'),
                            ('wJalrXUtnFEMIK7MDENG' + 'bPxRfiCYEXAMPLEKEY12', 'entry-opaque-token'),
                            ('line\nbreak', 'entry-unsafe-characters'),
                            ('line at the end\n', 'entry-unsafe-characters'),
                            ('pipe | breaks tables', 'entry-unsafe-characters')]:
            with self.subTest(label=label):
                self.rejects(label, self.build, step2_rows(record(scenario=text)))

    def test_log_limits_and_row_shapes(self):
        base = log(step2_rows())
        cases = [
            ('log-too-large', base + 'x' * (harvest.MAX_LOG_BYTES + 1)),
            ('log-too-many-lines', base + '\n' * (harvest.MAX_LOG_LINES + 1)),
            ('row-too-large', base + '2026-11-20T01:02:00.0Z {"gate": "x", "status": "PASS", "pad": "%s"}\n'
             % ('y' * harvest.MAX_ROW_BYTES)),
            ('row-not-json', base + '2026-11-20T01:02:00.0Z {"gate": "x", "status": }\n'),
            ('row-shape', base + '2026-11-20T01:02:00.0Z {"gate": "x", "status": "GREAT"}\n'),
            ('row-shape', base + '2026-11-20T01:02:00.0Z {"gate": "x", "status": "INCOMPLETE"}\n'),
            ('row-shape', base + '2026-11-20T01:02:00.0Z {"gate": "summary", "status": ["PASS"]}\n'),
            ('row-gate-name', base + '2026-11-20T01:02:00.0Z {"gate": "X Y", "status": "PASS"}\n'),
            ('step2-row-keys', base + '2026-11-20T01:02:00.0Z {"gate": "plan", "status": "PASS", "state": {"serial": 1}}\n'),
        ]
        for label, text in cases:
            with self.subTest(label=label):
                self.rejects(label, self.build, None, meta(lines=len(text.splitlines())), text)
        # A value that only ends with a newline is not the value: every pattern covers the whole text.
        for pattern, value in [(harvest.VPC_ID, 'vpc-0000000000000009c'), (harvest.SAFE_TEXT, 'text'), (harvest.HEX, 'a' * 40),
                               (harvest.SHA, SHA), (harvest.SHA256, 'a' * 64), (harvest.TIME, '2026-11-20T01:00:00Z'),
                               (harvest.API_ID_FORMATS['user_pool_id'], POOL), (harvest.API_ID_FORMATS['rest_api_id'], REST)]:
            self.assertIsNotNone(pattern.match(value))
            self.assertIsNone(pattern.match(value + '\n'), pattern.pattern)

    def test_metadata_consistency(self):
        text = log(step2_rows())
        lines = len(text.splitlines())
        m = meta(lines=lines)
        m['run']['token'] = 'x'
        self.rejects('run-unknown', self.build, None, m, text)
        self.rejects('meta-log-lines', self.build, None, meta(lines=lines + 1), text)
        self.rejects('log-head-sha', self.build, None, meta(lines=lines), text.replace(SHA, 'c' * 40))
        m = meta(lines=lines)
        m['job']['steps'][2]['name'] = 'Upload artifact'
        self.rejects('meta-step-not-in-workflow', self.build, None, m, text)
        m = meta(lines=lines, kind='unavailable')
        self.rejects('meta-log-kind-mismatch', self.build, None, m, text)

    def test_no_record_is_blocked_with_untested_controls(self):
        text = '\n'.join(['2026-11-20T01:00:06.1000000Z ##[group]Run set -euo pipefail',
                          '2026-11-20T01:00:06.2000000Z   OWNER_CHECKED_AT: 2026-11-20T10:30:00+09:00',
                          '2026-11-20T01:00:06.3000000Z   File "<stdin>", line 7, in <module>',
                          '2026-11-20T01:00:06.4000000Z AssertionError']) + '\n'
        m = meta(conclusion='failure', kind='excerpt', lines=80,
                 step_conclusions=['failure', 'skipped', 'skipped', 'skipped', 'failure'])
        entry = self.build(None, m, text)
        self.assertEqual(entry['result']['overall'], 'BLOCKED')
        self.assertEqual(entry['result']['failure']['diagnostic'], 'RUN_GATE_ASSERTION')
        self.assertIn('1794 s after the gate ran', entry['result']['failure']['cause'])
        self.assertTrue(all(v == 'NOT_TESTED' for v in entry['controls'].values()))
        self.assertEqual(entry['roots'], [])
        self.assertTrue(any(text.startswith('No resource operation ran') for text in entry['observations']))
        # A run that was cut off after an operation does not claim that none ran.
        for rows, where, expected in [
                ([{'gate': 'root-start', 'status': 'PASS', 'root': 'network'}, {'gate': 'plan', 'status': 'PASS', 'resources': 2},
                  {'gate': 'create', 'status': 'PASS'}], 'evidence_gaps', 'operations with a row: plan, create'),
                ([{'gate': 'versions', 'status': 'PASS'}], 'observations', 'no row of a resource operation')]:
            with self.subTest(expected=expected):
                text = log(rows)
                entry = self.build(None, meta(conclusion='cancelled', lines=len(text.splitlines()),
                                              step_conclusions=['success'] * 3 + ['cancelled', 'skipped']), text)
                self.assertEqual(entry['result']['overall'], 'INSUFFICIENT_EVIDENCE')
                self.assertTrue(any(expected in value for value in entry[where]), entry[where])
                self.assertFalse(any('No resource operation ran' in value for value in entry['observations']))

    def test_inventory_evaluator_refuses_code(self):
        # Unevaluable assignments are skipped, never run: the inventory is then missing.
        self.rejects('inventory-missing', harvest.step2_inventory,
                     "M = 'x'\nEXPECTED = {__import__('os').getcwd(): 'aws_vpc'}\nENDPOINT_TYPES = []\n",
                     'full')
        import ast
        for code in ("__import__('os').getcwd()", "open('x')", "M.upper()", "[1][0]", "{k: v for k in X for v in Y}"):
            with self.subTest(code=code):
                self.rejects('inventory-literal', harvest.Literal({'M': 'x', 'X': [], 'Y': []}).value,
                             ast.parse(code, mode='eval').body)
        self.rejects('inventory-missing', harvest.step2_inventory, "M = 'x'\n", 'full')


class RepresentativeBuild(Harvest):
    def rows(self, **identity):
        out = [{'gate': 'verified-preparation', 'status': 'PASS', 'sha': SHA, 'emulator': '1.0.385',
                'terraform': '1.17.0', 'awscli': '2.35.0', 'provider': '6.72.0'},
               dict({'gate': 'execution-identity', 'status': 'PASS', 'sha': SHA, 'run_id': '%d-1' % RUN_ID}, **identity)]
        out += [{'gate': 'control-' + k, 'status': 'PASS'} for k in harvest.CONTROLS]
        out += [{'gate': op, 'status': 'PASS'} for op in harvest.REPRESENTATIVE_OPERATIONS]
        out += [{'gate': 'api_create', 'status': 'PASS', 'resource_id': 'vpc-0000000000000009b'},
                {'gate': 'resource-cleanup', 'status': 'PASS'}, {'gate': 'process-cleanup', 'status': 'PASS'},
                {'gate': 'lifecycle-evidence-complete', 'status': 'PASS'}, {'gate': 'host-cleanup', 'status': 'PASS'}]
        return out

    def representative(self, rows):
        text = log(rows)
        return self.build(None, meta(REPRESENTATIVE, lines=len(text.splitlines())), text)

    def test_complete_rows_are_pass(self):
        entry = self.representative(self.rows())
        self.assertEqual(entry['result']['overall'], 'PASS')
        self.assertEqual(entry['roots'][0]['resource_addresses'], ['aws_vpc.proof'])
        self.assertEqual(entry['tested']['required_operations'], harvest.REPRESENTATIVE_OPERATIONS)

    def test_missing_operation_or_api_id_is_never_pass(self):
        rows = [r for r in self.rows() if r['gate'] != 'destroy']
        entry = self.representative(rows)
        self.assertEqual(entry['result']['overall'], 'INSUFFICIENT_EVIDENCE')
        self.assertIn('Required operations not recorded: destroy', ' '.join(entry['evidence_gaps']))
        rows = [dict(r) for r in self.rows()]
        for r in rows:
            r.pop('resource_id', None)
        entry = self.representative(rows)
        self.assertEqual(entry['result']['overall'], 'INSUFFICIENT_EVIDENCE')
        self.assertIn('Independent API resource ID missing', ' '.join(entry['evidence_gaps']))

    def test_failure_rows_keep_harness_status_and_diagnostic(self):
        rows = self.rows()[:20] + [{'gate': 'auth-invalid-signature', 'status': 'BLOCKED',
                                    'diagnostic': 'AUTH_UNCLASSIFIED_REJECTION'},
                                   {'gate': 'execution', 'status': 'BLOCKED', 'diagnostic': 'AUTH_REJECTION_UNPROVEN'},
                                   {'gate': 'host-cleanup', 'status': 'PASS'}]
        text = log(rows)
        m = meta(REPRESENTATIVE, 'failure', len(text.splitlines()), step_conclusions=['success'] * 3 + ['failure'] * 2)
        entry = self.build(None, m, text)
        self.assertEqual(entry['result']['overall'], 'BLOCKED')
        self.assertEqual(entry['result']['failure']['diagnostic'], 'AUTH_UNCLASSIFIED_REJECTION')
        self.assertNotEqual(entry['roots'][0]['result'], 'PASS')

    def test_row_mutations(self):
        for label, rows in [('gate-row-keys', self.rows() + [{'gate': 'x', 'status': 'PASS', 'state': 'y'}]),
                            ('gate-identity', self.rows(run_id='1-1')),
                            ('gate-row-diagnostic', self.rows() + [{'gate': 'x', 'status': 'FAIL', 'diagnostic': 'bad code'}]),
                            ('gate-resource-id', self.rows() + [{'gate': 'x', 'status': 'PASS', 'resource_id': 'i-1'}])]:
            with self.subTest(label=label):
                text = log(rows)
                self.rejects(label, self.build, None, meta(REPRESENTATIVE, lines=len(text.splitlines())), text)


TEARDOWN_OPS = harvest.STEP2_TEARDOWN_OPERATIONS
POOL, REST = 'ca-central-1_AbCd1234', 'a1b2c3d4e5'


def v2_root(resources, ops, **changes):
    root = {'description': 'x', 'resources': resources, 'status': 'PASS', 'operations': {k: 'PASS' for k in ops},
            'controls': {k: 'PASS' for k in harvest.ROOT_CONTROLS}, 'resource_cleanup': 'PASS', 'unsupported_apis': [],
            'failure': None}
    root.update(changes)
    return root


def v2_record(**changes):
    rec = {'run_id': '%d-1' % RUN_ID, 'tested_sha': SHA_V2, 'harness_sha256': HARNESS_V2_SHA256,
           'execution': record()['execution'], 'scenario_id': 'all', 'scenario': 'all supported roots: network, api',
           'versions': record()['versions'], 'controls': {k: 'PASS' for k in harvest.CONTROLS},
           'roots': {'network': v2_root(16, OPS), 'api': v2_root(7, TEARDOWN_OPS)},
           'known_gaps': {'tfstate': 'S3 Control host prefix (000000000000.127.0.0.1) not served under strict TLS',
                          'network-full': 'default egress revoke (InvalidPermission.NotFound)'},
           'material_cleanup': 'PASS', 'process_cleanup': 'PASS', 'notes': [], 'failure': None}
    rec.update(changes)
    return rec


def v2_rows(rec=None, api_identity=None, drop=(), network_root_start=True):
    identity = api_identity or {'user_pool': POOL, 'rest_api': REST}
    rows = []
    if network_root_start:
        rows.append({'gate': 'root-start', 'status': 'PASS', 'root': 'network', 'resources': 16})
    rows += [{'gate': 'plan', 'status': 'PASS', 'resources': 16},
             {'gate': 'api-identity-create', 'status': 'PASS', 'vpc_id': 'vpc-0000000000000009c', 'owned': 16},
             {'gate': 'api-identity-updated', 'status': 'PASS', 'vpc_id': 'vpc-0000000000000009c', 'owned': 16},
             {'gate': 'root-result', 'status': 'PASS', 'root': 'network', 'resource_cleanup': 'PASS'},
             {'gate': 'root-start', 'status': 'PASS', 'root': 'api', 'resources': 7},
             {'gate': 'plan', 'status': 'PASS', 'resources': 7},
             dict({'gate': 'api-identity-create', 'status': 'PASS', 'root': 'api', 'owned': 7}, **identity),
             dict({'gate': 'api-identity-updated', 'status': 'PASS', 'root': 'api', 'owned': 7}, **identity),
             {'gate': 'root-result', 'status': 'PASS', 'root': 'api', 'resource_cleanup': 'PASS'},
             {'gate': 'summary-record', 'status': 'PASS', 'record': rec or v2_record()},
             {'gate': 'host-cleanup', 'status': 'PASS'}]
    return [r for r in rows if (r['gate'], r.get('root')) not in drop]


class MultiRootBuild(Harvest):
    """PR #75's consolidated harness: one summary-record with several roots."""

    def build_v2(self, rows):
        text = log(rows).replace(SHA, SHA_V2)
        m = meta(lines=len(text.splitlines()))
        m['run']['head_sha'] = SHA_V2
        return harvest.build(m, text, REPO, '2026-11-20T02:00:00Z')

    def test_current_harness_is_pinned_with_matching_inventories(self):
        pinned = harvest.KNOWN_HARNESSES.get(HARNESS_V2_SHA256)
        self.assertIsNotNone(pinned, 'rehearse.py changed: review it and pin the new version in KNOWN_HARNESSES')
        spec = harvest.step2_v2_spec(HARNESS_V2.decode())
        self.assertEqual(spec['OPERATIONS'], pinned['operations'])
        for name in spec['ALL']:
            root = pinned['scenarios']['all'][name]
            self.assertEqual(harvest.inventory_digest(spec['scenarios'][name]['addresses']), root['inventory_sha256'])
            self.assertEqual(len(spec['scenarios'][name]['addresses']), root['resources'])
            expected = harvest.with_teardown(spec['OPERATIONS']) if spec['scenarios'][name]['teardown'] \
                else spec['OPERATIONS']
            self.assertEqual(expected, root['operations'])

    def test_complete_multi_root_record_is_pass(self):
        entry = self.build_v2(v2_rows())
        self.assertEqual(entry['result']['overall'], 'PASS', entry['evidence_gaps'])
        roots = {r['name']: r for r in entry['roots']}
        self.assertEqual(sorted(roots), ['api', 'network'])
        self.assertEqual(roots['api']['required_operations'], TEARDOWN_OPS)
        self.assertEqual(roots['api']['api_ids'], {'user_pool_id': POOL, 'rest_api_id': REST})
        self.assertEqual(roots['network']['api_ids'], {'vpc_id': 'vpc-0000000000000009c'})
        self.assertEqual(roots['api']['resources'], 7)
        self.assertNotIn('api', [r['name'] for r in entry['out_of_scope_roots']])
        reasons = {r['name']: r['reason'] for r in entry['out_of_scope_roots']}
        self.assertIn('known gap reported by the harness', reasons['tfstate'])

    def assert_insufficient(self, entry, reason):
        self.assertEqual(entry['result']['overall'], 'INSUFFICIENT_EVIDENCE')
        self.assertTrue(any(reason in gap for gap in entry['evidence_gaps']), entry['evidence_gaps'])

    def test_missing_teardown_or_other_operation_is_never_pass(self):
        for op in ('teardown', 'teardown_plan', 'destroy'):
            roots = v2_record()['roots']
            roots['api']['operations'].pop(op)
            with self.subTest(op=op):
                self.assert_insufficient(self.build_v2(v2_rows(v2_record(roots=roots))),
                                         'api: Required operations not recorded: ' + op)

    def test_missing_per_root_api_evidence_is_never_pass(self):
        self.assert_insufficient(self.build_v2(v2_rows(api_identity={'user_pool': POOL})),
                                 'api: Independent API resource ID missing: rest_api_id')
        self.assert_insufficient(self.build_v2(v2_rows(drop=(('api-identity-updated', 'api'),))),
                                 'api: Independent API identity counts missing')
        self.assert_insufficient(self.build_v2(v2_rows(network_root_start=False)),
                                 'network: Independent API resource ID missing: vpc_id')

    def test_missing_root_controls_is_never_pass(self):
        roots = v2_record()['roots']
        roots['network']['controls'].pop('12')
        self.assert_insufficient(self.build_v2(v2_rows(v2_record(roots=roots))), 'network: Per-root controls 9 to 13')

    def test_unpinned_multi_root_harness_is_never_pass(self):
        harvest.KNOWN_HARNESSES.pop(HARNESS_V2_SHA256)
        self.assert_insufficient(self.build_v2(v2_rows()), 'Harness version not pinned')

    def test_measured_root_failures_keep_their_status(self):
        roots = v2_record()['roots']
        roots['api'].update(status='FAIL', failure={'operation': 'destroy', 'label': 'api-delete', 'api': None})
        roots['api']['operations']['destroy'] = 'FAIL'
        entry = self.build_v2(v2_rows(v2_record(roots=roots)))
        self.assertEqual(entry['result']['overall'], 'FAIL')
        self.assertEqual(entry['result']['failure']['stage'], 'api: destroy')
        self.assertEqual({r['name']: r['result'] for r in entry['roots']}, {'network': 'PASS', 'api': 'FAIL'})
        roots = v2_record()['roots']
        roots['api'].update(status='PARTIAL-SKIP', failure={'operation': 'create', 'label': 'x', 'api': 'CreateX'})
        self.assertEqual(self.build_v2(v2_rows(v2_record(roots=roots)))['result']['overall'], 'PARTIAL-SKIP')
        # A root that did not start because of an earlier failure is NOT_TESTED, and the failure keeps its root.
        roots = v2_record()['roots']
        roots['network'].update(status='FAIL', failure={'operation': 'api_create', 'label': 'api-tags:aws_vpc', 'api': None})
        roots['api'].update(status='NOT_TESTED', operations=dict.fromkeys(TEARDOWN_OPS, 'NOT_TESTED'), controls={},
                            resource_cleanup='NOT_TESTED')
        rows = [r for r in v2_rows(v2_record(roots=roots)) if r.get('root') != 'api' and r.get('resources') != 7]
        entry = self.build_v2(rows + [{'gate': 'summary', 'status': 'INCOMPLETE', 'roots': {'network': 'FAIL', 'api': 'NOT_TESTED'}}])
        self.assertEqual((entry['result']['overall'], entry['result']['failure']['stage']), ('FAIL', 'network: api_create'))
        self.assertEqual({r['name']: r['result'] for r in entry['roots']}, {'network': 'FAIL', 'api': 'NOT_TESTED'})

    def test_a_run_that_stopped_in_its_preparation_is_blocked(self):
        stopped = {'operation': 'setup', 'label': 'external-route', 'api': None}
        controls = dict.fromkeys(harvest.CONTROLS, 'NOT_TESTED')
        rows = [{'gate': 'failure', 'status': 'BLOCKED', 'operation': 'isolation', 'label': 'external-route', 'api': None, 'detail': None},
                {'gate': 'summary-record', 'status': 'PASS', 'record': v2_record(roots={}, controls=controls, failure=stopped)},
                {'gate': 'summary', 'status': 'INCOMPLETE', 'roots': {}, 'controls': controls}, {'gate': 'host-cleanup', 'status': 'PASS'}]
        entry = self.build_v2(rows)
        self.assertEqual((entry['result']['overall'], entry['result']['failure']['diagnostic']), ('BLOCKED', 'external-route'))
        self.assertEqual((entry['roots'], entry['cleanup']['resources']), ([], 'NOT_TESTED'))
        self.assertEqual({r['name'] for r in entry['out_of_scope_roots']}, set(harvest.DEV_ROOTS))
        # Without that failure, or after a root started, a record without roots is incomplete.
        for failure, extra in [(None, []), (dict(stopped, operation='create'), []),
                               (stopped, [{'gate': 'root-start', 'status': 'PASS', 'root': 'network'}])]:
            with self.subTest(failure=failure, extra=extra):
                record_row = {'gate': 'summary-record', 'status': 'PASS', 'record': v2_record(roots={}, failure=failure)}
                self.rejects('summary-roots', self.build_v2, [*extra, record_row])

    def test_network_full_is_recorded_as_the_network_root(self):
        full = harvest.step2_v2_spec(HARNESS_V2.decode())['scenarios']['network-full']
        count = len(full['addresses'])
        root = v2_root(count, OPS, status='FAIL', failure={'operation': 'create', 'label': 'command-failed:terraform', 'api': None})
        root['operations'].update(create='FAIL', read='NOT_TESTED')
        drift = {'gate': 'refresh-convergence', 'status': 'PASS', 'root': 'network-full', 'drift': [{'address': 'module.network.aws_eip.nat'}]}
        rows = [{'gate': 'root-start', 'status': 'PASS', 'root': 'network-full', 'resources': count}, drift,
                {'gate': 'summary-record', 'status': 'PASS', 'record': v2_record(
                    scenario_id='network-full', known_gaps={}, roots={'network-full': root})}, {'gate': 'host-cleanup', 'status': 'PASS'}]
        entry = self.build_v2(rows)
        self.assertEqual([(r['name'], r['path'], r['resources']) for r in entry['roots']],
                         [('network', harvest.DEV_ROOTS['network'], count)])
        self.assertNotIn('network', [r['name'] for r in entry['out_of_scope_roots']])
        self.assertEqual(entry['result']['overall'], 'FAIL')
        self.assertTrue(any('second refresh not confirmed' in text for text in entry['observations']))
        # It is not a pinned scenario, so even a complete record supports no PASS.
        done = v2_record(scenario_id='network-full', known_gaps={}, roots={'network-full': v2_root(count, OPS)})
        entry = self.build_v2([rows[0], drift, {'gate': 'summary-record', 'status': 'PASS', 'record': done}, rows[-1]])
        self.assert_insufficient(entry, 'Scenario not pinned for this harness version')
        self.assertTrue(any('second refresh unchanged' in text for text in entry['observations']))

    def test_multi_root_record_mutations(self):
        def roots_with(name, **changes):
            roots = v2_record()['roots']
            roots[name].update(changes)
            return roots
        cases = [
            ('summary-roots-scope', v2_rows(v2_record(roots={'network': v2_root(16, OPS)}))),
            ('summary-roots', v2_rows(v2_record(roots={'prod-network': v2_root(16, OPS)}))),
            ('summary-root-keys', v2_rows(v2_record(roots=roots_with('api', state={'serial': 1})))),
            ('summary-root-resources', v2_rows(v2_record(roots=roots_with('api', resources=6)))),
            ('summary-root-operations', v2_rows(v2_record(roots=roots_with('api', operations={'apply_all': 'PASS'})))),
            ('summary-root-controls', v2_rows(v2_record(roots=roots_with('api', controls={'1': 'PASS'})))),
            ('summary-record-keys', v2_rows(dict(v2_record(), raw_state='x'))),
            ('summary-scenario', v2_rows(v2_record(scenario_id='prod'))),
            ('summary-api-id', v2_rows(api_identity={'user_pool': POOL, 'rest_api': 'bad id'})),
            ('summary-plan-count', [dict(r, resources=8) if r['gate'] == 'plan' and r.get('resources') == 7 else r
                                    for r in v2_rows()]),
            ('root-start-name', [dict(r, root='prod') if r['gate'] == 'root-start' and r['root'] == 'api' else r
                                 for r in v2_rows()]),
        ]
        for label, rows in cases:
            with self.subTest(label=label):
                self.rejects(label, self.build_v2, rows)

    def test_inconsistent_identity_across_phases_is_rejected(self):
        rows = v2_rows()
        for r in rows:
            if r['gate'] == 'api-identity-updated' and r.get('root') == 'api':
                r['rest_api'] = 'z9y8x7w6v5'
        self.rejects('summary-api-id', self.build_v2, rows)

    def test_pass_entry_mutations(self):
        base = self.build_v2(v2_rows())

        def api(e):
            return next(r for r in e['roots'] if r['name'] == 'api')

        def drop_teardown(e):
            api(e)['operations'].pop('teardown')
            api(e)['required_operations'].remove('teardown')

        def shrink_api(e):
            root = api(e)
            root['resource_addresses'].pop()
            root['resources'] -= 1
            root['evidence']['inventory_sha256'] = harvest.inventory_digest(root['resource_addresses'])
            for key in ('plan_resources', 'api_owned_create', 'api_owned_update'):
                root['evidence'][key] = root['resources']

        def drop_api_root(e):
            e['roots'] = [r for r in e['roots'] if r['name'] != 'api']
            e['out_of_scope_roots'].append({'name': 'api', 'status': 'NOT_TESTED', 'reason': 'x'})

        cases = [
            ('pass-root-scope', drop_api_root),
            ('pass-required-operations-mismatch', drop_teardown),
            ('pass-needs-every-operation', lambda e: api(e)['operations'].pop('teardown')),
            ('pass-needs-api-id', lambda e: api(e)['api_ids'].pop('rest_api_id')),
            ('pass-needs-root-controls', lambda e: api(e)['controls'].pop('12')),
            ('pass-needs-root-controls', lambda e: api(e).pop('controls')),
            ('pass-inventory-mismatch', shrink_api),
            ('pass-needs-api-evidence', lambda e: api(e)['evidence'].update(api_owned_update=None)),
            ('root-api-id-format', lambda e: api(e)['api_ids'].update(rest_api_id='bad id')),
            ('root-required-operations', lambda e: api(e).update(required_operations=['teardown', 'teardown'])),
        ]
        for label, mutate in cases:
            with self.subTest(label=label):
                entry = copy.deepcopy(base)
                mutate(entry)
                with self.assertRaises(Invalid) as caught:
                    harvest.validate(entry)
                self.assertEqual(str(caught.exception), label)


class CommittedLedger(unittest.TestCase):
    def setUp(self):
        self.entries = harvest.load_entries(LEDGER)
        self.snapshot = json.loads((LEDGER / 'actions-runs.json').read_text())
        self.passing = next(e for e in self.entries.values() if e['result']['overall'] == 'PASS'
                            and e['workflow']['kind'] == 'step2-rehearsal')
        self.blocked = next(e for e in self.entries.values() if not e['source']['summary_record']
                            and e['result']['basis'] == 'run-metadata' and e['job'] is not None)

    def rejects(self, label, entry, filename=None):
        with self.assertRaises(Invalid) as caught:
            harvest.validate(entry, filename)
        self.assertEqual(str(caught.exception), label)

    def test_committed_ledger_checks_and_reconciles(self):
        entries, problems = harvest.check(LEDGER)
        self.assertGreaterEqual(len(entries), 15)
        for run_id in (44279371023, 44279751946, 44664010985, 43791639228):
            self.assertIn((run_id, 1), entries)
        self.assertEqual(entries[(44279371023, 1)]['result']['overall'], 'BLOCKED')
        self.assertEqual(entries[(44279751946, 1)]['result']['overall'], 'PASS')
        self.assertEqual(entries[(44664010985, 1)]['result']['overall'], 'PASS')

    def test_no_out_of_scope_root_is_pass(self):
        for entry in self.entries.values():
            for root in entry['out_of_scope_roots']:
                self.assertIn(root['status'], ('NOT_TESTED', 'EMULATOR_COMPATIBILITY_BLOCKED'))
            if entry['workflow']['kind'] == 'step2-rehearsal':
                self.assertTrue(all(r['name'] in ('network', 'api', 'tfstate') for r in entry['roots']))

    def test_pass_entry_mutations(self):
        cases = [
            ('pass-needs-all-controls', lambda e: e['controls'].update({'3': 'FAIL'})),
            ('pass-needs-every-operation', lambda e: e['roots'][0]['operations'].update(destroy='NOT_TESTED')),
            ('pass-needs-cleanup', lambda e: e['cleanup'].update(host='NOT_TESTED')),
            ('pass-needs-full-log', lambda e: e['source'].update(log='excerpt')),
            ('pass-needs-summary-record', lambda e: e['source'].update(summary_record=False)),
            ('pass-needs-success', lambda e: (e['run'].update(conclusion='failure'), e['job'].update(conclusion='failure'))),
            ('pass-needs-verified-harness', lambda e: e['tested'].update(harness_verified_against_git=False)),
            ('entry-unknown', lambda e: e.update(raw_log='x')),
            ('entry-missing', lambda e: e.pop('evidence_gaps')),
            ('run-url', lambda e: e['run'].update(url='https://example.org/run')),
            ('job-url', lambda e: e['job'].update(url=e['run']['url'] + '/job/1')),
            ('root-mismatch', lambda e: e['roots'][0].update(path='infra/services/prod/ca-central-1/network')),
            ('out-of-scope-status', lambda e: e['out_of_scope_roots'][0].update(status='PASS')),
            ('roots-not-accounted', lambda e: e['out_of_scope_roots'].pop()),
            ('out-of-scope-root', lambda e: e['out_of_scope_roots'].append(
                {'name': 'network', 'status': 'NOT_TESTED', 'reason': 'x'})),
            ('root-resource-count', lambda e: e['roots'][0]['resource_addresses'].pop()),
            ('tested-sha', lambda e: e['tested'].update(sha='b' * 40)),
            ('harvest-after-run', lambda e: e['harvest'].update(harvested_at='2020-01-01T00:00:00Z')),
            ('job-times', lambda e: e['job'].update(started_at='2020-01-01T00:00:00Z')),
            ('controls-complete', lambda e: e['controls'].pop('14')),
            ('entry-aws-access-key-id', lambda e: e['observations'].append('AKIA' + 'ABCDEFGHIJKLMNOP')),
            ('entry-state-or-plan-form', lambda e: e['observations'].append('"serial": 7')),
            ('entry-real-account-id', lambda e: e['observations'].append('arn:aws:iam::210987654321:root')),
            ('entry-too-large', lambda e: e['observations'].extend(['x' * 390] * 60) or e['untested'].extend(
                ['y' * 390] * 60) or e['residual_risk'].extend(['z' * 390] * 60)),
            ('schema', lambda e: e.update(schema='emulator-run-ledger/0')),
        ]
        for label, mutate in cases:
            with self.subTest(label=label):
                entry = copy.deepcopy(self.passing)
                mutate(entry)
                self.rejects(label, entry)

    def test_pass_evidence_mutations(self):
        def drop_op(e):
            e['roots'][0]['operations'].pop('destroy')

        def drop_op_and_requirement(e):
            drop_op(e)
            e['tested']['required_operations'].remove('destroy')

        def shrink_inventory(e, digest=False, counts=False):
            root = e['roots'][0]
            root['resource_addresses'].pop()
            root['resources'] -= 1
            if digest:
                root['evidence']['inventory_sha256'] = harvest.inventory_digest(root['resource_addresses'])
            if counts:
                for key in ('plan_resources', 'api_owned_create', 'api_owned_update'):
                    root['evidence'][key] = root['resources']

        def swap_address(e):
            root = e['roots'][0]
            root['resource_addresses'][0] = 'module.network.aws_vpc.other'
            root['evidence']['inventory_sha256'] = harvest.inventory_digest(root['resource_addresses'])

        cases = [
            ('pass-needs-every-operation', drop_op),
            ('pass-required-operations-mismatch', drop_op_and_requirement),
            ('pass-needs-api-id', lambda e: e['roots'][0]['api_ids'].pop('vpc_id')),
            ('root-api-id-format', lambda e: e['roots'][0]['api_ids'].update(vpc_id='i-0123')),
            ('root-api-ids-unknown', lambda e: e['roots'][0]['api_ids'].update(subnet_id='subnet-1')),
            ('pass-needs-plan-evidence', lambda e: e['roots'][0]['evidence'].update(plan_resources=None)),
            ('pass-needs-plan-evidence', lambda e: e['roots'][0]['evidence'].update(plan_gate='NOT_TESTED')),
            ('pass-needs-api-evidence', lambda e: e['roots'][0]['evidence'].update(api_owned_update=None)),
            ('pass-needs-api-evidence', lambda e: e['roots'][0]['evidence'].update(api_owned_create=15)),
            ('root-evidence-missing', lambda e: e['roots'][0]['evidence'].pop('plan_gate')),
            ('root-inventory-digest', lambda e: shrink_inventory(e)),
            ('pass-inventory-mismatch', lambda e: shrink_inventory(e, digest=True)),
            ('pass-inventory-mismatch', lambda e: shrink_inventory(e, digest=True, counts=True)),
            ('pass-inventory-mismatch', swap_address),
            ('pass-unknown-harness', lambda e: e['tested'].update(harness_sha256='1' * 64)),
            ('pass-unknown-scenario', lambda e: e['tested'].update(scenario_id='all')),
            ('pass-inventory-mismatch', lambda e: e['tested'].update(scenario_id='full')),
            ('tested-required-operations', lambda e: e['tested'].update(required_operations=['plan', 'plan'])),
        ]
        for label, mutate in cases:
            with self.subTest(label=label):
                entry = copy.deepcopy(self.passing)
                mutate(entry)
                self.rejects(label, entry)

    def test_representative_pass_evidence_mutations(self):
        entry = self.entries[(43791639228, 1)]
        self.assertEqual(entry['result']['overall'], 'PASS')
        for label, mutate in [('pass-needs-every-operation', lambda e: e['roots'][0]['operations'].pop('initial_state_empty')),
                              ('pass-needs-api-id', lambda e: e['roots'][0]['api_ids'].pop('vpc_id')),
                              ('pass-needs-plan-evidence', lambda e: e['roots'][0]['evidence'].update(plan_gate='FAIL')),
                              ('pass-unknown-harness', lambda e: e['tested'].update(
                                  harness_sha256='58a1a15405c945ce23d7e8f04d70df0f38f772bb6e9a32e97c9df34592e4109c')),
                              ('tested-required-operations', lambda e: e['workflow'].update(
                                  file=REHEARSAL, kind='step2-rehearsal') or e['job'].update(name='rehearsal')
                               or e['tested'].update(harness='scripts/emulator-rehearsal/rehearse.py'))]:
            with self.subTest(label=label):
                mutated = copy.deepcopy(entry)
                mutate(mutated)
                self.rejects(label, mutated)

    def test_reconciliation_is_described_as_a_static_snapshot(self):
        index = (LEDGER / 'index.md').read_text()
        self.assertIn('static snapshot', index)
        self.assertIn('It is not a live', index)
        self.assertIn('MATCHES THE SNAPSHOT', index)
        for text in [index, (HERE / 'README.md').read_text(), (REPO / 'docs/step2-emulator-rehearsals.md').read_text()]:
            self.assertNotRegex(text.lower(), r'reconciled (?:against|with) the (?:live|current|latest) (?:github|actions)')

    def test_filename_must_match_run_and_attempt(self):
        self.rejects('filename', copy.deepcopy(self.passing), '1-attempt-1.json')

    def test_blocked_entry_cannot_claim_controls(self):
        entry = copy.deepcopy(self.blocked)
        entry['controls']['6'] = 'PASS'
        self.rejects('no-record-no-controls', entry)
        entry = copy.deepcopy(self.blocked)
        entry['result']['overall'] = 'PASS'
        self.rejects('pass-needs-success', entry)
        entry = copy.deepcopy(self.blocked)
        entry['result']['failure'] = None
        self.rejects('non-pass-needs-failure', entry)

    def test_reconciliation_detects_every_gap(self):
        def run(problems_key, mutate_snapshot=None, mutate_entries=None):
            snapshot, entries = copy.deepcopy(self.snapshot), dict(self.entries)
            if mutate_snapshot:
                mutate_snapshot(snapshot)
            if mutate_entries:
                mutate_entries(entries)
            return harvest.reconcile(snapshot, entries)[problems_key]

        first = sorted(self.entries)[0]
        rehearsal = self.snapshot['workflows'][REHEARSAL]
        rehearsal.sort(key=lambda run_: run_['attempt'])  # the first run has one attempt, whatever the newest run has
        self.assertEqual(run('unregistered', mutate_entries=lambda e: e.pop(first)), ['%d-attempt-%d' % first])
        self.assertEqual(run('not_in_actions', mutate_snapshot=lambda s: s['workflows'][REHEARSAL].pop(0)),
                         ['%d-attempt-1' % rehearsal[0]['id']])
        self.assertEqual(run('missing_attempts', mutate_snapshot=lambda s: s['workflows'][REHEARSAL][0].update(attempt=2)),
                         [])  # attempt 1 exists; attempt 2 is the unregistered latest one
        self.assertEqual(run('unregistered', mutate_snapshot=lambda s: s['workflows'][REHEARSAL][0].update(attempt=2)),
                         ['%d-attempt-2' % rehearsal[0]['id']])
        self.assertEqual(run('mismatched', mutate_snapshot=lambda s: s['workflows'][REHEARSAL][0].update(conclusion='another')),
                         ['%d-attempt-1' % rehearsal[0]['id']])
        self.assertEqual(run('mismatched', mutate_snapshot=lambda s: s['workflows'][REHEARSAL][0].update(head_sha='d' * 40)),
                         ['%d-attempt-1' % rehearsal[0]['id']])
        self.assertEqual(run('incomplete', mutate_snapshot=lambda s: s['workflows'][REHEARSAL].append(
            dict(rehearsal[0], id=1, status='in_progress', conclusion=None))), [1])
        with self.assertRaises(Invalid):
            run('unregistered', mutate_snapshot=lambda s: s['workflows'].update({'.github/workflows/other.yml': []}))

    def test_missing_earlier_attempt_is_reported(self):
        snapshot = copy.deepcopy(self.snapshot)
        entries = dict(self.entries)
        snapshot['workflows'][REHEARSAL].sort(key=lambda run: run['attempt'])
        key = (snapshot['workflows'][REHEARSAL][0]['id'], 1)
        second = copy.deepcopy(entries.pop(key))
        second['run']['attempt'] = 2
        entries[(key[0], 2)] = second
        snapshot['workflows'][REHEARSAL][0]['attempt'] = 2
        self.assertEqual(harvest.reconcile(snapshot, entries)['missing_attempts'], ['%d-attempt-1' % key[0]])

    def test_tampered_index_or_entry_fails_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            for path in LEDGER.iterdir():
                (Path(tmp) / path.name).write_bytes(path.read_bytes())
            index = Path(tmp) / 'index.md'
            index.write_text(index.read_text().replace('**BLOCKED**', '**PASS**', 1))
            with self.assertRaises(Invalid) as caught:
                harvest.check(tmp)
            self.assertEqual(str(caught.exception), 'index-out-of-date')
            target = Path(tmp) / ('%d-attempt-%d.json' % sorted(self.entries)[0])
            target.unlink()
            with self.assertRaises(Invalid) as caught:
                harvest.check(tmp)
            self.assertEqual(str(caught.exception), 'not-reconciled')

    def test_build_cli_is_append_only(self):
        key = sorted(self.entries)[0]
        with tempfile.TemporaryDirectory() as tmp:
            m = Path(tmp) / 'meta.json'
            m.write_text(json.dumps(meta()))
            (Path(tmp) / ('%d-attempt-1.json' % RUN_ID)).write_text('{}')
            original = harvest.git_show
            harvest.git_show = fake_git
            try:
                text = log(step2_rows())
                m.write_text(json.dumps(meta(lines=len(text.splitlines()))))
                (Path(tmp) / 'job.log').write_text(text)
                with contextlib.redirect_stderr(io.StringIO()) as err:
                    code = harvest.main(['build', '--meta', str(m), '--log', str(Path(tmp) / 'job.log'), '--repo',
                                         str(REPO), '--out', tmp, '--harvested-at', '2026-11-20T02:00:00Z'])
            finally:
                harvest.git_show = original
            self.assertEqual(code, 1)
            self.assertIn('entry-exists-append-only', err.getvalue())
        self.assertIn(key, self.entries)

    def test_contracts_workflow_runs_the_ledger_checks(self):
        text = (REPO / '.github/workflows/aws-emulator-contracts.yml').read_text()
        self.assertIn('python3 scripts/emulator-evidence/test_harvest.py', text)
        self.assertIn('python3 scripts/emulator-evidence/harvest.py check docs/evidence/emulator-runs', text)
        self.assertIn('contents: read', text)
        self.assertNotIn('contents: write', text)


class RunList(unittest.TestCase):
    """The run list comes from saved answers of the API, and a pull request can only add to the ledger.

    The committed ledger is the test data: its newest run with one attempt and a job is taken away, and the tools must
    bring it back byte for byte. A later run without a job, or with several attempts, changes nothing in these tests.
    """

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()
        self.after = {path.relative_to(REPO).as_posix(): path.read_bytes() for path in LEDGER.iterdir()}
        self.new = json.loads(self.after[run_list.LIST])
        rows = [(row['created_at'], workflow, row) for workflow, part in self.new['workflows'].items() for row in part if row['attempt'] == 1
                and json.loads(self.after[run_list.LEDGER + '%d-attempt-1.json' % row['id']])['job']]
        _, self.workflow, self.newest = max(rows, key=lambda item: item[0])
        self.old = copy.deepcopy(self.new)
        self.old['workflows'][self.workflow] = [row for row in self.old['workflows'][self.workflow] if row['id'] != self.newest['id']]
        self.old['retrieved_at'] = max(row['created_at'] for part in self.old['workflows'].values() for row in part)
        self.before = {name: data for name, data in self.after.items() if '/%d-attempt-' % self.newest['id'] not in name}
        self.before[run_list.LIST] = run_list.serialize(self.old)
        self.before[run_list.INDEX] = self.index(self.before)

    def index(self, files):
        """index.md as the harvester writes it for these files."""
        entries = {(e['run']['id'], e['run']['attempt']): e for e in
                   (json.loads(data) for name, data in files.items() if '-attempt-' in name)}
        snapshot = json.loads(files[run_list.LIST])
        return harvest.render_index(entries, snapshot, harvest.reconcile(snapshot, entries)).encode()

    def answers(self, document, size=100, mutate=None):
        """Saved pages in the form of the GitHub API, with the personal fields that must not be copied."""
        folder = Path(tempfile.mkdtemp(dir=self.folder))
        for workflow, rows in document['workflows'].items():
            runs = [{**{name: row[name] for name in run_list.COPIED}, 'id': row['id'], 'run_attempt': row['attempt'], 'run_number': row['number'],
                     'path': workflow, 'repository': {'full_name': harvest.REPOSITORY}, 'actor': {'login': 'some-person'},
                     'head_commit': {'author': {'email': 'person@example.invalid'}}} for row in rows]
            for number, start in enumerate(range(0, len(runs), size), 1):
                page = {'total_count': len(runs), 'workflow_runs': runs[start:start + size]}
                if mutate:
                    mutate(workflow, number, page)
                (folder / ('%s.%d.json' % (Path(workflow).name, number))).write_text(json.dumps(page))
        return folder

    def api(self, entry):
        """The answers of the API about the run and the job of an entry, with personal fields that must not be copied."""
        run, job = entry['run'], entry['job']
        person = {'login': harvest.REPOSITORY.split('/')[0], 'email': 'person@example.invalid'}
        return ({**{name: run[name] for name in (*run_list.COPIED, 'id', 'updated_at')}, 'run_attempt': run['attempt'], 'run_number': run['number'],
                 'path': entry['workflow']['file'], 'repository': {'full_name': harvest.REPOSITORY}, 'actor': person, 'triggering_actor': person},
                {**{name: job[name] for name in ('id', 'name', 'conclusion', 'started_at', 'completed_at')}, 'labels': [job['runner_label']],
                 'steps': [dict(step, status='completed') for step in job['steps']], 'run_id': run['id'], 'run_attempt': run['attempt'],
                 'head_sha': run['head_sha'], 'runner_name': 'some-runner'})

    def rejects(self, label, action):
        with self.assertRaises(run_list.Invalid) as caught:
            action()
        self.assertEqual(str(caught.exception), label)

    def test_the_committed_list_is_rebuilt_from_saved_answers(self):
        for size in (100, 5):
            with self.subTest(size=size), mock.patch.object(run_list, 'PAGE', size):
                document = run_list.build(self.answers(self.new, size), self.new['retrieved_at'], self.old)
                self.assertEqual(run_list.serialize(document), self.after[run_list.LIST])
                self.assertNotIn('person', json.dumps(document))
        run_list.matches_entries(document, run_list.harvest.load_entries(LEDGER))

    def test_incomplete_or_foreign_answers_are_refused(self):
        first = self.workflow

        def on_first(action):
            def mutate(workflow, number, page):
                if workflow == first:
                    action(page)
            return mutate
        cases = {
            'page-incomplete': lambda page: page.update(total_count=page['total_count'] + 1),
            'total-differs-between-pages': lambda page: page.update(total_count=str(page['total_count'])),
            'run-of-another-source': lambda page: page['workflow_runs'][0]['repository'].update(full_name='other/repository'),
            'run-twice': lambda page: page['workflow_runs'].__setitem__(1, page['workflow_runs'][0]),
            'run-order': lambda page: page['workflow_runs'].reverse(),
            'run-in-progress': lambda page: page['workflow_runs'][0].update(status='in_progress', conclusion=None),
            'run-numbers': lambda page: page['workflow_runs'][0].update(run_attempt=True),
            'earlier-run-changed': lambda page: page['workflow_runs'][-1].update(conclusion='cancelled'),
            'run-after-the-retrieval': lambda page: page['workflow_runs'][0].update(created_at='2099-01-01T00:00:00Z'),
            'answer-form': lambda page: page['workflow_runs'][0].pop('head_sha'),
        }
        for label, action in cases.items():
            with self.subTest(label):
                pages = self.answers(self.new, mutate=on_first(action))
                self.rejects(label, lambda pages=pages: run_list.build(pages, self.new['retrieved_at'], self.old))
        pages = self.answers(self.new)
        self.rejects('retrieval-not-later', lambda: run_list.build(pages, self.new['retrieved_at'], self.new))
        self.rejects('retrieval-time', lambda: run_list.build(pages, 'today', self.old))
        self.rejects('earlier-run-missing', lambda: run_list.build(self.answers(self.old), '2098-01-01T00:00:00Z', self.new))
        self.rejects('answers-inside-the-repository', lambda: run_list.build(HERE, self.new['retrieved_at'], self.old))
        (pages / (Path(first).name + '.2.json')).write_text('{}')
        self.rejects('page-left-over', lambda: run_list.build(pages, self.new['retrieved_at'], self.old))
        (pages / (Path(first).name + '.1.json')).unlink()
        self.rejects('answer-missing-or-not-json:' + Path(first).name + '.1.json', lambda: run_list.build(pages, self.new['retrieved_at'], self.old))

    def test_only_a_later_attempt_may_bring_another_result(self):
        later = copy.deepcopy(self.new)
        row = later['workflows'][self.workflow][-1]
        later['retrieved_at'] = '2098-01-01T00:00:00Z'
        row.update(attempt=row['attempt'] + 1, conclusion='failure')
        run_list.kept(self.new, later)
        row['head_sha'] = 'd' * 40
        self.rejects('earlier-run-changed', lambda: run_list.kept(self.new, later))

    def test_a_pull_request_only_adds_to_the_ledger(self):
        self.assertEqual(run_list.change(self.before, self.after), [])
        self.assertEqual(run_list.change(self.after, self.after), [])
        entry = next(name for name in self.before if '-attempt-' in name)
        fresh = next(name for name in self.after if name not in self.before)
        document = json.loads(self.after[run_list.LIST])
        rewritten = copy.deepcopy(document)
        rewritten['workflows'][self.workflow][-1]['conclusion'] = 'skipped'
        lost = copy.deepcopy(document)
        lost['workflows'][self.workflow].pop()
        middle = self.after[run_list.INDEX].replace(b'| push |', b'| none |', 1)
        single = {
            entry + ':evidence-is-append-only': [{entry: self.after[entry] + b' '}, {entry: None}],
            'docs/evidence/other/actions-runs.json:evidence-is-append-only': [{'docs/evidence/other/actions-runs.json': b'{}\n'}],
            run_list.LEDGER + 'copy/index.md:evidence-is-append-only': [{run_list.LEDGER + 'copy/index.md': b'x\n'}],
            run_list.INDEX + ':evidence-is-append-only': [{run_list.INDEX: None}],
            run_list.LEDGER + ':earlier-run-changed': [{run_list.LIST: run_list.serialize(rewritten)}],
            run_list.LEDGER + ':earlier-run-missing': [{run_list.LIST: run_list.serialize(lost)}],
            run_list.LEDGER + ':list-not-written-by-the-tool': [{run_list.LIST: json.dumps(document).encode()}],
            run_list.LEDGER + ':index-out-of-date': [{run_list.INDEX: middle}, {run_list.INDEX: self.before[run_list.INDEX]}],
            run_list.LEDGER + ':not-reconciled': [{fresh: None}, {run_list.LIST: self.before[run_list.LIST]}],
        }
        for label, changes in single.items():
            for updates in changes:
                with self.subTest(label, files=sorted(updates)):
                    after = {name: data for name, data in {**self.after, **updates}.items() if data is not None}
                    self.assertEqual(run_list.change(self.before, after), [label])

    def test_the_metadata_of_a_run_is_copied_from_its_answers(self):
        entry = next(e for e in (json.loads(data) for name, data in self.after.items() if '-attempt-' in name) if e['job'])
        run, job, (api_run, api_job) = entry['run'], entry['job'], self.api(entry)
        document = run_list.meta(api_run, {'total_count': 1, 'jobs': [api_job]}, 'one line\n')
        self.assertEqual({name: value for name, value in run.items() if name != 'url'}, document['run'])
        self.assertEqual({name: value for name, value in job.items() if name != 'url'}, document['job'])
        self.assertEqual(document['log'], {'kind': 'full', 'lines': 1})
        self.assertNotIn('person', json.dumps(document))
        stranger = dict(api_run, triggering_actor={'login': 'someone-else'})
        self.assertIs(run_list.meta(stranger, {'total_count': 0, 'jobs': []}, None, 'no-job')['run']['triggering_actor_is_repository_owner'], False)
        for label, jobs in {'jobs-incomplete': {'total_count': 2, 'jobs': [api_job]}, 'job-of-another-run': {'total_count': 1, 'jobs': [dict(api_job, run_id=1)]},
                            'job-runner': {'total_count': 1, 'jobs': [dict(api_job, labels=['self-hosted', 'x'])]}, 'answer-form': {'jobs': []}}.items():
            with self.subTest(label):
                self.rejects(label, lambda jobs=jobs: run_list.meta(api_run, jobs, None))
        self.rejects('log-without-a-job', lambda: run_list.meta(api_run, {'total_count': 0, 'jobs': []}, 'x'))

    def test_a_missing_log_needs_the_reason_that_the_answers_show(self):
        """No job, a job without a step, and a log that GitHub does not return are three different facts."""
        api_run, api_job = self.api(json.loads(self.after[next(name for name in self.after if name not in self.before)]))
        jobs = {'no-job': [], 'no-step': [dict(api_job, steps=[])], 'gone': [api_job]}
        built = {}
        for reason, listed in jobs.items():
            answer = {'total_count': len(listed), 'jobs': listed}
            built[reason] = run_list.entry(api_run, answer, None, reason, None, api_run['updated_at'])
            self.assertEqual(built[reason]['source']['log'], 'unavailable')
            self.assertNotIn('No resource operation ran', json.dumps(built[reason]))
            for other in {None, *jobs} - {reason}:
                with self.subTest(shown=reason, named=other):
                    self.rejects('log-reason-differs-from-the-answers', lambda a=answer, o=other: run_list.meta(api_run, a, None, o))
        self.rejects('log-reason-differs-from-the-answers', lambda: run_list.meta(api_run, {'total_count': 1, 'jobs': [api_job]}, 'one line\n', 'gone'))
        self.assertEqual([built[reason]['result']['failure']['diagnostic'] for reason in ('no-job', 'no-step')], ['NO_JOB_CREATED', 'NO_STEP_EXECUTED'])
        self.assertEqual(built['no-step']['evidence_gaps'], [run_list.WITHOUT_LOG['no-step']])
        self.assertEqual((built['gone']['result']['overall'], built['gone']['evidence_gaps']), ('INSUFFICIENT_EVIDENCE', [run_list.WITHOUT_LOG['gone']]))

    def test_a_registration_adds_exactly_the_named_runs(self):
        """change() accepts every ledger that grew. A registration also names what it adds."""
        fresh = next(name for name in self.after if name not in self.before)
        name = Path(fresh).stem
        run_list.expect(self.before, self.after, [name])
        entry = next(path for path in self.before if '-attempt-' in path)
        other = 'not-exactly-the-named-registration'
        for label, after, names in (
                (other, self.after, [Path(entry).stem]), (other, self.after, [name, '99-attempt-1']), (other, self.before, [name]),
                (other, {**self.after, run_list.LEDGER + '99-attempt-1.json': self.after[fresh]}, [name]),
                (other, {**self.after, entry: self.after[entry] + b' '}, [name]), (other, {**self.after, 'docs/evidence/other/index.md': b'x\n'}, [name]),
                (other, {**self.after, run_list.LIST: self.before[run_list.LIST]}, [name]), ('entry-names', self.after, [name, name]),
                ('entry-names', self.after, ['../' + name]), (run_list.LEDGER + ':index-out-of-date', {**self.after, run_list.INDEX: self.after[run_list.INDEX] + b'x'}, [name])):
            with self.subTest(label, names=names):
                self.rejects(label, lambda a=after, n=names: run_list.expect(self.before, a, n))
        # A second attempt was never approved. Both attempts are registered together, and the decision names both.
        second, listed = json.loads(self.after[fresh]), copy.deepcopy(self.new)
        second['run']['attempt'] = 2
        next(row for row in listed['workflows'][self.workflow] if row['id'] == self.newest['id'])['attempt'] = 2
        both = {**self.after, run_list.LIST: run_list.serialize(listed),
                fresh.replace('-attempt-1', '-attempt-2'): (json.dumps(second, indent=2, sort_keys=True) + '\n').encode()}
        both[run_list.INDEX] = self.index(both)
        run_list.expect(self.before, both, [name, name.replace('-attempt-1', '-attempt-2')])
        self.rejects(other, lambda: run_list.expect(self.before, both, [name]))

    def test_write_index_check_and_verify(self):
        """The registration steps of the README, one after the other, on a copy."""
        ledger = self.folder / 'ledger'
        ledger.mkdir()
        for name, data in {**self.after, run_list.LIST: self.before[run_list.LIST], run_list.INDEX: self.before[run_list.INDEX]}.items():
            (ledger / Path(name).name).write_bytes(data)
        earlier = self.folder / 'earlier.json'
        earlier.write_bytes(self.before[run_list.LIST])
        pages = self.answers(self.new)

        def call(*arguments):
            with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
                code = run_list.main([str(argument) for argument in arguments])
            return code, out.getvalue() + err.getvalue()
        # The entry of the newest run again, this time as if GitHub did not return its log. It is written once and never replaced.
        entry = json.loads(self.after[next(name for name in self.after if name not in self.before)])
        api_run, api_job = self.api(entry)
        for name, answer in {'run': api_run, 'jobs': {'total_count': 1, 'jobs': [api_job]}}.items():
            (self.folder / (name + '.json')).write_text(json.dumps(answer))
        alone = self.folder / 'alone'
        alone.mkdir()
        build = ('entry', '--run', self.folder / 'run.json', '--jobs', self.folder / 'jobs.json', '--without-log', 'gone', '--repo', self.folder,
                 '--harvested-at', entry['harvest']['harvested_at'], '--ledger', alone)
        self.assertEqual(call(*build)[0], 0)
        self.assertEqual([path.name for path in alone.iterdir()], ['%(id)d-attempt-%(attempt)d.json' % entry['run']])
        self.assertEqual(call(*build), (1, 'run list REJECTED: entry-exists\n'))
        code, text = call('write', '--pages', pages, '--retrieved-at', self.new['retrieved_at'], '--ledger', ledger)
        self.assertEqual((code, json.loads(text)['added']), (0, [self.newest['id']]))
        self.assertEqual(harvest.main(['index', str(ledger)]), 0)
        harvest.check(ledger)
        self.assertEqual({path.name: path.read_bytes() for path in ledger.iterdir()}, {Path(name).name: data for name, data in self.after.items()})
        self.assertEqual(call('verify', '--pages', pages, '--earlier', earlier, '--ledger', ledger)[0], 0)
        other = self.answers(self.new, mutate=lambda workflow, number, page: page['workflow_runs'][0].update(head_sha='e' * 40))
        self.assertEqual(call('verify', '--pages', other, '--earlier', earlier, '--ledger', ledger)[0], 1)
        self.assertIn('usage', call('write', '--ledger', ledger)[1])
        self.assertIn('retrieval-not-later', call('write', '--pages', pages, '--retrieved-at', self.new['retrieved_at'], '--ledger', ledger)[1])

    def test_pr_safety_refuses_a_changed_entry(self):
        """The rule is connected to the check that runs for every pull request."""
        import safety_checks
        root = self.folder / 'repository'
        root.mkdir()

        def git(*arguments):
            environment = {'PATH': os.environ.get('PATH', '/usr/bin:/bin'), 'HOME': str(root), 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null',
                           **{'GIT_%s_%s' % (who, what): value for who in ('AUTHOR', 'COMMITTER') for what, value in
                              (('NAME', 'test'), ('EMAIL', 'test@example.invalid'))}}
            return subprocess.run(['git', '-C', str(root), *arguments], env=environment, check=True, capture_output=True, text=True, timeout=60).stdout.strip()

        def commit(files):
            for name, data in files.items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_bytes(data)
            git('add', '-A')
            git('commit', '-q', '-m', 'change')
            return git('rev-parse', 'HEAD')
        git('init', '-q', '--template=', '-b', 'main')
        base = commit(self.before)
        head = commit(self.after)
        self.assertEqual(safety_checks.check_changed(base, head, root)[0], [])
        entry = next(name for name in self.before if name.endswith('-attempt-1.json'))
        changed = commit({entry: self.after[entry].replace(b'"attempt": 1', b'"attempt": 2')})
        self.assertEqual(safety_checks.check_changed(head, changed, root)[0], [entry + ':evidence-is-append-only'])


if __name__ == '__main__':
    unittest.main(verbosity=1)
