"""Offline shared INT-00 contract witnesses. No deployment or writer authority."""
import copy
import hashlib
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CAT = ROOT / 'infra/catalog'
MOD = ROOT / 'infra/modules/context'
PATHS = ('capabilities.json', 'dependencies.json', 'directories.json', 'exclusions.json',
         'external_prerequisites.json', 'interfaces/contracts.json', 'ownership.json',
         'profiles/contracts.json', 'telemetry.json')
EXPECTED = {
    'predicates': '7c6effa6b3c3d74f1e3569b41552a58fe5d99d09273ec75034b66dd6c4b4c239',
    'edges': 'cbe9784b674f16d1c4f324da1f2a57781452c354db0df675e2d66399f9385a3b',
    'profiles': '25c245f535872ee50952a3d008b208a1ca68a0d47cd41ccf02eaec8dd365ba9d',
}
TABLE_SHA = 'c6058eb289a58f146973e77944add6ec070f10734c05bea50c528dc65f583376'
GUARD_FILE = '287a171da97798152d9455feb55a4b48e29429bc6e2e8c7eebccb3009372b6c7'
GUARD_CANON = 'a625814d79ea25bc3f9b9d5fc67af4b4066b3a5dfe4ef86ccdb813eb9bc0b4d4'
F38_SHA = '6cf16fa8d2452e06a14812717e2625e7be33f81f93bf384a2fec523a5ccd64d4'
REGISTRY = 'NEW_PURPOSES_ONLY (legacy 3 repositories stay AES256, OD-R03)'
RESTRICTION = 'NEW_PURPOSES_ONLY_NO_LEGACY_AES256_CONVERSION'
SCOPE_FIELDS = {'project', 'environment', 'partition', 'account_id', 'region'}
T, F, B = 'TRUE', 'FALSE', 'BLOCKED'
# This file is fixed after Writer epoch 2. A later reviewed W2 change may add only this interface.
LATER_INTERFACES = {'vault-ref-prod-nolock-v2': 'CANDIDATE_PROD_E062_OFFLINE_ONLY'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate_json_key')
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=False).encode()).hexdigest()



# INT-00 Q2 source witnesses: the expected paths are not discovered from the worktree.
Q2_FAMILIES = {'alerts.d': 'main-fu-alerts-v1',
               'feature_flags.d': 'main-fu-feature-flags-v1',
               'routes.d': 'main-fu-routes-v1', 'schedulers.d': 'main-fu-schedulers-v1'}
Q2_FUS = tuple(f'{prefix}{i}' for prefix, n in (('A', 6), ('C', 6), ('O', 7), ('S', 8))
               for i in range(1, n + 1))
Q2_FRAGMENTS = frozenset(f'{family}/{fu}.json' for family in Q2_FAMILIES for fu in Q2_FUS)
Q2_FRAGMENT_COORDINATE_DIGEST = '6285ab33d2ab3897cbf02136f3e7d7476819587608d06f0d89003ea2ed0b0e0a'
# Immutable earlier inline object: provenance does not come from current outputs.tf.
Q2_V1_SOURCE = b'output "network" {\n  description = "Candidate minimal network interface; not automatically published and not proof of actual account authorization. No state/secret exposure."\n  value = {\n    interface_version                 = module.network.interface_version\n    scope                             = { environment = local.environment, region = local.region, partition = "aws", account_id = var.aws_account_id }\n    vpc_id                            = module.network.vpc_id\n    vpc_cidr                          = module.network.vpc_cidr\n    private_subnet_ids                = module.network.private_subnet_ids\n    public_subnet_ids                 = module.network.public_subnet_ids\n    subnet_azs                        = module.network.subnet_azs\n    private_route_table_id            = module.network.private_route_table_id\n    private_route_table_ids_by_az     = module.network.private_route_table_ids_by_az\n    private_route_table_ids_by_subnet = module.network.private_route_table_ids_by_subnet\n    public_route_table_id             = module.network.public_route_table_id\n    internet_gateway_id               = module.network.internet_gateway_id\n    nat_gateway_ids_by_az             = module.network.nat_gateway_ids_by_az\n    nat_eips_by_az                    = module.network.nat_eips_by_az\n    endpoint_ids                      = module.network.endpoint_ids\n    routing_mode                      = module.network.routing_mode\n  }\n}\n'
Q2_CURRENT_PREFIX = b'output "network" {\n  description = "Candidate minimal network interface; not automatically published and not proof of actual account authorization. No state/secret exposure."\n  value       = local.network_v1\n}\n\nlocals {\n  network_v1 = {\n'
Q2_CURRENT_SUFFIX = b'  }\n}\n\noutput "network_v2" {\n  description = "Additive projection from the same VPC resources. Availability Zone IDs come from the provider."\n  value = merge(local.network_v1, {\n    interface_version = 2\n    scope             = module.context.scope\n    subnet_az_ids     = module.network.subnet_az_ids\n  })\n}\n'


def q2_blob(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


# A witness is outside the catalog. The offline gate separately fixes the
# approved stage and Tree. Missing, orphaned or out-of-order inputs fail.
CATALOG_STAGES = (
    (16, 'infra/modules/api_edge_distribution/tests/api_edge_distribution_mock.tftest.hcl',
     ('network-flows.json',)),
    (18, 'infra/modules/audit_log_delivery/tests/audit_log_delivery_mock.tftest.hcl',
     ('managed-agents.json', 'threat-names.json')),
    (19, 'infra/modules/approved_operations/tests/approved_operations_mock.tftest.hcl',
     ('operations-policy.json', 'runbooks.json')),
    (21, 'infra/modules/argocd_delivery/tests/argocd_delivery_mock.tftest.hcl',
     ('app-connections.json', 'cluster-access.json', 'cluster-profiles.json')),
    (22, 'infra/modules/application_messaging/tests/application_messaging_mock.tftest.hcl',
     ('data-contracts.json',)),
    (23, 'infra/modules/capacity_schedule/tests/capacity_schedule_mock.tftest.hcl',
     ('alarm-catalog.json', 'event-routes.json', 'excluded-services.json', 'log-queries.json', 'patch-sources.json', 'signal-owners.json')),
    (24, 'infra/modules/address_plan/tests/address_plan_mock.tftest.hcl',
     ('account-limits.json', 'address-budget.json', 'encryption.json', 'reuse.json')),
)


def q2_stage_paths(stages):
    ordered = [stage for stage, _, _ in CATALOG_STAGES]
    require(stages == ordered[:len(stages)], 'q2_stage_order')
    return {item for _, _, batch in CATALOG_STAGES[:len(stages)] for item in batch}


def q2_stage_witnesses(root):
    manifest = root / 'tests/prod-source-tests.json'
    require(not manifest.parent.is_symlink() and not manifest.is_symlink(), 'q2_stage_link')
    rows = {}
    if manifest.exists():
        q2_regular(root, manifest)
        register = q2_strict_json(manifest.read_bytes())
        require(type(register) is dict and register.get('schema') == 'prod-source-tests-v1'
                and type(register.get('tests')) is dict, 'q2_stage_register')
        rows = register['tests']
    stages = []
    for stage, relative, _ in CATALOG_STAGES:
        path = root / relative
        require(not any(p.is_symlink() for p in (path, *path.parents) if p.is_relative_to(root)),
                'q2_stage_link')
        require(path.exists() == (relative in rows), 'q2_stage_pair')
        if relative in rows:
            q2_regular(root, path)
            row = rows[relative]
            require(type(row) is dict and type(row.get('sha256')) is str
                    and row['sha256'] == hashlib.sha256(path.read_bytes()).hexdigest(), 'q2_stage_bytes')
            stages.append(stage)
    return stages


def q2_expected_catalog(paths, stages):
    actual = list(paths)
    extra = q2_stage_paths(stages)
    expected = set(PATHS) | Q2_FRAGMENTS | extra
    require(len(expected) == 117 + len(extra), 'q2_stage_collision')
    require(len(set(PATHS)) == 9 and len(Q2_FRAGMENTS) == 108
            and not set(PATHS).intersection(Q2_FRAGMENTS), 'q2_expected_catalog')
    require(len(actual) == len(set(actual)) and set(actual) == expected, 'q2_catalog_membership')


def q2_regular(root, path):
    import stat
    require(stat.S_ISDIR(root.lstat().st_mode), 'q2_root_type')
    rel = path.relative_to(root)
    for parent in rel.parents:
        require(stat.S_ISDIR((root / parent).lstat().st_mode), 'q2_directory_type')
    mode = path.lstat().st_mode
    require(stat.S_ISREG(mode) and not (mode & 0o111), 'q2_regular_file')


def q2_strict_json(raw):
    def reject_constant(_):
        raise ValueError('q2_non_json_constant')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique, parse_constant=reject_constant)


