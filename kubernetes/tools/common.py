"""Pinned, credential-free rendering primitives. No deployment or cloud clients."""
import base64,hashlib,json,os,re,subprocess,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
LOCK=json.loads((ROOT/'kubernetes/dependencies.lock.json').read_text())
for lib in ['pyyaml','fastjsonschema']:
 for name,digest in LOCK[lib]['files'].items():
  if hashlib.sha256((ROOT/'kubernetes/vendor'/lib/name).read_bytes()).hexdigest()!=digest:raise ValueError('dependency integrity:'+name)
 sys.path.insert(0,str(ROOT/'kubernetes/vendor'/lib))
import yaml,fastjsonschema

def need(ok,label):
 if not ok:raise ValueError(label)
def unique(items):
 d={}
 for k,v in items:need(k not in d,'duplicate key:'+str(k));d[k]=v
 return d
def parse(text):return json.loads(text,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
class Safe(yaml.SafeLoader):pass
def mapping(loader,node,deep=False):
 loader.flatten_mapping(node);return unique((loader.construct_object(k,deep=deep),loader.construct_object(v,deep=deep)) for k,v in node.value)
Safe.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,mapping)
def docs(text):return [d for d in yaml.load_all(text,Loader=Safe) if d is not None]
def sha(data):return hashlib.sha256(data).hexdigest()
# Same rule as the DEV roots' project variable (finding F11: Kubernetes objects
# the project creates are named <project>-<purpose>; upstream-mandated names stay).
PROJECT=r'[a-z]([a-z0-9-]{0,8}[a-z0-9])?'
def names(project):
 need(isinstance(project,str) and re.fullmatch(PROJECT,project) and not re.search('aws|amazon|cognito',project),'project name')
 return {'revision':project+'-v1','ingress_namespace':project+'-ingress','gateway':project+'-gateway','backend':project+'-backend','target_registration':project+'-target-registration','no_lb_service':project+'-no-lb-service','binding_writer':project+'-binding-writer','app_namespace':project+'-app','app_service_account':project+'-application','peer_authentication':project+'-strict-mtls','authorization_policy':project+'-default-deny','network_policy':project+'-default-deny','ingress_class':project+'-disabled'}
def fill(obj,project):
 # Replace ${project} in reviewed source templates and the expected inventory.
 names(project)
 if isinstance(obj,dict):return {fill(k,project):fill(v,project) for k,v in obj.items()}
 if isinstance(obj,list):return [fill(v,project) for v in obj]
 if isinstance(obj,str):return obj.replace('${project}',project)
 return obj
# Finding F18: runtime images come from the private ECR mirror, pinned by the upstream
# index digest that kubernetes/images.lock.json records and the raw manifest proves.
IMAGE_PURPOSES={'istio-pilot':('docker.io/istio/pilot','istiod'),'istio-proxy':('docker.io/istio/proxyv2','istiod'),'lbc':('public.ecr.aws/eks/aws-load-balancer-controller','controller')}
# Add-on images have a lock of their own, kubernetes/addon-images.lock.json (OD-R08). The
# core lock never changes for them. Only these reviewed purposes, sources and tags are
# accepted there. Tags follow the pinned charts: install-cni is the
# Istio release of the locked istiod chart; the others equal the app versions in
# kubernetes/gitops/pins.preimplementation.json (cert-manager v1.21.3,
# approver-policy v0.29.0, aws-privateca-issuer v1.14.0, policy-controller chart
# 0.10.8 = image v0.13.1). OCI indexes of these upstreams carry top-level annotations
# and BuildKit attestation entries (platform unknown/unknown); both are accepted for
# add-ons only, and an attestation must reference a listed platform manifest.
ADDON_IMAGE_PURPOSES={'install-cni':('docker.io/istio/install-cni',LOCK['charts']['istiod']['app_version']),
 'cert-manager-controller':('quay.io/jetstack/cert-manager-controller','v1.21.3'),'cert-manager-webhook':('quay.io/jetstack/cert-manager-webhook','v1.21.3'),
 'cert-manager-cainjector':('quay.io/jetstack/cert-manager-cainjector','v1.21.3'),'cert-manager-acmesolver':('quay.io/jetstack/cert-manager-acmesolver','v1.21.3'),
 'approver-policy':('quay.io/jetstack/cert-manager-approver-policy','v0.29.0'),'privateca-issuer':('public.ecr.aws/k1n1h4h4/cert-manager-aws-privateca-issuer','v1.14.0'),
 'policy-controller':('ghcr.io/sigstore/policy-controller/policy-controller','v0.13.1')}
