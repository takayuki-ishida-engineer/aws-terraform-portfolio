"""Shared eligibility rules for the pinned Step 2 rehearsal record."""
import re

REPOSITORY = 'takayuki-ishida-engineer/aws-terraform-portfolio'
SOURCE_PATH = 'scripts/emulator-rehearsal/scenario_criteria.py'
HARNESS_SHA256 = '6c3b18caa2409cbd10128144788f9751bf0dea605fc90ef65b5ce66e0fe6260f'
CONTROLS = tuple(str(i) for i in range(1, 15))
ROOT_CONTROLS = CONTROLS[8:13]
BASE_OPS = ('plan', 'create', 'api_create', 'read', 'update_plan', 'update', 'api_update', 'no_op',
            'destroy_plan', 'destroy', 'state_empty', 'api_absence', 'baseline_preserved')
TEARDOWN_OPS = BASE_OPS[:8] + ('teardown_plan', 'teardown') + BASE_OPS[8:]
ROOTS = {
    'network': (16, BASE_OPS, {'vpc_id': r'vpc-[0-9a-f]{8,17}'}),
    'api': (7, TEARDOWN_OPS, {'user_pool': r'[a-z]{2}(?:-[a-z]+)+-[0-9]_[A-Za-z0-9]{1,55}',
                            'rest_api': r'[A-Za-z0-9]{1,32}'}),
}
SCENARIOS = {'all': ('network', 'api'), 'network': ('network',), 'api': ('api',)}
ROOT_ROWS = ('root-start', 'plan', 'api-identity-create', 'api-identity-updated', 'root-result')
MEASURED_FAILURES = ('BLOCKED', 'FAIL', 'PARTIAL-SKIP')


def json_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('duplicate-evidence-key')
    return obj


def exact_pass(mapping, keys):
    return isinstance(mapping, dict) and mapping == dict.fromkeys(keys, 'PASS')


def eligibility(record, rows, expected_scenario):
    """Return (classification, fixed reasons) for current evidence only.

    Callers bind run identity independently. The reviewed harness checks exact
    plan addresses and resource identities before it emits the counts and IDs.
    """
    if not isinstance(record, dict) or record.get('harness_sha256') != HARNESS_SHA256:
        return 'INSUFFICIENT_EVIDENCE', ['unqualified rehearsal harness']
    scenario = record.get('scenario_id')
    expected = SCENARIOS.get(expected_scenario) if isinstance(expected_scenario, str) else None
    roots = record.get('roots')
    if scenario != expected_scenario or expected is None or not isinstance(roots, dict) or set(roots) != set(expected):
        return 'INSUFFICIENT_EVIDENCE', ['rehearsal scenario or root inventory mismatch']

    problems, failures = [], set()

    def status(value, label):
        if value != 'PASS':
            problems.append(label)
        if value in MEASURED_FAILURES:
            failures.add(value)

    terminal_gates = ['summary-record', 'summary', 'host-cleanup']
    terminal = [r for r in rows if r['gate'] in terminal_gates]
    if [r['gate'] for r in terminal] != terminal_gates or terminal != rows[-3:]:
        problems.append('missing duplicate or misplaced terminal evidence')
    else:
        status(terminal[0]['status'], 'summary record did not pass')
        status(terminal[1]['status'], 'container summary did not pass')
        status(terminal[2]['status'], 'host cleanup did not pass')
        projected_roots = {name: root.get('status') for name, root in roots.items() if isinstance(root, dict)}
        if (terminal[0].get('record') != record or terminal[1].get('roots') != projected_roots
                or terminal[1].get('controls') != record.get('controls')):
            problems.append('terminal summary does not match the record')

    if not exact_pass(record.get('controls'), CONTROLS):
        problems.append('mandatory controls incomplete')
    for key in ('material_cleanup', 'process_cleanup'):
        status(record.get(key), key + ' did not pass')
    if 'failure' not in record or record['failure'] is not None:
        problems.append('missing failure field or recorded failure')
    for row in rows:
        if row['gate'] == 'failure':
            problems.append('failure row recorded')
            status(row['status'], 'failure row did not pass')

    evidence = {name: {} for name in expected}
    root_order = iter(expected)
    active = None
    for row in rows:
        gate = row['gate']
        if gate not in ROOT_ROWS:
            continue
        name = row.get('root')
        if gate == 'root-start':
            if active is not None or name != next(root_order, None):
                problems.append('root start order mismatch')
            active = name
        name = name if name is not None else active
        if not isinstance(name, str) or name not in evidence or active != name:
            problems.append('unattributed root evidence')
            continue
        if gate in evidence[name]:
            problems.append('duplicate root evidence')
        evidence[name][gate] = row
        if gate == 'root-result':
            active = None

    for name in expected:
        root = roots[name]
        size, operations, ids = ROOTS[name]
        if not isinstance(root, dict):
            problems.append(name + ' invalid root evidence')
            continue
        for field in ('status', 'resource_cleanup'):
            status(root.get(field), name + ' ' + field + ' did not pass')
        if 'failure' not in root or root['failure'] is not None:
            problems.append(name + ' missing failure field or recorded failure')
        if root.get('unsupported_apis') != []:
            problems.append(name + ' unsupported or unknown API evidence')
        if type(root.get('resources')) is not int or root['resources'] != size:
            problems.append(name + ' root resource count mismatch')
        if not exact_pass(root.get('controls'), ROOT_CONTROLS):
            problems.append(name + ' per-root controls incomplete')
        if not exact_pass(root.get('operations'), operations):
            problems.append(name + ' lifecycle operations incomplete')
        measured = evidence[name]
        if tuple(measured) != ROOT_ROWS:
            problems.append(name + ' missing or out-of-order lifecycle rows')
        for gate, field in (('root-start', 'resources'), ('plan', 'resources'),
                            ('api-identity-create', 'owned'), ('api-identity-updated', 'owned')):
            row = measured.get(gate, {})
            status(row.get('status'), name + ' ' + gate + ' did not pass')
            if type(row.get(field)) is not int or row[field] != size:
                problems.append(name + ' ' + gate + ' count mismatch')
        result = measured.get('root-result', {})
        status(result.get('status'), name + ' root result did not pass')
        status(result.get('resource_cleanup'), name + ' root cleanup row did not pass')
        created = measured.get('api-identity-create', {})
        updated = measured.get('api-identity-updated', {})
        for field, pattern in ids.items():
            value = created.get(field)
            if not isinstance(value, str) or not re.fullmatch(pattern, value) or updated.get(field) != value:
                problems.append(name + ' independent ' + field + ' missing or inconsistent')

    reasons = list(dict.fromkeys(problems))
    verdict = next((value for value in MEASURED_FAILURES if value in failures),
                   'INSUFFICIENT_EVIDENCE' if reasons else 'PASS')
    return verdict, reasons