def q2_catalog(root):
    entries = []
    def walk(directory):
        for p in directory.iterdir():
            require(not p.is_symlink(), 'q2_catalog_symlink')
            if p.is_dir():
                require(not p.name.lower().endswith('.json'), 'q2_directory_as_json')
                walk(p)
            elif p.name.lower().endswith('.json'):
                q2_regular(root, p)
                entries.append(p.relative_to(root).as_posix())
    require(not root.is_symlink() and root.is_dir(), 'q2_root_type')
    walk(root)
    q2_expected_catalog(entries, q2_stage_witnesses(ROOT))
    fingerprints = []
    for rel in sorted(entries):
        raw = (root / rel).read_bytes()
        doc = q2_strict_json(raw)
        require(type(doc) is dict, 'q2_catalog_object')
        if rel in Q2_FRAGMENTS:
            family, name = rel.split('/')
            require(doc.get('schema') == Q2_FAMILIES[family] and doc.get('fu') == name[:-5]
                    and doc.get('status') == 'DRAFT_UNREGISTERED'
                    and doc.get('authorizes_execution') is False, 'q2_fragment_identity')
            fingerprints.append(rel + '\t' + q2_blob(raw) + '\n')
    require(hashlib.sha256(''.join(fingerprints).encode()).hexdigest()
            == Q2_FRAGMENT_COORDINATE_DIGEST, 'q2_fragment_generation')


def q2_network_bytes(raw):
    # Match the complete generation, including its public-output boundary; not a runtime assertion.
    historical = Q2_V1_SOURCE
    require(q2_blob(historical) == '01dc292e8c848d6b81a18b57f515191ba4d97be4',
            'q2_historical_network_blob')
    projection = historical.splitlines(keepends=True)[3:-2]
    require(len(projection) == 16, 'q2_v1_projection')
    require(raw == Q2_CURRENT_PREFIX + b''.join(projection) + Q2_CURRENT_SUFFIX,
            'q2_network_projection')
    require(q2_blob(raw) == '16bfb933fbf10c15e2563c11842b314a32622d4f', 'q2_network_generation')


def profile_schema_valid(value, schema):
    """Strict subset used by the fixed profile-v2 schema (no external validators)."""
    if 'const' in schema and (type(value) is not type(schema['const']) or value != schema['const']):
        return False
    if 'enum' in schema and not any(type(value) is type(v) and value == v for v in schema['enum']):
        return False
    if 'type' in schema:
        types = schema['type'] if isinstance(schema['type'], list) else [schema['type']]
        checks = {'string': str, 'boolean': bool, 'object': dict, 'array': list}
        require(all(k in checks for k in types), 'unsupported_profile_schema_type')
        if not any(type(value) is checks[k] for k in types):
            return False
    if 'pattern' in schema and (type(value) is not str or re.search(schema['pattern'], value) is None):
        return False
    if 'not' in schema and profile_schema_valid(value, schema['not']):
        return False
    if isinstance(value, dict):
        if not set(schema.get('required', ())) <= value.keys():
            return False
        props = schema.get('properties', {})
        extra = schema.get('additionalProperties', True)
        for key, item in value.items():
            if 'propertyNames' in schema and not profile_schema_valid(key, schema['propertyNames']):
                return False
            rule = props.get(key, extra)
            if rule is False or isinstance(rule, dict) and not profile_schema_valid(item, rule):
                return False
    if isinstance(value, list):
        if schema.get('uniqueItems') and len({digest(item) for item in value}) != len(value):
            return False
        if 'items' in schema and not all(profile_schema_valid(item, schema['items']) for item in value):
            return False
    return True


def scope_valid(scope, schema, regions, reserved):
    if not isinstance(scope, dict) or set(scope) != SCOPE_FIELDS:
        return False
    if not all(type(v) is str for v in scope.values()):
        return False
    props = schema['properties']
    return (re.fullmatch(props['project']['pattern'], scope['project']) is not None
            and not any(t in scope['project'] for t in reserved)
            and scope['environment'] in props['environment']['enum']
            and scope['partition'] == props['partition']['const']
            and re.fullmatch(props['account_id']['pattern'], scope['account_id']) is not None
            and re.fullmatch(props['region']['pattern'], scope['region']) is not None
            and scope['region'] in regions)


def phases(profile, roots):
    selected = profile['roots_selected']
    require(isinstance(selected, list) and len(set(selected)) == len(selected)
            and set(selected) <= roots.keys(), 'invalid_root_selection')
    return {f'{r}:{p}' for r in selected for p in roots[r]['phases']}


def atoms(expr):
    require(isinstance(expr, dict) and len(expr) == 1, 'invalid_expression')
    if 'all' in expr:
        require(isinstance(expr['all'], list) and bool(expr['all']), 'invalid_all')
        return [a for child in expr['all'] for a in atoms(child)]
    return [expr]


def selection(expr, profile, roots, caps, routes, *, execution=False):
    require(isinstance(expr, dict) and len(expr) == 1, 'invalid_expression')
    op, arg = next(iter(expr.items()))
    if op == 'all':
        require(isinstance(arg, list) and bool(arg), 'invalid_all')
        values = [selection(x, profile, roots, caps, routes, execution=execution) for x in arg]
        return F if F in values else B if B in values else T
    if op == 'sel':
        require(arg in roots, 'unknown_root')
        return T if arg in profile['roots_selected'] else F
    if op == 'cap':
        require(arg in caps['capability_groups'] and arg != 'rule', 'unknown_capability')
        value = profile['capabilities'].get(arg)
        return T if value is True else F if value is False else B
    if op == 'eq':
        require(isinstance(arg, list) and len(arg) == 2 and isinstance(arg[0], str)
                and ':' in arg[0], 'invalid_eq')
        kind, key = arg[0].split(':', 1)
        fields = {'flag': 'flags', 'identity_source': 'identity_sources', 'backend_mode': 'backend_modes'}
        require(kind in fields, 'unknown_eq_category')
        if kind == 'flag':
            require(key in caps['flags'], 'unknown_flag')
        else:
            require(key in roots, 'unknown_root')
        values = profile[fields[kind]]
        if key not in values or values[key] in ('OWNER_DECISION_PENDING', 'OPEN', 'BLOCKED'):
            return B
        value = values[key]
        return T if type(value) is type(arg[1]) and value == arg[1] else F
    if op == 'route':
        require(arg in routes, 'unknown_route')
        return T if profile['profile_id'] in routes[arg] else F
    if op == 'approved':
        return B  # No trusted approval adapter supplied by a catalog fixture.
    if op == 'key_consumer':
        require(arg in caps['key_consumers'] and arg != '$comment', 'unknown_key_consumer')
        return T if not execution and arg == 'registry' and caps['key_consumers'][arg] == REGISTRY else B
    raise ValueError('unknown_predicate_operator')