ATTESTATION={'vnd.docker.reference.type':'attestation-manifest'}
INDEX_TYPES={'application/vnd.docker.distribution.manifest.list.v2+json','application/vnd.oci.image.index.v1+json'}
CHILD_TYPES={'application/vnd.docker.distribution.manifest.v2+json','application/vnd.oci.image.manifest.v1+json'}
IMAGE_CONFIG='application/vnd.oci.image.config.v1+json'
DIGEST=re.compile(r'sha256:[0-9a-f]{64}')
# Pre-implementation pass 7: STG/PROD render from an environment copy of the image lock
# (same digests, repository <project>-<environment>-ecr-<purpose>). The fixture stays
# DEV, and a lock whose repository names another environment is refused, so an
# environment's bundle can never reference another environment's registry.
ENVIRONMENTS=('dev','stg','prod')
def repository_template(environment):
 need(environment in ENVIRONMENTS,'environment');return '${project}-'+environment+'-ecr-${purpose}'
def load_lock(path=None):
 raw=(ROOT/'kubernetes/images.lock.json').read_bytes() if path is None else Path(path).read_bytes()
 return parse(raw.decode()),sha(raw)
def image_lock(lock=None,read=None,environment='dev',addons=False):
 purposes=ADDON_IMAGE_PURPOSES if addons else IMAGE_PURPOSES
 lock=parse((ROOT/('kubernetes/addon-images.lock.json' if addons else 'kubernetes/images.lock.json')).read_text()) if lock is None else lock
 read=read or (lambda path:(ROOT/path).read_bytes())
 need(set(lock)=={'lock_version','description','registry','required_platform','images'} and lock['lock_version']==1 and lock['required_platform']=='linux/amd64','image lock envelope')
 need(lock['registry']=={'region':'ca-central-1','host':'${account_id}.dkr.ecr.ca-central-1.amazonaws.com','repository':repository_template(environment),'reference':'digest'},'private ECR registry contract')
 images={}
 for item in lock['images']:
  need(isinstance(item,dict) and set(item)=={'purpose','source','tag','manifest_file','digest','media_type','kind','platforms','observed'} and item['purpose'] in purposes and item['purpose'] not in images,'image lock entry')
  addon=addons
  if addon:source,version=ADDON_IMAGE_PURPOSES[item['purpose']]
  else:source,chart=IMAGE_PURPOSES[item['purpose']];version=LOCK['charts'][chart]['app_version']
  need(item['source']==source and item['tag']==version and item['manifest_file']=='kubernetes/image-manifests/'+item['purpose']+'.index.json','reviewed source and chart-pinned tag')
  need(item['kind']=='index' and item['media_type'] in INDEX_TYPES and DIGEST.fullmatch(item['digest']),'multi-platform index pinned by digest; single-platform manifests are refused')
  raw=read(item['manifest_file']);need(sha(raw)==item['digest'][7:],'raw manifest SHA-256 equals the pinned digest')
  m=parse(raw.decode());need((set(m)-({'annotations'} if addon else set()))=={'schemaVersion','mediaType','manifests'} and m['schemaVersion']==2 and m['mediaType']==item['media_type'],'index manifest structure')
  platforms={};attested=[]
  for e in m['manifests']:
   need(set(e)-({'artifactType'} if addon else set())<={'mediaType','size','digest','platform','annotations'} and e.get('artifactType',IMAGE_CONFIG)==IMAGE_CONFIG and e['mediaType'] in CHILD_TYPES and DIGEST.fullmatch(e['digest']) and set(e['platform'])<={'os','architecture','variant'},'supported child manifest')
   if addon and e['platform']=={'os':'unknown','architecture':'unknown'} and {k:e.get('annotations',{}).get(k) for k in ATTESTATION}==ATTESTATION:
    attested.append(e.get('annotations',{}).get('vnd.docker.reference.digest'));continue
   key=e['platform']['os']+'/'+e['platform']['architecture']+('/'+e['platform']['variant'] if e['platform'].get('variant') else '');need(key not in platforms,'one manifest per platform')
   platforms[key]={'digest':e['digest'],'media_type':e['mediaType']}
  need(all(d in {v['digest'] for v in platforms.values()} for d in attested),'attestation entries reference listed platform manifests')
  need(platforms==item['platforms'] and lock['required_platform'] in platforms,'platform list and linux/amd64 child digest match the raw manifest')
  need(set(item['observed'])=={'at','endpoint','method'} and re.fullmatch(r'20[0-9]{2}-[01][0-9]-[0-3][0-9]T[0-2][0-9]:[0-5][0-9]:[0-5][0-9]Z',item['observed']['at']) and item['observed']['endpoint']==('registry-1.docker.io' if source.startswith('docker.io/') else source.split('/')[0]),'recorded observation')
  images[item['purpose']]=item
 need(set(images)<=set(purposes) if addons else set(images)==set(purposes),'every runtime image is locked; add-on images stand only in their own lock')
 return images
