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
        self.assertEqual(set(PATHS), {str(p.relative_to(CAT)) for p in CAT.rglob('*.json')})
        self.assertTrue(all(x['status'] == 'SOURCE_CONTRACT_ONLY_NO_EXECUTION_AUTHORITY' for x in self.data.values()))
        self.assertEqual((len(self.roots), len(self.nodes), len(self.dep['phase_edges']),
                          len(self.interfaces['interfaces']), len(self.dep['predicates']), len(self.profiles)),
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
        self.assertEqual(digest(payloads), '873642981a98051f47fd03bde7dd19b1b77ccebde8ab0bc188293404fcade2b0')
        self.assertIn('payload_sha256', self.interfaces['interface_envelope_v2_schema']['required'])
        edges = self.dep['phase_edges']
        self.assertEqual({r['edge_id'] for r in edges}, {f'E{i:03d}' for i in range(1, 93)})
        self.assertTrue(all(r['interface_id'] in interfaces and r['producer'] in self.nodes
                            and r['consumer'] in self.nodes and (r['required_when'] is None
                            or r['required_when'] in self.dep['predicates']) for r in edges))
        self.assertEqual({r['interface_id'] for r in edges if r['edge_id'] in ('E009','E010')}, {'network-v1'})

    def test_legacy_contract(self):
        l = self.directories['legacy_contract']
        self.assertEqual(len({(r['root'], r['address']) for r in l['catalog']}), 101)
        self.assertEqual(digest({k:l[k] for k in ('catalog','providers','backends','historical_moved_blocks','registry_legacy_keys')}),
                         'ee3b754a4f67250e213269e0f0efa609f64e235d8ba9ecb61214f1f875c17ea8')
        raw = (ROOT/'infra/services/dev/ca-central-1/network/outputs.tf').read_bytes()
        self.assertEqual(hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest(),
                         '01dc292e8c848d6b81a18b57f515191ba4d97be4')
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
        self.assertEqual(len(rules), 457)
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