def predicate_rows(profile, roots, caps, routes, predicates):
    rows = []
    for name, row in predicates.items():
        value = selection(row['expr'], profile, roots, caps, routes)
        members = atoms(row['expr'])
        reasons, restrictions = [], []
        if value == F:
            reasons = ['INACTIVE_SOURCE_CONDITION']
        elif value == B:
            require(any('key_consumer' in a and caps['key_consumers'][a['key_consumer']] == 'OPEN'
                        for a in members), 'unclassified_blocked_reason')
            reasons = ['OPEN_KEY_CONSUMER']
        elif {'key_consumer': 'registry'} in members:
            require(caps['key_consumers']['registry'] == REGISTRY, 'registry_restriction')
            restrictions = [RESTRICTION]
        rows.append({'profile_id': profile['profile_id'], 'predicate_id': name,
                     'expected': value, 'reasons': reasons, 'restrictions': restrictions,
                     'gates': row['gates']})
    return rows


def edges_for(profile, roots, edges, predicates):
    selected = phases(profile, roots)
    rows = []
    for edge in edges:
        value = predicates[edge['required_when']] if edge['required_when'] else T
        result = ('INACTIVE' if edge['consumer'] not in selected or value == F
                  else 'BLOCKED_PREDICATE' if value == B
                  else 'BLOCKED_MISSING_PRODUCER' if edge['producer'] not in selected
                  else 'REQUIRED_SELECTED')
        rows.append({'profile_id': profile['profile_id'], 'edge_id': edge['edge_id'],
                     'expected': result, 'predicate_expected': value})
    return rows


def acyclic(nodes, edges):
    successors = {n: set() for n in nodes}
    for a, b in edges:
        require(a in successors and b in successors, 'unknown_phase')
        successors[a].add(b)
    visiting, visited = set(), set()

    def visit(n):
        require(n not in visiting, 'dependency_cycle')
        if n not in visited:
            visiting.add(n)
            for child in successors[n]:
                visit(child)
            visiting.remove(n)
            visited.add(n)
    for node in successors:
        visit(node)


def earlier_interfaces(rows):
    """Return the 33 original rows. Reject an unknown, repeated or differently classified addition."""
    names = [row['interface_id'] for row in rows]
    require(len(names) == len(set(names)), 'duplicate_interface')
    later = [row for row in rows if row['interface_id'] in LATER_INTERFACES]
    require(all(row['status'] == LATER_INTERFACES[row['interface_id']] and row['version'] == 2 for row in later),
            'later_interface_class')
    earlier = [row for row in rows if row['interface_id'] not in LATER_INTERFACES]
    require(digest(earlier) == '74d943df587de7b1bb336bcff6bb465e52594fd40979b686fea83df6baef8654', 'unregistered_interface')
    return earlier


def owner_for(path, rules):
    matches = [r for r in rules if (r['match'] == 'EXACT' and r['path'] == path)
               or (r['match'] == 'DIRECTORY' and path.startswith(r['path'] + '/'))]
    require(bool(matches), 'no_writer')
    rank = lambda r: (r['match'] == 'EXACT', len(r['path']))
    most = max(map(rank, matches))
    winners = [r for r in matches if rank(r) == most]
    require(len(winners) == 1, 'ambiguous_writer')
    return winners[0]