def image_refs(d,lock=None,read=None):
 s=d['controller_identity']['scope'];host=s['account_id']+'.dkr.ecr.ca-central-1.amazonaws.com'
 return host,{k:host+'/'+d['runtime']['project']+'-'+s['environment']+'-ecr-'+k+'@'+v['digest'] for k,v in image_lock(lock,read,s['environment']).items()}
def metadata(d,fixture=False):
 # Input interface 2 adds runtime.project (finding F11); interface 1 inputs are refused.
 need(set(d)=={'interface_version','fixture','controller_identity','private_ingress','runtime'} and d['interface_version']==2 and d['fixture'] is fixture,'manifest/fixture boundary')
 c=d['controller_identity'];p=d['private_ingress'];s=c['scope'];r=d['runtime']
 need(s==p['scope'] and set(s)=={'environment','partition','region','account_id'} and s['environment'] in ENVIRONMENTS and (s['environment']=='dev' or not fixture) and s['partition']=='aws' and s['region']=='ca-central-1' and re.fullmatch('[0-9]{12}',s['account_id']),'scope')
 need(c['interface_version']==p['interface_version']==1 and c['namespace']=='kube-system' and c['service_account']=='aws-load-balancer-controller','identity interface')
 need(c['target_group_arn']==p['target_group_arn'] and re.fullmatch('arn:aws:elasticloadbalancing:ca-central-1:'+s['account_id']+r':targetgroup/[A-Za-z0-9-]+/[0-9a-f]{16}',p['target_group_arn']),'target scope')
 need(re.fullmatch('arn:aws:iam::'+s['account_id']+r':role/[a-z][a-z0-9-]*-lbc',c['role_arn']),'role scope')
 need(re.fullmatch(r'https://oidc[.]eks[.]ca-central-1[.]amazonaws[.]com/id/[A-Za-z0-9]+',c['oidc_issuer']) and c['oidc_provider_arn']=='arn:aws:iam::'+s['account_id']+':oidc-provider/'+c['oidc_issuer'].removeprefix('https://'),'OIDC')
 need(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,39}',c['cluster_name']) and re.fullmatch(r'ca-central-1[a-z]',c['active_workload_az']),'cluster/AZ')
 need(c['kubernetes_version'] in ['1.33','1.34','1.35','1.36','1.37'],'Istio software matrix; live selection remains external')
 need(re.fullmatch(r'vpc-([0-9a-f]{8}|[0-9a-f]{17})',p['vpc_id']) and type(p['backend_target_port']) is int and 1024<=p['backend_target_port']<=65535 and not 15000<=p['backend_target_port']<=15090,'VPC/backend port: integer1024-65535, reserving Istio control/probe range15000-15090')
 need(set(r)=={'project','backend_hostname','gateway_tls_secret','gateway_client_ca_secret','expected_client_spki','trust_domain','webhook_tls_secret','webhook_ca_bundle','istio_ca_secret','resources'},'runtime fields')
 n=names(r['project'])
 need(c['cluster_name']==r['project']+'-'+s['environment']+'-eks' and c['role_arn'].endswith(':role/'+r['project']+'-'+s['environment']+'-role-lbc'),'project matches the platform cluster and controller role names')
 for field in ['backend_hostname','trust_domain']:
  need(len(r[field])<=253 and re.fullmatch(r'[a-z0-9]([a-z0-9.-]*[a-z0-9])?',r[field]) and '.' in r[field] and '*' not in r[field] and '..' not in r[field],'exact DNS:'+field)
 for field in ['gateway_tls_secret','gateway_client_ca_secret','istio_ca_secret','webhook_tls_secret']:need(re.fullmatch(r'[a-z0-9]([a-z0-9-]*[a-z0-9])?',r[field]),'Secret reference:'+field)
 need(r['gateway_client_ca_secret'].endswith('-cacert') and not r['gateway_tls_secret'].endswith('-cacert'),'CA-only SDS suffix must not be a leaf credential')
 need(all(r[f].startswith(r['project']+'-') for f in ['gateway_tls_secret','gateway_client_ca_secret']),'project-created gateway Secrets are named <project>-<purpose>')
 need(set(c)=={'interface_version','scope','role_arn','oidc_issuer','oidc_provider_arn','namespace','service_account','target_group_arn','cluster_name','kubernetes_version','active_workload_az'} and set(p)=={'interface_version','scope','target_group_arn','vpc_id','backend_target_port'},'minimal reference fields only')
 need(r['istio_ca_secret']=='cacerts' and r['webhook_tls_secret']=='aws-load-balancer-controller-tls' and r['gateway_tls_secret']!=r['gateway_client_ca_secret'],'external CA/credential separation')
 pins=r['expected_client_spki'];need(isinstance(pins,list) and 1<=len(pins)<=2 and len(set(pins))==len(pins) and all(len(base64.b64decode(x,validate=True))==32 for x in pins),'exact SPKI SHA256 pins')
 ca=base64.b64decode(r['webhook_ca_bundle'],validate=True);need(ca and b'PRIVATE KEY' not in ca,'public CA')
 if not fixture:need(ca.startswith(b'-----BEGIN CERTIFICATE-----') and ca.rstrip().endswith(b'-----END CERTIFICATE-----'),'reviewed external public CA')
 need(set(r['resources'])=={'controller','istiod','gateway'},'resource profiles')
 def cpu(x):need(re.fullmatch(r'[1-9][0-9]*m|[1-9][0-9]*',x),'cpu');return int(x[:-1]) if x.endswith('m') else int(x)*1000
 def mem(x):need(re.fullmatch(r'[1-9][0-9]*(Mi|Gi)',x),'memory');return int(x[:-2])*(1024 if x.endswith('Gi') else 1)
 for v in r['resources'].values():
  need(set(v)=={'requests','limits'} and all(set(x)=={'cpu','memory'} for x in v.values()),'resource keys')
  need(cpu(v['requests']['cpu'])<=cpu(v['limits']['cpu']) and mem(v['requests']['memory'])<=mem(v['limits']['memory']),'request <= limit')
 need('${' not in json.dumps(d) and 'PRIVATE KEY' not in json.dumps(d),'no unresolved references/secret material')
 return d

