#!/usr/bin/env python3
"""Render the non-secret Step 2 rehearsal report as a readable job summary.

Reads the container's gate rows plus the host-cleanup row, validates the run
identity and the exact roots, operations and controls of the chosen scenario,
and writes Markdown to $GITHUB_STEP_SUMMARY (stdout as well). Missing or partial
evidence never renders as success: the exit code is 0 only for a complete PASS
with every control, operation and cleanup PASS.
"""
import json
import os
import re
import sys
from pathlib import Path

CONTROLS = {
    '1': 'Verified official tools (SHA-256, publisher GPG, versions)',
    '2': 'Loopback-only HTTPS endpoint',
    '3': 'Emulator-generated credentials; authentication enforced',
    '4': 'Strict TLS verification with the emulator CA',
    '5': 'Telemetry off',
    '6': 'Isolated network namespace (loopback only)',
    '7': 'Real AWS endpoints unreachable (ENETUNREACH)',
    '8': 'Synthetic account 000000000000',
    '9': 'Provider endpoint and account guard',
    '10': 'Disposable root and empty local State',
    '11': 'Plan inspection before every apply',
    '12': 'Exact resource identity',
    '13': 'Independent API checks after create, update and destroy',
    '14': 'Confirmed cleanup (resources, material, process)',
}
OPERATIONS = ['plan', 'create', 'api_create', 'read', 'update_plan', 'update', 'api_update', 'no_op',
              'teardown_plan', 'teardown', 'destroy_plan', 'destroy', 'state_empty', 'api_absence', 'baseline_preserved']
REQUIRED_OPERATIONS = [o for o in OPERATIONS if not o.startswith('teardown')]
# Roots of each dispatch choice. test_rehearse.py compares these with rehearse.py.
SCOPES = {'all': {'network', 'api'}, 'network': {'network'}, 'network-full': {'network-full'},
          'tfstate': {'tfstate'}, 'api': {'api'}}
TEARDOWN_ROOTS = {'api'}
ROOT_CONTROLS = ('9', '10', '11', '12', '13')
IDENTITY = {'repository': 'GITHUB_REPOSITORY', 'workflow_ref': 'GITHUB_WORKFLOW_REF', 'event': 'GITHUB_EVENT_NAME',
            'run_id': 'GITHUB_RUN_ID', 'run_attempt': 'GITHUB_RUN_ATTEMPT'}
SAFE = re.compile(r'^[A-Za-z0-9 _.,;:/@()\-\[\]"=+]{0,300}$')


class Invalid(Exception):
    pass


def text(value):
    value = str(value)
    if not SAFE.match(value):
        raise Invalid('unsafe-text')
    return value.replace('|', '/')


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise Invalid('duplicate-json-key')
    return fields


def load(path):
    rows = []
    for line in Path(path).read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line, object_pairs_hook=unique_fields)
        if not isinstance(row, dict) or not isinstance(row.get('gate'), str) or not isinstance(row.get('status'), str):
            raise Invalid('row-shape')
        rows.append(row)
    return rows