class INT00Contracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for rel in PATHS:
            q2_regular(CAT, CAT / rel)
        cls.data = {p: read(CAT / p) for p in PATHS}
        cls.directories = cls.data['directories.json']
        cls.roots = {r['root_id']: r for r in cls.directories['roots']}
        cls.dep = cls.data['dependencies.json']
        cls.caps = cls.data['capabilities.json']
        cls.profile_doc = cls.data['profiles/contracts.json']
        cls.profiles = cls.profile_doc['profiles']
        cls.routes = cls.profile_doc['route_catalog_selection']
        cls.interfaces = cls.data['interfaces/contracts.json']
        cls.regions = set(cls.profile_doc['approved_deployment_regions']) - {'owner'}
        cls.schema = cls.profile_doc['scope_schema']
        cls.reserved = cls.profile_doc['reserved_project_terms']['substrings']
        cls.nodes = {f'{r}:{p}' for r, row in cls.roots.items() for p in row['phases']}

    def evaluate(self, profile):
        rows = predicate_rows(profile, self.roots, self.caps, self.routes, self.dep['predicates'])
        return rows, edges_for(profile, self.roots, self.dep['phase_edges'],
                               {x['predicate_id']: x['expected'] for x in rows})

    def test_catalog_inventory(self):
        q2_catalog(CAT)
        complete = sorted(set(PATHS) | Q2_FRAGMENTS)
        for changed in (complete[1:], complete + ['unknown.json'], complete + complete[:1],
                        [n if n != 'routes.d/A1.json' else 'routes.d/A7.json' for n in complete]):
            with self.assertRaisesRegex(ValueError, 'q2_catalog_membership'):
                q2_expected_catalog(changed, [])
        ordered = [stage for stage, _, _ in CATALOG_STAGES]
        for size in range(len(ordered) + 1):
            stages = ordered[:size]
            additions = sorted(q2_stage_paths(stages))
            approved = complete + additions
            q2_expected_catalog(approved, stages)
            for invalid in (approved[:-1], approved + ['unknown.json'], approved + approved[:1],
                            approved[:-1] + ['unapproved.json']):
                with self.assertRaisesRegex(ValueError, 'q2_catalog_membership'):
                    q2_expected_catalog(invalid, stages)
            if size:
                with self.assertRaisesRegex(ValueError, 'q2_catalog_membership'):
                    q2_expected_catalog(complete + sorted(q2_stage_paths(stages[:-1])), stages)
            if size < len(ordered):
                with self.assertRaisesRegex(ValueError, 'q2_catalog_membership'):
                    q2_expected_catalog(approved + [CATALOG_STAGES[size][2][0]], stages)
        for invalid in (ordered[1:], ordered[:1] * 2, ordered + [999]):
            with self.assertRaisesRegex(ValueError, 'q2_stage_order'):
                q2_stage_paths(invalid)
        for invalid in (b'{"fu":"A1","fu":"A1"}', b'{"x":NaN}', b'{"x":Infinity}', b'{'):
            with self.assertRaises(ValueError):
                q2_strict_json(invalid)
        self.assertTrue(all(x['status'] == 'SOURCE_CONTRACT_ONLY_NO_EXECUTION_AUTHORITY' for x in self.data.values()))
        self.assertEqual((len(self.roots), len(self.nodes), len(self.dep['phase_edges']),
                          len(earlier_interfaces(self.interfaces['interfaces'])), len(self.dep['predicates']),
                          len(self.profiles)),
                         (20, 37, 92, 33, 66, 8))
        self.assertEqual(digest(self.directories['roots']),
                         '10273688a88cb05b371861687ed7a43538a9a50cecaa0aa3e0903d95c0f8b9a6')
        self.assertEqual(len(self.data['external_prerequisites.json']['typed_input_boundaries']), 32)
        self.assertEqual(digest(self.data['external_prerequisites.json']['typed_input_boundaries']),
                         '3e651219a53f2e9544d76b9025a4efacc73b29facff300a98266fabb1497078e')
        self.assertEqual(len(self.data['external_prerequisites.json']['blocker_contracts']), 9)
        self.assertEqual(len(self.data['telemetry.json']['runtime_registry']), 2)
        self.assertIn('infra/modules/s3_secure_bucket', self.data['exclusions.json']['excluded_from_int00'])

    def test_context_scope(self):
        good = self.profiles[0]['scope']
        valid = lambda s: scope_valid(s, self.schema, self.regions, self.reserved)
        self.assertEqual(set(self.schema['required']), SCOPE_FIELDS)
        self.assertFalse(self.schema['additionalProperties'])
        self.assertTrue(valid(good))
        for key, value in [('project', 'aws-demo'), ('project', 'xamazon'), ('project', 'cognito'),
                           ('project', 'X'), ('project', 'x-'), ('project', 'a'*11),
                           ('environment', 'qa'), ('partition', 'aws-cn'), ('account_id', '123'),
                           ('account_id', 123456789012), ('account_id', None)]:
            self.assertFalse(valid({**good, key: value}), (key, value))
        for key in good:
            self.assertFalse(valid({k: v for k, v in good.items() if k != key}))
        self.assertFalse(valid({**good, 'extra': 'not allowed'}))
        self.assertFalse(valid(None))
        for p in self.profiles:
            self.assertTrue(valid(p['scope']))
        # Static boundary check supplements, does not replace, the Terraform native tests.
        text = (MOD / 'variables.tf').read_text()
        for token in ('type        = any', 'nullable    = false', 'keys(var.scope)', 'regexall(', 'try(alltrue('):
            self.assertIn(token, text)

    def test_dependency_cycles(self):
        edges = self.dep['phase_edges']
        acyclic(self.nodes, [(r['producer'], r['consumer']) for r in edges])
        for p in self.profiles:
            _, rows = self.evaluate(p)
            active = {r['edge_id'] for r in rows if r['expected'] == 'REQUIRED_SELECTED'}
            acyclic(phases(p, self.roots), [(r['producer'], r['consumer']) for r in edges if r['edge_id'] in active])
        e = edges[0]
        with self.assertRaisesRegex(ValueError, 'dependency_cycle'):
            acyclic(self.nodes, [(e['producer'], e['consumer']), (e['consumer'], e['producer'])])
        with self.assertRaisesRegex(ValueError, 'unknown_phase'):
            acyclic(self.nodes, [(e['producer'], 'missing:phase')])

    def test_interface_ids(self):
        interfaces = [r['interface_id'] for r in self.interfaces['interfaces']]
        self.assertEqual(len(interfaces), len(set(interfaces)))
        self.assertEqual(set(interfaces), set(self.interfaces['requirements']))
        payloads = self.interfaces['interface_payload_schemas']
        self.assertEqual(set(payloads), set(interfaces) - {'network-v1', 'network-v2'})
        self.assertEqual(digest({k: v for k, v in payloads.items() if k not in LATER_INTERFACES}),
                         '873642981a98051f47fd03bde7dd19b1b77ccebde8ab0bc188293404fcade2b0')
        for name in set(interfaces) & LATER_INTERFACES.keys():
            requirement = self.interfaces['requirements'][name]
            self.assertEqual(requirement['allowed_evidence_classes'], ['OFFLINE'])
            self.assertIs(requirement['requires_approval'], True)
        rows = self.interfaces['interfaces']
        for changed in (rows[1:], rows + [dict(rows[0], interface_id='unknown-ref')],
                        [dict(rows[0], status='APPROVED')] + rows[1:]):
            with self.assertRaisesRegex(ValueError, 'unregistered_interface'):
                earlier_interfaces(changed)
        with self.assertRaisesRegex(ValueError, 'duplicate_interface'):
            earlier_interfaces(rows + rows[:1])
        later = {'interface_id': 'vault-ref-prod-nolock-v2', 'version': 2, 'status': 'LIVE'}
        with self.assertRaisesRegex(ValueError, 'later_interface_class'):
            earlier_interfaces([row for row in rows if row['interface_id'] != later['interface_id']] + [later])
        self.assertIn('payload_sha256', self.interfaces['interface_envelope_v2_schema']['required'])
        edges = self.dep['phase_edges']
        self.assertEqual({r['edge_id'] for r in edges}, {f'E{i:03d}' for i in range(1, 93)})
        self.assertTrue(all(r['interface_id'] in interfaces and r['producer'] in self.nodes
                            and r['consumer'] in self.nodes and (r['required_when'] is None
                            or r['required_when'] in self.dep['predicates']) for r in edges))
        self.assertEqual({r['interface_id'] for r in edges if r['edge_id'] in ('E009','E010')}, {'network-v1'})
        prod = self.dep.get('w1_prod_selection', {'edges': []})['edges']
        prod_ids = [r['edge_id'] for r in prod]
        self.assertEqual(len(prod_ids), len(set(prod_ids)))
        self.assertTrue(all(re.fullmatch(r'E[0-9]{3}', i) and i > 'E092' for i in prod_ids))
        self.assertTrue(all(r['on_missing'] == 'BLOCK' for r in prod))

    def test_legacy_contract(self):
        l = self.directories['legacy_contract']
        self.assertEqual(len({(r['root'], r['address']) for r in l['catalog']}), 101)
        self.assertEqual(digest({k:l[k] for k in ('catalog','providers','backends','historical_moved_blocks','registry_legacy_keys')}),
                         'ee3b754a4f67250e213269e0f0efa609f64e235d8ba9ecb61214f1f875c17ea8')
        path = ROOT / 'infra/services/dev/ca-central-1/network/outputs.tf'
        q2_regular(ROOT, path)
        raw = path.read_bytes()
        q2_network_bytes(raw)
        for altered in (Q2_V1_SOURCE, raw.replace(b'var.aws_account_id', b'var.other_account', 1),
                        raw.replace(b'    vpc_id ', b'    other_id ', 1),
                        raw.replace(b'local.network_v1', b'module.context.scope', 1),
                        raw.replace(b'interface_version = 2', b'interface_version = 1', 1),
                        raw + b'output "other" {}\n'):
            with self.assertRaisesRegex(ValueError, 'q2_network_projection'):
                q2_network_bytes(altered)
        v1 = self.interfaces['network_v1_schema']
        v2 = self.interfaces['network_v2_schema']
        self.assertEqual(digest(v2), '60f91a077497953f0848a512ce3cd04f943b4c4cb9e53d0517fdf85cd680f9a4')
        self.assertEqual(set(v2['required']), set(v1['required']) | {'subnet_az_ids'})
        self.assertEqual(set(v2['properties']), set(v2['required']))
        self.assertFalse(v2['additionalProperties'])
        self.assertEqual(v1['properties']['interface_version'], {'const': 1})
        self.assertEqual(v2['properties']['interface_version'], {'const': 2})
        legacy = {r for r, row in self.roots.items() if row['legacy']}
        self.assertEqual(legacy, set(l['providers']))
        self.assertEqual(legacy, set(l['backends']))
        self.assertTrue(all(x == 'local' for x in l['backends'].values()))
        self.assertEqual(len(l['historical_moved_blocks']), 6)
        self.assertEqual(len(l['future_moved_blocks_not_executed']), 4)
        self.assertEqual(len(l['registry_legacy_keys']), 3)
        self.assertEqual(l['observed_f38']['addresses_sha256'], F38_SHA)
        self.assertEqual([l['observed_f38'][k] for k in ('definitions','active','instances')], [101,97,122])
        self.assertEqual(l['observed_f38']['classification'], 'ACCEPTED_PRIOR_MOCK_PLAN_READBACK_NOT_NEW_EXECUTION')
        schema = self.interfaces['network_v1_schema']
        self.assertEqual(len(schema['required']), 16)
        self.assertEqual(digest(schema), 'ac636e9c038c85e02c81979ac84aa98c3ba9ec3aef51164ea3ec20da02c5f0ef')
        self.assertFalse(schema['additionalProperties'])
        self.assertEqual(set(schema['properties']['scope']['required']), SCOPE_FIELDS - {'project'})
        self.assertEqual(set(self.interfaces['network_v2_schema']['properties']['scope']['required']), SCOPE_FIELDS)

    def test_missing_producer(self):
        blocked = [(p['profile_id'], r['edge_id']) for p in self.profiles for r in self.evaluate(p)[1]
                   if r['expected'] == 'BLOCKED_MISSING_PRODUCER']
        self.assertEqual(blocked, [('minimal', 'E005')])
        p = copy.deepcopy(next(x for x in self.profiles if x['profile_id'] == 'R1'))
        p['roots_selected'].remove('network')
        self.assertTrue(any(r['expected'] == 'BLOCKED_MISSING_PRODUCER' for r in self.evaluate(p)[1]))

    def test_open_consumers_block(self):
        p = next(x for x in self.profiles if x['profile_id'] == 'R2')
        consumers = [k for k, v in self.caps['key_consumers'].items() if v == 'OPEN']
        self.assertEqual(len(consumers), 15)
        self.assertEqual(p['flags']['kms_mode'], 'customer_managed')
        for k in consumers:
            self.assertEqual(selection({'key_consumer': k}, p, self.roots, self.caps, self.routes), B)
        self.assertIn('D-04-EX01', self.data['exclusions.json']['blocked_decisions'])
        self.assertEqual(self.caps['key_consumers']['registry'], REGISTRY)
        for pid in ('R2','R3','R5','R6'):
            profile = next(x for x in self.profiles if x['profile_id'] == pid)
            expr = self.dep['predicates']['cmk_registry_base']['expr']
            self.assertEqual(selection(expr, profile, self.roots, self.caps, self.routes), T)
            self.assertEqual(selection(expr, profile, self.roots, self.caps, self.routes, execution=True), B)
        self.assertEqual(next(r for r in self.dep['phase_edges'] if r['edge_id']=='E023')['evidence_gate_ids'], ['B-05','V-01'])
        with self.assertRaisesRegex(ValueError, 'unknown_predicate_operator'):
            selection({'untrusted': True}, p, self.roots, self.caps, self.routes)

    def test_owner_single_writer(self):
        rules = self.data['ownership.json']['writer_catalog']['rules']
        expected = [
            ('technology-selection', 'PR-C', None, []),
            ('tfstate', 'PR-C', 'LR-TFSTATE', []),
            ('access', 'PR-S', 'S2', []),
            ('backup', 'PR-O', 'O6', []),
            ('cost-guardrails', 'PR-O', None, []),
            ('developer-access', 'PR-O', 'LR-DEV', []),
            ('kms', 'PR-S', 'S1', []),
            ('network', 'PR-C', 'C1', []),
            ('network-protection', 'PR-S', 'S7', []),
            ('security-baseline', 'PR-S', 'S3', ['S4', 'S5', 'S6']),
            ('external-services', 'PR-O', None, []),
            ('vault-config', 'PR-S', None, []),
            ('artifactory', 'PR-C', None, []),
            ('platform', 'PR-C', 'C2', ['C6']),
            ('platform-addons', 'PR-C', 'C2', ['C3']),
            ('registry', 'PR-A', 'A6', []),
            ('api', 'PR-C', 'C4', []),
            ('edge', 'PR-C', 'C4', []),
            ('ec2-service', 'PR-A', 'A5', ['O5']),
            ('serverless-api', 'PR-O', 'LR-SAPI', []),
            ('storage', 'PR-C', None, []),
            ('data-streaming', 'PR-A', 'A1', []),
            ('data-warehouse', 'PR-A', 'A3', ['A2', 'A4']),
            ('database', 'PR-C', 'C5', []),
            ('observability', 'PR-O', 'O1', ['O2']),
            ('ops-automation', 'PR-O', 'O4', ['O3', 'O5', 'O7']),
        ]
        catalog = self.data['ownership.json']['writer_catalog']
        self.assertEqual(len(rules), 645)
        self.assertEqual(digest(catalog), '2fc52569ada3ea9054b5d73db8b281c8ed51e7be57a5f2978f85d960a142e832')
        earlier = rules[:498]
        self.assertEqual(digest(dict(catalog, rules=earlier)), '9a94005ce180924eac4a5483397b54be4f6655aa3a172b92a9f8e1728d024897')
        self.assertEqual(digest(dict(catalog, rules=rules[:464])), '23ed5f131d4e0622975775541e6dd4d3f05ca4e01606de6bbe81d184cee20f0d')
        rows4 = (
            ('DIRECTORY', '.claude', 'GOV', 'main'),
            ('DIRECTORY', 'apps/sample-api', 'PR-C', 'integration'),
            ('DIRECTORY', 'cicd', 'PR-A', 'integration'),
            ('DIRECTORY', 'cicd/appdynamics', 'PR-O', 'integration'),
            ('DIRECTORY', 'cicd/promotion', 'PR-C', 'integration'),
            ('DIRECTORY', 'cicd/readers', 'PR-C', 'integration'),
            ('DIRECTORY', 'cicd/security-lake', 'PR-S', 'integration'),
            ('DIRECTORY', 'cicd/sumologic', 'PR-O', 'integration'),
            ('DIRECTORY', 'docs', 'GOV', 'main'),
            ('DIRECTORY', 'docs/step3/qualification', 'CI-INT', 'main'),
            ('DIRECTORY', 'infra/modules/amp_ingest_identity', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/amp_query_identity', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/api_gateway_rest_private', 'PR-C', 'integration'),
            ('DIRECTORY', 'infra/modules/artifactory_repositories', 'PR-C', 'integration'),
            ('DIRECTORY', 'infra/modules/backup_protection', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/cloudwatch_observability_addon', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/cost_guardrails', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/database_access', 'PR-C', 'integration'),
            ('DIRECTORY', 'infra/modules/datadog_config', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/datadog_integration', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/delivery_pipeline', 'PR-A', 'integration'),
            ('DIRECTORY', 'infra/modules/dynamodb_gateway_endpoint', 'PR-C', 'integration'),
            ('DIRECTORY', 'infra/modules/dynatrace_config', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/dynatrace_integration', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/eck_workload_identity', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/eks_cluster_addons', 'PR-C', 'integration'),
            ('DIRECTORY', 'infra/modules/eks_zonal_node_groups', 'PR-C', 'integration'),
            ('DIRECTORY', 'infra/modules/elastic_security_lake_fleet', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/elastic_stack_config', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/event_integration_adapter', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/grafana_alerting', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/grafana_slo_config', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/instance_schedule_controller', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/jfrog_platform_oidc', 'PR-C', 'integration'),
            ('DIRECTORY', 'infra/modules/karpenter_controller', 'PR-C', 'integration'),
            ('DIRECTORY', 'infra/modules/log_stream_forwarder', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/managed_grafana', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/network_firewall_policy', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/network_firewall_rule_group', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/newrelic_config', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/newrelic_integration', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/newrelic_metric_stream', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/opensearch_serverless_collection', 'PR-A', 'integration'),
            ('DIRECTORY', 'infra/modules/pagerduty_service', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/platform_addon_identities', 'PR-C', 'integration'),
            ('DIRECTORY', 'infra/modules/redshift_serverless_warehouse', 'PR-A', 'integration'),
            ('DIRECTORY', 'infra/modules/route53_dns', 'PR-C', 'integration'),
            ('DIRECTORY', 'infra/modules/s3_purpose_buckets', 'PR-C', 'integration'),
            ('DIRECTORY', 'infra/modules/saas_integration_role', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/security_lake_subscriber', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/solarwinds_observability_config', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/splunk_observability_config', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/splunk_observability_integration', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/splunk_platform_config', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/ssm_automation_runbooks', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/sumologic_config', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/sumologic_integration', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/technology_selection', 'PR-C', 'integration'),
            ('DIRECTORY', 'infra/modules/technology_selection_binding', 'PR-C', 'integration'),
            ('DIRECTORY', 'infra/modules/vault_aws_dependencies', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/vault_platform_config', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/vpc_database_tier', 'PR-C', 'integration'),
            ('DIRECTORY', 'infra/modules/workload_identity', 'PR-C', 'integration'),
            ('DIRECTORY', 'kubernetes/addons/approver-policy', 'PR-S', 'integration'),
            ('DIRECTORY', 'kubernetes/addons/istio-cni', 'RT-01', 'main'),
            ('DIRECTORY', 'kubernetes/addons/secrets-store-csi', 'PR-C', 'integration'),
            ('DIRECTORY', 'kubernetes/apps/data-workloads', 'PR-A', 'integration'),
            ('DIRECTORY', 'kubernetes/apps/sample-api', 'PR-C', 'integration'),
            ('DIRECTORY', 'kubernetes/gitops', 'PR-C', 'integration'),
            ('DIRECTORY', 'kubernetes/gitops/vault', 'PR-S', 'integration'),
            ('DIRECTORY', 'kubernetes/image-manifests', 'RT-01', 'main'),
            ('DIRECTORY', 'kubernetes/platform-bootstrap/security', 'PR-S', 'integration'),
            ('DIRECTORY', 'kubernetes/platform-storage', 'PR-C', 'integration'),
            ('DIRECTORY', 'kubernetes/tests', 'RT-01', 'main'),
            ('DIRECTORY', 'kubernetes/tools', 'RT-01', 'main'),
            ('DIRECTORY', 'infra/modules/api_edge_distribution', 'PR-C', 'integration'),
            ('DIRECTORY', 'infra/modules/dns_firewall_policy', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/network_firewall_deployment', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/vpc_traffic_logs', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/waf_protection', 'PR-C', 'integration'),
            ('DIRECTORY', 'infra/modules/org_security_guardrails', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/account_security_defaults', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/permissions_boundaries', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/iam_audit_access', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/kms_domain_keys', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/audit_log_delivery', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/cloudtrail_data_events', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/guardduty_protection_plans', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/security_event_rules', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/security_lake_collection', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/security_log_signals', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/threat_response', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/protected_functions', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/approved_operations', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/certificate_rotation', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/purpose_certificate_authorities', 'PR-S', 'integration'),
            ('DIRECTORY', 'infra/modules/argocd_delivery', 'PR-C', 'integration'),
            ('DIRECTORY', 'infra/modules/cluster_access_entries', 'PR-C', 'integration'),
            ('DIRECTORY', 'infra/modules/application_messaging', 'PR-A', 'integration'),
            ('DIRECTORY', 'infra/modules/backup_isolation', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/ec2_service_fleet', 'PR-A', 'integration'),
            ('DIRECTORY', 'infra/modules/lake_access', 'PR-A', 'integration'),
            ('DIRECTORY', 'infra/modules/postgres_cluster', 'PR-C', 'integration'),
            ('DIRECTORY', 'infra/modules/capacity_schedule', 'PR-A', 'integration'),
            ('DIRECTORY', 'infra/modules/cluster_alert_route', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/dashboard_sign_in', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/host_patching', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/log_archive_delivery', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/metrics_workspace', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/operations_alarms', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/operations_reports', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/service_canaries', 'PR-O', 'integration'),
            ('DIRECTORY', 'infra/modules/address_plan', 'PR-C', 'integration'),
            ('DIRECTORY', 'data/postgres-bootstrap', 'PR-C', 'integration'),
            ('DIRECTORY', 'data/search-roles', 'PR-A', 'integration'),
            ('DIRECTORY', 'data/security-lake', 'PR-A', 'integration'),
            ('DIRECTORY', 'data/vector-search', 'PR-A', 'integration'),
            ('DIRECTORY', 'kubernetes/platform-bootstrap/admission', 'PR-C', 'integration'),
            ('DIRECTORY', 'ops/log_archive', 'PR-O', 'integration'),
            ('EXACT', 'CLAUDE.md', 'GOV', 'main'),
            ('EXACT', 'infra/services/prod/README.md', 'GOV', 'main'),
            ('EXACT', 'scripts/local-workflow/test_b_close_endpoint_guard.py', 'GUARD-01', 'main'),
            ('EXACT', 'scripts/local-workflow/test_guard_g2_004_adapter.py', 'GUARD-01', 'main'),
            ('EXACT', 'tests/prod-source-tests.json', 'CI-INT', 'main'),
            ('EXACT', 'infra/catalog/address-budget.json', 'INT', 'main'),
            ('EXACT', 'kubernetes/addon-charts.lock.json', 'PR-A', 'integration'),
            ('EXACT', 'kubernetes/addons/contracts.json', 'PR-C', 'integration'),
            ('EXACT', 'infra/catalog/account-limits.json', 'INT', 'main'),
            ('EXACT', 'infra/catalog/alarm-catalog.json', 'INT', 'main'),
            ('EXACT', 'infra/catalog/app-connections.json', 'INT', 'main'),
            ('EXACT', 'infra/catalog/cluster-access.json', 'INT', 'main'),
            ('EXACT', 'infra/catalog/cluster-profiles.json', 'INT', 'main'),
            ('EXACT', 'infra/catalog/data-contracts.json', 'INT', 'main'),
            ('EXACT', 'infra/catalog/encryption.json', 'INT', 'main'),
            ('EXACT', 'infra/catalog/event-routes.json', 'INT', 'main'),
            ('EXACT', 'infra/catalog/excluded-services.json', 'INT', 'main'),
            ('EXACT', 'infra/catalog/log-queries.json', 'INT', 'main'),
            ('EXACT', 'infra/catalog/managed-agents.json', 'INT', 'main'),
            ('EXACT', 'infra/catalog/network-flows.json', 'INT', 'main'),
            ('EXACT', 'infra/catalog/operations-policy.json', 'INT', 'main'),
            ('EXACT', 'infra/catalog/patch-sources.json', 'INT', 'main'),
            ('EXACT', 'infra/catalog/reuse.json', 'INT', 'main'),
            ('EXACT', 'infra/catalog/runbooks.json', 'INT', 'main'),
            ('EXACT', 'infra/catalog/signal-owners.json', 'INT', 'main'),
            ('EXACT', 'infra/catalog/threat-names.json', 'INT', 'main'),
            ('EXACT', 'kubernetes/addon-images.lock.json', 'PR-A', 'integration'),
            ('EXACT', 'kubernetes/image-generations.json', 'PR-A', 'integration'),
        )
        self.assertEqual(len(rows4), len(rules) - 498)
        for i, (match, path, writer, branch) in enumerate(rows4, 498):
            row = dict(allow_delete=False, branch=branch, fu=None, match=match,
                       owner=writer, path=path, status='CANDIDATE', write_mode='EXCLUSIVE')
            self.assertEqual(rules[i], row)
            self.assertIs(rules[i]['allow_delete'], False)
            probe = path if match == 'EXACT' else path + '/__writer_probe__'
            self.assertEqual(owner_for(probe, rules), row)
            with self.assertRaisesRegex(ValueError, 'ambiguous_writer'):
                owner_for(probe, rules + [dict(row)])
            if not any(path.startswith(other + '/') for _, other, _, _ in rows4):
                with self.assertRaisesRegex(ValueError, 'no_writer'):
                    owner_for(path + '.unlisted/__writer_probe__', rules)
        rows3 = (
            ('infra/modules/backup_protection/main.tf', 'PR-O'),
            ('infra/modules/backup_protection/outputs.tf', 'PR-O'),
            ('infra/modules/backup_protection/tests/backup_protection_mock.tftest.hcl', 'PR-O'),
            ('infra/modules/backup_protection/variables.tf', 'PR-O'),
            ('infra/modules/backup_protection/versions.tf', 'PR-O'),
            ('infra/modules/cost_guardrails/main.tf', 'PR-O'),
            ('infra/modules/cost_guardrails/outputs.tf', 'PR-O'),
            ('infra/modules/cost_guardrails/tests/cost_guardrails_mock.tftest.hcl', 'PR-O'),
            ('infra/modules/cost_guardrails/variables.tf', 'PR-O'),
            ('infra/modules/cost_guardrails/versions.tf', 'PR-O'),
            ('infra/modules/dynamodb_gateway_endpoint/main.tf', 'PR-C'),
            ('infra/modules/dynamodb_gateway_endpoint/outputs.tf', 'PR-C'),
            ('infra/modules/dynamodb_gateway_endpoint/tests/dynamodb_gateway_endpoint_mock.tftest.hcl', 'PR-C'),
            ('infra/modules/dynamodb_gateway_endpoint/variables.tf', 'PR-C'),
            ('infra/modules/dynamodb_gateway_endpoint/versions.tf', 'PR-C'),
            ('infra/modules/network_firewall_policy/main.tf', 'PR-S'),
            ('infra/modules/network_firewall_policy/outputs.tf', 'PR-S'),
            ('infra/modules/network_firewall_policy/tests/network_firewall_policy_mock.tftest.hcl', 'PR-S'),
            ('infra/modules/network_firewall_policy/variables.tf', 'PR-S'),
            ('infra/modules/network_firewall_policy/versions.tf', 'PR-S'),
            ('infra/modules/network_firewall_rule_group/main.tf', 'PR-S'),
            ('infra/modules/network_firewall_rule_group/outputs.tf', 'PR-S'),
            ('infra/modules/network_firewall_rule_group/tests/network_firewall_rule_group_mock.tftest.hcl', 'PR-S'),
            ('infra/modules/network_firewall_rule_group/variables.tf', 'PR-S'),
            ('infra/modules/network_firewall_rule_group/versions.tf', 'PR-S'),
            ('infra/modules/security_lake_subscriber/main.tf', 'PR-S'),
            ('infra/modules/security_lake_subscriber/outputs.tf', 'PR-S'),
            ('infra/modules/security_lake_subscriber/variables.tf', 'PR-S'),
            ('infra/modules/security_lake_subscriber/versions.tf', 'PR-S'),
            ('infra/modules/vpc_database_tier/main.tf', 'PR-C'),
            ('infra/modules/vpc_database_tier/outputs.tf', 'PR-C'),
            ('infra/modules/vpc_database_tier/tests/vpc_database_tier_mock.tftest.hcl', 'PR-C'),
            ('infra/modules/vpc_database_tier/variables.tf', 'PR-C'),
            ('infra/modules/vpc_database_tier/versions.tf', 'PR-C'),
        )
        for i, (name, writer) in enumerate(rows3, 464):
            row = dict(allow_delete=False, branch='integration', fu=None, match='EXACT',
                       owner=writer, path=name, status='CANDIDATE', write_mode='EXCLUSIVE')
            self.assertEqual(rules[i], row)
            self.assertIs(rules[i]['allow_delete'], False)
            self.assertEqual(owner_for(name, rules), row)
            with self.assertRaisesRegex(ValueError, 'no_writer'):
                owner_for(name, rules[:464])
            with self.assertRaisesRegex(ValueError, 'no_writer'):
                owner_for(name + '.unlisted', earlier)
            with self.assertRaisesRegex(ValueError, 'ambiguous_writer'):
                owner_for(name, rules + [dict(row)])
        historic = dict(catalog, rules=rules[:457])
        self.assertEqual(digest(historic), 'ca27da3632357f8bb96eed28f57b0511f28a14f8ad874cca72362a938643c2c0')
        paths2 = ('infra/modules/technology_selection/main.tf', 'infra/modules/technology_selection/outputs.tf', 'infra/modules/technology_selection/tests/technology_selection.tftest.hcl', 'infra/modules/technology_selection/variables.tf', 'infra/modules/technology_selection/versions.tf', 'infra/modules/technology_selection_binding/main.tf', 'infra/modules/technology_selection_binding/versions.tf')
        for n, name in enumerate(paths2, 457):
            row = dict(allow_delete=False, branch='integration', fu=None, match='EXACT',
                       owner='PR-C', path=name, status='CANDIDATE', write_mode='EXCLUSIVE')
            self.assertEqual(rules[n], row)
            self.assertIs(rules[n]['allow_delete'], False)
            self.assertEqual(owner_for(name, rules), row)
            with self.assertRaisesRegex(ValueError, 'no_writer'):
                owner_for(name, rules[:457])
            with self.assertRaisesRegex(ValueError, 'no_writer'):
                owner_for(name + '.unlisted', earlier)
            with self.assertRaisesRegex(ValueError, 'ambiguous_writer'):
                owner_for(name, rules + [dict(row)])
        original = dict(catalog, rules=rules[:431])
        self.assertEqual(digest(original),
                         'bf4f61a1072b117e97197b37e9e6780d216c316c73c4c64a24db82d47f2d75e2')
        for i, (root, team, fu, contributors) in enumerate(expected, 431):
            path = 'infra/services/prod/ca-central-1/' + root
            want = dict(path=path, match='DIRECTORY', branch='integration',
                        owner=team, fu=fu, status='CANDIDATE', allow_delete=False,
                        write_mode='EXCLUSIVE', contributing_fus_via_manifest=contributors)
            self.assertEqual(rules[i], want)
            self.assertIs(rules[i]['allow_delete'], False)
            probe = path + '/__writer_probe__.tf'
            self.assertEqual(owner_for(probe, rules), want)
            with self.assertRaisesRegex(ValueError, 'ambiguous_writer'):
                owner_for(probe, rules + [dict(want)])
        self.assertEqual(len({(r['path'],r['match']) for r in rules}), len(rules))
        paths = ['infra/catalog/' + p for p in PATHS] + ['infra/modules/context/' + p for p in
                ('main.tf','variables.tf','outputs.tf','tests/context.tftest.hcl','tests/test_int00_contracts.py')]
        for path in paths:
            r = owner_for(path, rules)
            self.assertEqual((r['owner'], r['branch'], r['write_mode'], r['allow_delete']), ('INT','integration','EXCLUSIVE',False))
        path = 'infra/catalog/directories.json'
        with self.assertRaisesRegex(ValueError, 'ambiguous_writer'):
            owner_for(path, rules + [dict(owner_for(path, rules))])
        with self.assertRaisesRegex(ValueError, 'no_writer'):
            owner_for('not_registered/unknown', rules)
        self.assertIn('CATALOG_DESIGN_ONLY', self.data['ownership.json']['writer_authority'])

    def test_profile_expectation(self):
        binding = self.profile_doc['expectation_binding']
        self.assertEqual(binding['table_sha256'], TABLE_SHA)
        self.assertEqual(binding['canonical_projection_sha256'], EXPECTED)
        predicates, edges, profiles = [], [], []
        schema = self.profile_doc['profile_v2_schema']
        self.assertEqual(digest(schema), 'e6ccbc3a3464892543513ed0da7543eea7f886bd4e11c351407bec646c990221')
        self.assertEqual(len(self.profile_doc['validity_rules']), 17)
        # Bind original design rows separately from the accepted X01 selection
        # projection, which does not contain scope identities or notes.
        metadata = {'investigations_disposition', 'investigations_source',
                    'phases_selected_from_root_rows'}
        original_rows = [{k: v for k, v in p.items() if k not in metadata}
                         for p in self.profiles]
        self.assertEqual(digest(original_rows),
                         '65f055c015857ac501b7de8d75aecaea905313eb83f75d48dd67f31a8a4fd627')
        identities = {p['profile_id']: (p['scope']['project'], p['scope']['account_id'])
                      for p in original_rows}
        self.assertEqual(identities['R4'], ('project-b', '111111111111'))
        self.assertEqual(identities['R5'], ('project-b', '111111111111'))
        self.assertEqual(identities['R6'], ('project-b', '222222222222'))
        mode_count = 0
        for p in self.profiles:
            metadata = {'investigations_disposition','investigations_source','phases_selected_from_root_rows'}
            profile = {k:v for k,v in p.items() if k not in metadata}
            self.assertTrue(profile_schema_valid(profile, schema), p['profile_id'])
            self.assertFalse(profile_schema_valid({**profile, 'unexpected':True}, schema))
            self.assertFalse(profile_schema_valid({**profile,'flags':{**profile['flags'],'unknown':True}}, schema))
            self.assertEqual(set(profile['root_modes']), set(profile['roots_selected']))
            self.assertTrue(all(v=='create' for v in profile['root_modes'].values()))
            mode_count += len(profile['root_modes'])
            pr, er = self.evaluate(p)
            predicates += pr
            edges += er
            flag = p['flags']['observability.investigations']
            disposition = ('FAIL_CLOSED_OD-R6-01' if flag == 'OWNER_DECISION_PENDING'
                           else 'CONDITIONAL' if flag is True else 'DISABLED')
            if flag is True:
                self.assertEqual(self.data['external_prerequisites.json']['region_capabilities']
                                 ['observability.investigations'][p['scope']['region']], 'DOCUMENTED')
            profiles.append({'profile_id':p['profile_id'],'phases_selected':sorted(phases(p,self.roots)),
                             'roots_selected':sorted(p['roots_selected']),'investigations_disposition':disposition})
        self.assertEqual(mode_count, 112)
        for key, rows, count in [('predicates',predicates,528),('edges',edges,736),('profiles',profiles,8)]:
            self.assertEqual(len(rows), count)
            sorted_rows = sorted(rows,key=lambda r:(r['profile_id'],r.get('predicate_id',r.get('edge_id',''))))
            self.assertEqual(digest(sorted_rows), EXPECTED[key], key)
            mutated = copy.deepcopy(sorted_rows)
            mutated[0]['profile_id'] = 'wrong'
            self.assertNotEqual(digest(mutated), EXPECTED[key])

    def test_region_fail_closed(self):
        self.assertEqual(self.regions, {'ca-central-1','us-east-1','us-east-2'})
        good = self.profiles[0]['scope']
        for r in ('eu-west-1','us-west-2','global','ca-central-01','CA-central-1'):
            self.assertFalse(scope_valid({**good,'region':r}, self.schema,self.regions,self.reserved))
        for r in self.regions:
            self.assertTrue(scope_valid({**good,'region':r},self.schema,self.regions,self.reserved))
        self.assertEqual(self.profile_doc['approved_deployment_regions']['us-east-1']['use'], ['R5 fixture only'])
        self.assertEqual(self.profile_doc['approved_deployment_regions']['us-east-2']['use'], ['R6 fixture only'])

    def test_root_catalog_digest(self):
        path = ROOT / 'scripts/local-workflow/root_catalog.json'
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), GUARD_FILE)
        self.assertEqual(digest(read(path)), GUARD_CANON)
        binding = self.directories['legacy_contract']['guard_catalog']
        self.assertEqual((binding['file_sha256'], binding['canonical_sha256']), (GUARD_FILE,GUARD_CANON))
        self.assertEqual(binding['writer'], 'GUARD-01_READ_ONLY')
        g = read(path)
        self.assertEqual(set(self.roots), {r['root_id'] for r in g['roots']})

    def test_state_key_contract(self):
        g = read(ROOT/'scripts/local-workflow/root_catalog.json')
        for row in g['roots']:
            r = self.roots[row['root_id']]
            for field in ('backend_modes','backend_default','s3_key_template','legacy','dev_path'):
                self.assertEqual(r[field], row[field], (row['root_id'],field))
            if row['root_id']=='tfstate':
                self.assertEqual(r['backend_modes'], ['LOCAL'])
                self.assertIsNone(r['s3_key_template'])
            elif 'S3' in row['backend_modes']:
                self.assertEqual(r['s3_key_template'], '{project}/{environment}/{region}/'+row['root_id']+'/terraform.tfstate')


if __name__ == '__main__':
    unittest.main(verbosity=2)