def helm(helm,key,values,ns,version):
 tool=LOCK['helm'];need(sha(Path(helm).read_bytes())==tool['binary_sha256'],'Helm binary integrity')
 v=subprocess.run([helm,'version','--template','{{.Version}}'],capture_output=True,text=True,check=True);need(v.stdout=='v'+tool['version'],'Helm version')
 chart=LOCK['charts'][key];path=ROOT/chart['path'];need(sha(path.read_bytes())==chart['sha256'],'chart integrity:'+key)
 env={k:v for k,v in os.environ.items() if not k.startswith(('AWS_','KUBE','HELM_'))};env.update(KUBECONFIG='/dev/null',HELM_PLUGINS='/nonexistent',HELM_CACHE_HOME='/tmp/portfolio-helm-cache')
 with tempfile.TemporaryDirectory(prefix='portfolio-render-') as tmp:
  vf=Path(tmp)/'values.json';vf.write_text(json.dumps(values))
  p=subprocess.run([helm,'template',key,str(path),'--namespace',ns,'--kube-version',version+'.0','--include-crds','-f',str(vf)],env=env,capture_output=True,text=True,check=True)
 return docs(p.stdout)


def np2b_draft_preview(bindings):
    """Describe unresolved NP-2B inputs without creating an applyable bundle."""
    required = (
        "app_dns_selector", "app_xds_and_ca_identity", "gateway_backend_selectors",
        "nlb_source_cidr_provenance", "control_plane_webhook_path", "paired_flow_evidence",
    )
    if not isinstance(bindings, dict) or set(bindings) - set(required):
        raise ValueError("unknown NP-2B binding")
    return {
        "runtime_contract": "np2b-v6",
        "status": "BLOCKED",
        "effective_contract": "np1-v5",
        "activation": "PAUSED",
        "missing_bindings": [name for name in required if not bindings.get(name)],
        "required_review": ["exact selectors", "both directions", "webhook port alignment", "NP-2B Decision"],
    }


def np2b_fixture_digests(bindings):
    """Synthetic receipts cover the exact selectors, CIDRs and backend port."""
    def digest(value):
        return sha(json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode())

    cidr_keys = ("eks_cluster_subnet_cidrs", "nlb_subnet_cidrs")
    cidr_receipts = {key: digest({"fixture": True, "field": key, "values": bindings[key]}) for key in cidr_keys}
    paired = digest({"fixture": True, "contract": "np2b-v6", "selectors": bindings["selectors"],
                     "backend_port": bindings["backend_port"], "cidr_receipts": cidr_receipts})
    return cidr_receipts, paired