def evaluate(rows, env):
    """Return (record or None, host status, list of problems)."""
    problems = []
    records = [r for r in rows if r['gate'] == 'summary-record']
    record = records[0].get('record') if len(records) == 1 else None
    if len(records) != 1 or not isinstance(record, dict):
        problems.append('summary record missing or duplicated')
        record = None
    host = rows[-1]['status'] if rows and rows[-1]['gate'] == 'host-cleanup' else 'MISSING'
    if host != 'PASS':
        problems.append('host cleanup ' + host)
    if sum(r['gate'] == 'host-cleanup' for r in rows) > 1:
        problems.append('host cleanup duplicated')
    if env.get('EXECUTION_STATUS', 'success') != 'success':
        problems.append('execution step ' + env.get('EXECUTION_STATUS', ''))
    if env.get('GITHUB_ACTIONS') == 'true' and env.get('CONSENT_ACCEPTED') != 'true':
        problems.append('run gate not accepted')
    if record is not None:
        execution = record.get('execution') or {}
        scenario = env.get('SCENARIO', 'all')
        if records[0]['status'] != 'PASS':
            problems.append('summary gate failed')
        if (scenario not in SCOPES or record.get('scenario_id') != scenario
                or set(record.get('roots') or {}) != SCOPES[scenario]):
            problems.append('scenario roots mismatch')
        if env.get('GITHUB_ACTIONS') == 'true':
            expected = env.get('GITHUB_RUN_ID', '') + '-' + env.get('GITHUB_RUN_ATTEMPT', '')
            if (execution.get('kind') != 'github-actions' or record.get('run_id') != expected
                    or record.get('tested_sha') != env.get('TARGET_SHA') or env.get('GITHUB_RUN_ATTEMPT') != '1'
                    or env.get('GITHUB_EVENT_NAME') != 'workflow_dispatch'
                    or any(not env.get(name) or execution.get(key) != env[name] for key, name in IDENTITY.items())):
                problems.append('run identity mismatch')
        elif execution.get('kind') != 'local':
            problems.append('execution context mismatch')
        if record.get('controls') != dict.fromkeys(CONTROLS, 'PASS'):
            problems.append('not every control PASS')
        roots = record.get('roots') or {}
        if not roots:
            problems.append('no root rehearsed')
        for name, root in sorted(roots.items()):
            ops = root.get('operations') or {}
            if set(ops) != set(OPERATIONS if name in TEARDOWN_ROOTS else REQUIRED_OPERATIONS):
                problems.append('root ' + name + ' operation set mismatch')
            if root.get('controls') != dict.fromkeys(ROOT_CONTROLS, 'PASS'):
                problems.append('root ' + name + ' controls incomplete')
            if root.get('failure') is not None:
                problems.append('root ' + name + ' failure recorded')
            if root.get('status') != 'PASS':
                problems.append('root ' + name + ' ' + str(root.get('status')))
            if any(ops.get(k) != 'PASS' for k in REQUIRED_OPERATIONS) or any(v != 'PASS' for v in ops.values()):
                problems.append('root ' + name + ' operations not all PASS')
            if root.get('resource_cleanup') != 'PASS':
                problems.append('root ' + name + ' resource cleanup ' + str(root.get('resource_cleanup')))
        for key in ('material_cleanup', 'process_cleanup'):
            if record.get(key) != 'PASS':
                problems.append(key.replace('_', ' ') + ' ' + str(record.get(key)))
        if record.get('failure'):
            problems.append('failure recorded')
    return record, host, problems


