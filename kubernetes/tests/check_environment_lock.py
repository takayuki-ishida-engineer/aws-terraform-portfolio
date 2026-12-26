#!/usr/bin/env python3
"""Pre-implementation pass 7 (written, not run): the STG/PROD image lock boundary.

The renderer, the validator and the mirror read a materialized environment lock for
STG/PROD (same digests, repository <project>-<environment>-ecr-<purpose>). These
cases prove that a lock is accepted only for the environment it names, that image
references carry the input's environment, and that the fixture stays DEV.
Offline only: no Helm, network, registry or cloud call.
"""
import copy, json, sys, unittest
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import addon_values
from common import ROOT, image_lock, image_refs, metadata, parse, repository_template
from validate import verify_image_lock
from render import render

DEV_LOCK = parse((ROOT / 'kubernetes' / 'images.lock.json').read_text())
FIXTURE = parse((Path(__file__).resolve().parent / 'fixtures' / 'runtime.json').read_text())


def lock_for(environment):
    lock = copy.deepcopy(DEV_LOCK)
    lock['registry']['repository'] = '${project}-' + environment + '-ecr-${purpose}'
    return lock


def input_for(environment):
    d = copy.deepcopy(FIXTURE)
    for part in ('controller_identity', 'private_ingress'):
        d[part]['scope']['environment'] = environment
    project = d['runtime']['project']
    c = d['controller_identity']
    c['cluster_name'] = project + '-' + environment + '-eks'
    c['role_arn'] = c['role_arn'].rsplit('/', 1)[0] + '/' + project + '-' + environment + '-role-lbc'
    return d


class EnvironmentLock(unittest.TestCase):
    def test_templates(self):
        self.assertEqual(repository_template('stg'), '${project}-stg-ecr-${purpose}')
        with self.assertRaises(ValueError):
            repository_template('qa')

    def test_lock_accepted_only_for_its_environment(self):
        for environment in ('dev', 'stg', 'prod'):
            self.assertEqual(set(image_lock(lock_for(environment), environment=environment)),
                             {'istio-pilot', 'istio-proxy', 'lbc'})
            self.assertEqual(set(verify_image_lock(lock_for(environment), environment=environment)),
                             {'istio-pilot', 'istio-proxy', 'lbc'})
        for lock_env, wanted in (('dev', 'stg'), ('dev', 'prod'), ('stg', 'prod'), ('prod', 'dev'), ('stg', 'dev')):
            with self.subTest(lock=lock_env, wanted=wanted):
                with self.assertRaises(ValueError):
                    image_lock(lock_for(lock_env), environment=wanted)
                with self.assertRaises(ValueError):
                    verify_image_lock(lock_for(lock_env), environment=wanted)

    def test_an_add_on_image_never_enters_the_runtime_lock(self):
        lock = lock_for('dev')
        lock['images'].append(dict(lock['images'][0], purpose='install-cni'))
        for check, reason in ((image_lock, 'image lock entry'), (verify_image_lock, 'exactly the reviewed images')):
            with self.subTest(check.__name__):
                with self.assertRaisesRegex(ValueError, reason):
                    check(lock)
                with self.assertRaisesRegex(ValueError, reason):
                    check(lock_for('dev'), addons=True)  # and no runtime image enters the add-on lock
        with self.assertRaisesRegex(ValueError, 'image lock entry'):
            addon_values.fill('cert-manager', 'dev', 'acme', '000000000000', lock=lock_for('dev'))

    def test_digests_are_unchanged_between_environments(self):
        dev = image_lock(DEV_LOCK)
        stg = image_lock(lock_for('stg'), environment='stg')
        self.assertEqual({k: v['digest'] for k, v in dev.items()}, {k: v['digest'] for k, v in stg.items()})

    def test_references_name_the_input_environment(self):
        for environment in ('stg', 'prod'):
            host, refs = image_refs(input_for(environment), lock_for(environment))
            for purpose, ref in refs.items():
                self.assertIn('-' + environment + '-ecr-' + purpose + '@sha256:', ref)
                self.assertNotIn('-dev-ecr-', ref)
            with self.assertRaises(ValueError):
                image_refs(input_for(environment))  # the reviewed DEV lock is refused

    def test_fixture_stays_dev(self):
        metadata(FIXTURE, True)
        with self.assertRaises(ValueError):
            metadata(input_for('stg'), True)

    def test_fixture_refuses_an_environment_lock(self):
        with self.assertRaises(ValueError):
            render(FIXTURE, 'unused-helm-path', True, 'unused-lock-path')


if __name__ == '__main__':
    unittest.main()