def np2b_scoped_fixture(legacy, receipt, pinned_digest):
    """Bind a separate offline producer receipt to the existing runtime input."""
    def digest(obj):
        return sha(json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode())

    need(isinstance(receipt, dict) and set(receipt) == {"schema", "activation", "scope", "runtime_sha256", "bindings"}
         and receipt["schema"] == "np2b-scoped-fixture-v1" and receipt["activation"] == "PAUSED"
         and legacy.get("fixture") is True, "NP-2B scoped fixture boundary")
    need(isinstance(pinned_digest, str) and re.fullmatch(r"[a-f0-9]{64}", pinned_digest)
         and digest(receipt) == pinned_digest, "NP-2B independent fixture pin")
    ingress = legacy["private_ingress"]
    controller = legacy["controller_identity"]
    runtime_scope = {"project": legacy["runtime"]["project"], **ingress["scope"]}
    need(ingress["scope"] == controller["scope"]
         and runtime_scope["account_id"] == "000000000000" and runtime_scope["partition"] == "aws"
         and runtime_scope["environment"] == "dev" and runtime_scope["region"] == "ca-central-1"
         and receipt["scope"] == runtime_scope and receipt["runtime_sha256"] == digest(legacy),
         "NP-2B runtime subject")
    bindings = receipt["bindings"]
    np2b_offline_inputs(bindings)
    need(bindings["backend_port"] == ingress["backend_target_port"], "NP-2B scoped backend port")
    return bindings


def np2b_offline_inputs(bindings):
    """Resolve fixture inputs for the paused NP-2B source-only renderer."""
    from ipaddress import ip_network

    names = ("app", "resolver", "istiod", "gateway", "controller")
    cidr_keys = ("eks_cluster_subnet_cidrs", "nlb_subnet_cidrs")
    keys = {"selectors", "backend_port", "source_evidence", "paired_flow_evidence", "fixture", *cidr_keys}
    need(isinstance(bindings, dict) and set(bindings) == keys and bindings["fixture"] is True, "NP-2B fixture boundary")
    selectors = bindings["selectors"]
    need(isinstance(selectors, dict) and set(selectors) == set(names), "NP-2B selector identities")
    namespace_pattern = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    label_pattern = r"(?:[a-z0-9][a-z0-9.-]{0,252}/)?[A-Za-z0-9](?:[A-Za-z0-9_.-]{0,61}[A-Za-z0-9])?"
    for role, selector in selectors.items():
        need(isinstance(selector, dict) and set(selector) == {"namespace", "match_labels"}
             and isinstance(selector["namespace"], str) and re.fullmatch(namespace_pattern, selector["namespace"]),
             "NP-2B selector namespace " + role)
        labels = selector["match_labels"]
        need(isinstance(labels, dict) and bool(labels) and all(isinstance(k, str) and isinstance(v, str)
             and re.fullmatch(label_pattern, k) and re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9_.-]{0,61}[A-Za-z0-9])?", v)
             for k, v in labels.items()), "NP-2B selector labels " + role)
    fingerprints = {json.dumps(value, sort_keys=True) for value in selectors.values()}
    need(len(fingerprints) == len(selectors), "NP-2B duplicate identities")
    need(type(bindings["backend_port"]) is int and 1024 <= bindings["backend_port"] <= 65535
         and not 15000 <= bindings["backend_port"] <= 15090, "NP-2B target port")
    refs = bindings["source_evidence"]
    need(isinstance(refs, dict) and set(refs) == set(cidr_keys)
         and all(isinstance(ref, str) and re.fullmatch(r"[a-f0-9]{64}", ref) for ref in refs.values()),
         "NP-2B CIDR provenance")
    need(isinstance(bindings["paired_flow_evidence"], str)
         and re.fullmatch(r"[a-f0-9]{64}", bindings["paired_flow_evidence"]), "NP-2B paired-flow evidence fixture")
    networks = {}
    for name in cidr_keys:
        cidrs = bindings[name]
        need(isinstance(cidrs, list) and 0 < len(cidrs) <= 16 and
             all(isinstance(item, str) for item in cidrs), "NP-2B CIDR list")
        parsed = [ip_network(item, strict=True) for item in cidrs]
        need(all(n.version == 4 and n.prefixlen >= 16 and n.is_private for n in parsed) and
             len(set(parsed)) == len(parsed), "NP-2B narrow IPv4 CIDRs")
        networks[name] = tuple(str(n) for n in sorted(parsed))
    cidr_digests, paired_digest = np2b_fixture_digests(bindings)
    need(refs == cidr_digests, "NP-2B CIDR receipt mismatch")
    need(bindings["paired_flow_evidence"] == paired_digest, "NP-2B paired-flow receipt mismatch")
    return selectors, networks