def render(record, host, problems, rows, env):
    complete = not problems
    out = ['## AWS Emulator Step 2 rehearsal', '']
    out.append('**Result: ' + ('PASS** (every rehearsed root: all 14 controls, every lifecycle operation and cleanup)' if complete
                               else 'INCOMPLETE** (' + '; '.join(text(problem) for problem in problems) + ')'))
    out.append('')
    if record is None:
        out.append('No summary record was produced; the gate rows below are the only evidence.')
        out += ['', '| Gate | Status |', '| --- | --- |']
        out += ['| ' + text(r['gate']) + ' | ' + text(r['status']) + ' |' for r in rows]
        return '\n'.join(out) + '\n'
    execution = record.get('execution') or {}
    if execution.get('kind') == 'github-actions':
        trigger = {'workflow_dispatch': 'manual dispatch by the Owner'}.get(execution.get('event'), 'unknown trigger')
        executed = ('GitHub Actions run [' + text(execution['run_id']) + ' (attempt ' + text(execution['run_attempt']) + ')](' +
                    text(execution['run_url']) + '), ' + trigger + ', workflow `' + text(execution['workflow_ref']) + '`, ' +
                    text(execution['runner']))
    else:
        executed = 'Local operator run (not a CI run)'
    versions = record.get('versions', {})
    out += ['| Item | Value |', '| --- | --- |',
            '| Executed by | ' + executed + ' |',
            '| Tested SHA | `' + text(record.get('tested_sha')) + '` |',
            '| Scenario | ' + text(record.get('scenario')) + ' |',
            '| Harness | `scripts/emulator-rehearsal/rehearse.py`, SHA-256 `' + text(record.get('harness_sha256')) + '` |',
            '| Versions | Emulator ' + text(versions.get('emulator')) + ', Terraform ' + text(versions.get('terraform')) +
            ', AWS provider ' + text(versions.get('provider')) + ', AWS CLI ' + text(versions.get('awscli')) + ' |',
            '| Billing | ' + ('not applicable (local)' if execution.get('kind') != 'github-actions' else
                              'Owner standing configuration (Owner decision 2026-11-20): public repository on GitHub Free, '
                              'standard runner, $0 Budgets with usage blocking; not API-audited') + ' |',
            '', '### Mandatory controls', '', '| # | Control | Result |', '| --- | --- | --- |']
    out += ['| ' + k + ' | ' + v + ' | ' + text(record.get('controls', {}).get(k, 'MISSING')) + ' |' for k, v in CONTROLS.items()]
    roots = record.get('roots') or {}
    names = list(roots)
    out += ['', '### Roots', '', '| Root | Scenario | Resources | Result | Resource cleanup |', '| --- | --- | --- | --- | --- |']
    out += ['| ' + text(n) + ' | ' + text(roots[n].get('description')) + ' | ' + text(roots[n].get('resources')) + ' | ' +
            text(roots[n].get('status')) + ' | ' + text(roots[n].get('resource_cleanup')) + ' |' for n in names]
    if names:
        out += ['', '### Lifecycle operations', '', '| Operation | ' + ' | '.join(text(n) for n in names) + ' |',
                '| --- |' + ' --- |' * len(names)]
        for op in OPERATIONS:
            cells = [text((roots[n].get('operations') or {}).get(op, 'n/a')) for n in names]
            if any(c != 'n/a' for c in cells):
                out.append('| ' + op + ' | ' + ' | '.join(cells) + ' |')
    gaps = record.get('known_gaps') or {}
    if gaps:
        out += ['', '### Known gaps (not run in `all`; dispatch a single root to see them)', '']
        out += ['- ' + text(n) + ': ' + text(reason) for n, reason in sorted(gaps.items())]
    out += ['', '### Observations', '']
    for row in rows:
        if row['gate'] == 'refresh-convergence' and row.get('drift'):
            # The harness records the operation read as PASS only after the second refresh.
            second = ((roots.get(row.get('root', '')) or {}).get('operations') or {}).get('read') == 'PASS'
            out.append('- Refresh (' + text(row.get('root', '')) + '): reviewed computed-field convergence on ' +
                       text(', '.join(d['address'] for d in row.get('drift', []))) +
                       ('; second refresh unchanged' if second else '; second refresh not confirmed'))
        if row['gate'] == 'sg-default-egress-probe':
            out.append('- Security group probe: provider-form revoke (ports 0) ' + text(row.get('revoke_provider_form_ports_0')) +
                       ', revoke without ports ' + text(row.get('revoke_without_ports')) + '; interface endpoint API probe ' +
                       text((row.get('interface_endpoint') or {}).get('create')))
        if row['gate'] == 'failure':
            out.append('- Failure (' + text(row.get('root', 'setup')) + '): operation ' + text(row.get('operation')) + ', ' + text(row.get('label')) +
                       (', API ' + text(row['api']) if row.get('api') else ''))
    out += ['', '### Cleanup', '', '| Receipt | Result |', '| --- | --- |',
            '| Resources (per root above; Terraform destroy or recovery, verified absent) | ' +
            text('PASS' if roots and all(r.get('resource_cleanup') == 'PASS' for r in roots.values()) else 'NOT PASS') + ' |',
            '| Material (credentials, CA, State, plans, logs on tmpfs) | ' + text(record.get('material_cleanup')) + ' |',
            '| Emulator process | ' + text(record.get('process_cleanup')) + ' |',
            '| Host (container, image, context) | ' + text(host) + ' |',
            '', 'Emulator results are not evidence of real AWS deployment, IAM enforcement, networking, cost or availability.']
    return '\n'.join(out) + '\n'


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    env = dict(os.environ)
    try:
        rows = load(argv[0])
        record, host, problems = evaluate(rows, env)
        markdown = render(record, host, problems, rows, env)
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError, Invalid) as error:
        markdown = '## AWS Emulator Step 2 rehearsal\n\n**Result: BLOCKED** (evidence unreadable: ' + type(error).__name__ + ')\n'
        problems = ['unreadable']
    print(markdown)
    if env.get('GITHUB_STEP_SUMMARY'):
        with open(env['GITHUB_STEP_SUMMARY'], 'a') as summary:
            summary.write(markdown)
    return 0 if not problems else 1


if __name__ == '__main__':
    sys.exit(main())
