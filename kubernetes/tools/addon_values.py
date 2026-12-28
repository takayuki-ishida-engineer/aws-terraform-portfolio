"""Fill add-on Helm values with lock-pinned private ECR image references (pass 10).

Pre-implementation tool, credential-free and offline: it reads kubernetes/addon-images.lock.json
through common.image_lock (the same validation that the platform renderer uses for its own lock) and
substitutes the image placeholders in kubernetes/addons/<addon>/values.yaml:

  ${image_repository:<purpose>}  <account>.dkr.ecr.ca-central-1.amazonaws.com/<project>-<env>-ecr-<purpose>
  ${image_digest:<purpose>}      sha256:<index digest>
  ${image_ref:<purpose>}         <repository>@<digest>
  ${image_tag_digest:<purpose>}  <upstream tag>@<digest> (charts without a digest key)

It fails closed when a placeholder names a purpose the lock does not hold, when
kubernetes/image-generations.json does not approve the image, when an add-on is unknown, or when any
${image_...} placeholder would remain. Add-ons render with HELM_FLAGS (--no-hooks): the
pinned charts' only hooks are cert-manager startupapicheck (disabled) and the
policy-controller leases-cleanup Job, whose image is an unpinned cgr.dev tag.
Nothing here installs, pushes or contacts a registry.
"""
import argparse
import json
import re
import sys

from common import image_lock, names, need, ROOT

ADDONS = {
    'cert-manager': ('cert-manager-controller', 'cert-manager-webhook', 'cert-manager-cainjector', 'cert-manager-acmesolver'),
    'approver-policy': ('approver-policy',),
    'privateca-issuer': ('privateca-issuer',),
    'policy-controller': ('policy-controller',),
    'istio-cni': ('install-cni',),
}
HELM_FLAGS = ('--no-hooks',)
PLACEHOLDER = re.compile(r'\$\{image_(repository|digest|ref|tag_digest):([a-z0-9-]+)\}')
ACCOUNT = re.compile(r'[0-9]{12}')


def references(environment, project, account_id, lock=None, read=None):
    need(environment in ('dev', 'stg', 'prod'), 'environment')
    names(project)  # same project rule as the platform renderer (finding F11)
    need(isinstance(account_id, str) and ACCOUNT.fullmatch(account_id), 'account id')
    host = account_id + '.dkr.ecr.ca-central-1.amazonaws.com'
    refs = {}
    for purpose, item in image_lock(lock, read, environment, addons=True).items():
        repository = host + '/' + project + '-' + environment + '-ecr-' + purpose
        refs[purpose] = {'repository': repository, 'digest': item['digest'],
                         'ref': repository + '@' + item['digest'], 'tag_digest': item['tag'] + '@' + item['digest']}
    return refs


def approved():
    """Digest per approved image. The generation in use decides, so an earlier digest is never rendered."""
    table = json.loads((ROOT / 'kubernetes/image-generations.json').read_text(encoding='utf-8'))['images']
    return {purpose: row['active'] for purpose, row in table.items() if row['approved']}


def fill(addon, environment, project, account_id, lock=None, read=None, text=None, approvals=None):
    need(addon in ADDONS, 'unknown add-on: ' + str(addon))
    approvals = approved() if approvals is None else approvals
    text = (ROOT / 'kubernetes/addons' / addon / 'values.yaml').read_text() if text is None else text
    refs = references(environment, project, account_id, lock, read)
    used = set()

    def substitute(match):
        kind, purpose = match.group(1), match.group(2)
        need(purpose in ADDONS[addon], 'placeholder purpose not owned by ' + addon + ': ' + purpose)
        need(purpose in refs, 'image lock has no entry for ' + purpose + ' (its registration needs a separate approval)')
        need(approvals.get(purpose) == refs[purpose]['digest'], 'image is not approved: ' + purpose)
        used.add(purpose)
        return refs[purpose][kind]

    out = PLACEHOLDER.sub(substitute, text)
    need('${image_' not in out, 'unresolved image placeholder')
    need(used == set(ADDONS[addon]), 'every image of ' + addon + ' is pinned, no other')
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--addon', required=True, choices=sorted(ADDONS))
    parser.add_argument('--environment', required=True, choices=('dev', 'stg', 'prod'))
    parser.add_argument('--project', required=True)
    parser.add_argument('--account-id', required=True)
    parser.add_argument('--lock', help='STG/PROD: kubernetes/addon-images.lock.json with only registry.repository set for that environment')
    args = parser.parse_args(argv)
    lock = None
    if args.lock:
        lock = json.loads(open(args.lock).read())
    sys.stdout.write(fill(args.addon, args.environment, args.project, args.account_id, lock))
    return 0


if __name__ == '__main__':
    sys.exit(main())
