#!/usr/bin/env python3
"""Credential-free pinned Helm rendering, reviewed overlays and ordered runtime bundle."""
import argparse,base64,copy,json,re,sys
from pathlib import Path
from common import ROOT,LOCK,docs,fill,helm,image_refs,load_lock,metadata,names,parse,need,sha
SENTINELS={'caCert':'EXTERNAL_CA_REFERENCE_ONLY','cert':'EXTERNAL_CERT_REFERENCE_ONLY','key':'EXTERNAL_KEY_REFERENCE_ONLY'}
READ_CLUSTER=[{'apiGroups':[''],'resources':['nodes','namespaces'],'verbs':['get','list','watch']},{'apiGroups':['networking.k8s.io'],'resources':['ingressclasses'],'verbs':['get','list','watch']},{'apiGroups':['elbv2.k8s.aws'],'resources':['ingressclassparams'],'verbs':['get','list','watch']}]
def read_namespace(gateway):return [{'apiGroups':[''],'resources':['pods','services','endpoints'],'verbs':['get','list','watch']},{'apiGroups':[''],'resources':['events'],'verbs':['create','patch']},{'apiGroups':[''],'resources':['pods/status'],'verbs':['patch','update']},{'apiGroups':['discovery.k8s.io'],'resources':['endpointslices'],'verbs':['get','list','watch']},{'apiGroups':['networking.k8s.io'],'resources':['ingresses'],'verbs':['get','list','watch']},{'apiGroups':['elbv2.k8s.aws'],'resources':['targetgroupbindings'],'verbs':['get','list','watch']},{'apiGroups':['elbv2.k8s.aws'],'resources':['targetgroupbindings','targetgroupbindings/status'],'resourceNames':[gateway],'verbs':['patch','update']}]
# Injection templates in the pinned istiod chart, in chart order. Only the default
# sidecar and the gateway templates are kept (finding F18): the others reference
# unpinned public images (grpc-agent: busybox) or unused Gateway API/ambient images.
UPSTREAM_TEMPLATES=['sidecar','gateway','grpc-simple','grpc-agent','waypoint','kube-gateway','agentgateway','agentgateway-waypoint']
KEPT_TEMPLATES=['sidecar','gateway']
def prune_injection_templates(text):
 # Cut the text before the first unused template, so every kept byte is the chart's own;
 # the parsed result must equal the original minus the unused templates, nothing else.
 lines=text.split('\n');start=lines.index('templates:')
 keys=[(i,lines[i][2:-3]) for i in range(start+1,len(lines)) if re.fullmatch(r'  [a-z-]+: \|',lines[i])]
 need([k for _,k in keys]==UPSTREAM_TEMPLATES,'reviewed upstream injection templates')
 pruned='\n'.join(lines[:keys[len(KEPT_TEMPLATES)][0]])+'\n'
 before=docs(text)[0];after=docs(pruned)[0]
 need(after=={**before,'templates':{k:before['templates'][k] for k in KEPT_TEMPLATES}},'only the unused templates are removed')
 return pruned
def resource(kind,name,ns='',api='v1',**body):return dict(apiVersion=api,kind=kind,metadata=dict(name=name,**({'namespace':ns} if ns else {})),**body)
def render(d,tool,fixture=False,lock_path=None):
 metadata(d,fixture);c=d['controller_identity'];p=d['private_ingress'];r=d['runtime'];version=c['kubernetes_version'];stages={};raw_counts={}
 need(lock_path is None or not fixture,'the fixture renders from the reviewed DEV lock only')
 lock,lock_sha=load_lock(lock_path)
 project=r['project'];N=names(project);REV=N['revision'];ING=N['ingress_namespace'];host,IMAGES=image_refs(d,lock)
 namespaces=[]
 for name in ['istio-system',ING]:
  n=resource('Namespace',name);n['metadata']['labels']={'istio.io/dataplane-mode':'none','pod-security.kubernetes.io/enforce':'restricted','pod-security.kubernetes.io/enforce-version':'v'+version}
  if name==ING:n['metadata']['labels'].update({'istio.io/rev':REV,'portfolio.runtime/ingress':'true'})
  namespaces.append(n)
 stages['namespaces']=namespaces
 v=docs((ROOT/'kubernetes/platform/aws-load-balancer-controller/values.yaml').read_text())[0]
 need('ingressClass' not in v and 'watchNamespace' not in v and 'image' not in v,'project-derived controller scope and pinned image are set by the renderer')
 lbc_repository=IMAGES['lbc'].split('@')[0]
 v.update(image={'repository':lbc_repository,'tag':LOCK['charts']['controller']['app_version']},clusterName=c['cluster_name'],vpcId=p['vpc_id'],fullnameOverride='aws-load-balancer-controller',nameOverride='aws-load-balancer-controller',resources=r['resources']['controller'],nodeSelector={'topology.kubernetes.io/zone':c['active_workload_az']},webhookTLS=SENTINELS,ingressClass=N['ingress_class'],watchNamespace=ING)
 raw=helm(tool,'controller',v,'kube-system',version);raw_counts['controller']=len(raw);controller=[]
 for obj in raw:
  obj=copy.deepcopy(obj);kind=obj['kind'];name=obj['metadata']['name']
  if kind=='CustomResourceDefinition' and name not in ['targetgroupbindings.elbv2.k8s.aws','ingressclassparams.elbv2.k8s.aws']:continue
  if kind=='Secret':
   need(name==r['webhook_tls_secret'] and obj['data']=={k:base64.b64encode(x.encode()).decode() for k,x in [('ca.crt',SENTINELS['caCert']),('tls.crt',SENTINELS['cert']),('tls.key',SENTINELS['key'])]},'no generated/supplied private material')
   continue
  need(kind not in ['Certificate','Issuer'],'no implicit cert-manager')
  if kind=='ClusterRole':obj['rules']=copy.deepcopy(READ_CLUSTER)
  if kind=='Deployment':
   container=obj['spec']['template']['spec']['containers'][0];need(container['image']==lbc_repository+':'+LOCK['charts']['controller']['app_version'],'chart image from the private repository');container['image']=IMAGES['lbc']
  if kind in ['MutatingWebhookConfiguration','ValidatingWebhookConfiguration']:
   obj['webhooks']=[w for w in obj['webhooks'] if any('targetgroupbindings' in rule['resources'] for rule in w['rules'])];need(obj['webhooks'],'TGB admission required')
   for w in obj['webhooks']:
    w['clientConfig']['caBundle']=r['webhook_ca_bundle'];w['failurePolicy']='Fail';w['namespaceSelector']={'matchLabels':{'portfolio.runtime/ingress':'true'}}
  controller.append(obj)
 sa=resource('ServiceAccount','aws-load-balancer-controller','kube-system',automountServiceAccountToken=True);sa['metadata']['annotations']={'eks.amazonaws.com/role-arn':c['role_arn']}
 controller.extend([sa,resource('Role',N['target_registration'],ING,api='rbac.authorization.k8s.io/v1',rules=read_namespace(N['gateway'])),resource('RoleBinding',N['target_registration'],ING,api='rbac.authorization.k8s.io/v1',subjects=[{'kind':'ServiceAccount','name':'aws-load-balancer-controller','namespace':'kube-system'}],roleRef={'apiGroup':'rbac.authorization.k8s.io','kind':'Role','name':N['target_registration']})])
 stages['controller']=controller
 # Full references are used verbatim by the istiod chart and the injection templates;
 # hub points at the private registry, so any unpinned fallback cannot reach a public one.
 global_values={'hub':host,'tag':LOCK['charts']['istiod']['app_version'],'istioNamespace':'istio-system','enableReaderRBAC':False,'proxy':{'image':IMAGES['istio-proxy']},'proxy_init':{'image':IMAGES['istio-proxy']}}
 # C1 (Owner decision D23, contract 5): istiod writes the caBundle of its own webhooks at run
 # time, so the runtime's server-side apply must never own that field. The empty values are
 # pinned here (not left to chart defaults) and every Istio webhook is checked below.
 base=helm(tool,'base',{'global':global_values,'defaultRevision':REV,'base':{'validationCABundle':''}},'istio-system',version);raw_counts['base']=len(base)
 for obj in base:
  if obj['kind']=='ValidatingWebhookConfiguration':
   for webhook in obj['webhooks']:webhook['failurePolicy']='Fail'
 stages['base']=base
 values={'global':global_values,'image':IMAGES['istio-pilot'],'revision':REV,'autoscaleEnabled':False,'replicaCount':1,'resources':r['resources']['istiod'],'nodeSelector':{'topology.kubernetes.io/zone':c['active_workload_az']},'meshConfig':{'trustDomain':r['trust_domain'],'accessLogFile':'','defaultConfig':{'holdApplicationUntilProxyStarts':True}},'seccompProfile':{'type':'RuntimeDefault'},'env':{'PILOT_ENABLE_GATEWAY_API':'false','PILOT_ENABLE_GATEWAY_API_DEPLOYMENT_CONTROLLER':'false'}}
 values.update(base={'validationCABundle':''},istiodRemote={'injectionCABundle':''})
 # Pass 9 (pre-implementation): istio-cni-system frame. Only when the istio-cni add-on
 # selection says install=true (default false, so the reviewed output is unchanged):
 # istiod 1.32.0 chart keys cni.enabled and taint.{enabled,namespace} switch injection
 # from the privileged istio-init container to the CNI node agent and let istiod
 # untaint nodes once the agent is ready. Adoption also needs the install-cni image in
 # the add-on image lock.
 if json.loads((ROOT/'kubernetes/addons/istio-cni/m2a-selection.json').read_text())['install'] is True:
  # The CNI agent image must be locked and approved as an add-on before istiod is switched to
  # CNI mode, or Pods would wait on an agent that cannot be pulled.
  from addon_values import approved,image_lock
  need(approved().get('install-cni')==image_lock(addons=True)['install-cni']['digest'],'istio-cni install needs the approved install-cni image')
  values.update(cni={'enabled':True},taint={'enabled':True,'namespace':'istio-cni-system'})
 istiod=helm(tool,'istiod',values,'istio-system',version);raw_counts['istiod']=len(istiod)
 istiod=[o for o in istiod if '-gateway-controller-' not in o['metadata']['name']]
 for obj in istiod:
  if obj['kind'] in ['MutatingWebhookConfiguration','ValidatingWebhookConfiguration']:
   for webhook in obj['webhooks']:webhook['failurePolicy']='Fail'
  if obj['kind']=='ConfigMap' and obj['metadata']['name']=='istio-sidecar-injector-'+REV:obj['data']['config']=prune_injection_templates(obj['data']['config'])
  if obj['kind']=='Deployment':
   pod=obj['spec']['template']['spec'];vol=next(v for v in pod['volumes'] if v['name']=='cacerts');vol['secret']={'secretName':r['istio_ca_secret'],'optional':False,'items':[{'key':k,'path':k} for k in ['ca-cert.pem','ca-key.pem','root-cert.pem','cert-chain.pem']]}
   container=pod['containers'][0];container['livenessProbe']={'tcpSocket':{'port':15014},'initialDelaySeconds':30,'periodSeconds':10,'failureThreshold':6}
 stages['istiod']=istiod
 for obj in base+istiod:
  if obj['kind'] in ['MutatingWebhookConfiguration','ValidatingWebhookConfiguration']:
   for webhook in obj['webhooks']:need('caBundle' not in webhook['clientConfig'],'Istio webhook caBundle belongs to istiod (C1)')
 gv={'name':N['gateway'],'revision':REV,'global':global_values,'replicaCount':1,'autoscaling':{'enabled':False},'serviceAccount':{'create':False,'name':N['gateway']},'labels':{'istio':N['gateway'],'app':N['gateway'],'istio.io/dataplane-mode':'none'},'service':{'type':'ClusterIP','ports':[{'name':'https-backend','port':p['backend_target_port'],'protocol':'TCP','targetPort':p['backend_target_port']}]},'resources':r['resources']['gateway'],'nodeSelector':{'topology.kubernetes.io/zone':c['active_workload_az']},'readinessProbe':{'httpGet':{'path':'/healthz/ready','port':15021},'periodSeconds':5},'containerSecurityContext':{'runAsNonRoot':True,'runAsUser':1337,'allowPrivilegeEscalation':False,'readOnlyRootFilesystem':True,'capabilities':{'drop':['ALL']},'seccompProfile':{'type':'RuntimeDefault'}}}
 gateway=helm(tool,'gateway',gv,ING,version);raw_counts['gateway']=len(gateway)
 for obj in gateway:
  if obj['kind']=='Deployment':
   pod=obj['spec']['template']['spec'];container=pod['containers'][0];need(container['image']=='auto','reviewed gateway injection model');container['image']=IMAGES['istio-proxy'];container['ports'].extend([{'name':'https-backend','containerPort':p['backend_target_port'],'protocol':'TCP'},{'name':'status','containerPort':15021,'protocol':'TCP'}]);container['livenessProbe']={'tcpSocket':{'port':15021},'initialDelaySeconds':30,'periodSeconds':10,'failureThreshold':6}
 gateway.insert(0,resource('ServiceAccount',N['gateway'],ING,automountServiceAccountToken=False));stages['gateway']=gateway
 # Workload security source is preserved; bind its namespace PSS policy to requested Kube minor.
 security=fill(docs((ROOT/'kubernetes/platform/istio/application-security.yaml').read_text()),project)
 for obj in security:
  if obj['kind']=='Namespace':obj['metadata']['labels']['pod-security.kubernetes.io/enforce-version']='v'+version
 stages['mesh_security']=security
 def substitute(obj):
  values={'backend_hostname':r['backend_hostname'],'gateway_tls_secret':r['gateway_tls_secret'],'gateway_client_ca_secret':r['gateway_client_ca_secret'],'expected_client_spki':r['expected_client_spki'],'backend_target_port':p['backend_target_port'],'target_group_arn':p['target_group_arn'],'vpc_id':p['vpc_id']}
  if isinstance(obj,dict):return {k:substitute(x) for k,x in obj.items()}
  if isinstance(obj,list):return [substitute(x) for x in obj]
  if isinstance(obj,str) and obj.startswith('${'):need(obj.endswith('}') and obj[2:-1] in values,'unresolved template');return values[obj[2:-1]]
  return obj
 binding=substitute(fill(parse((ROOT/'kubernetes/platform/ingress/target-group-binding.template.json').read_text()),project));tls=substitute(fill(parse((ROOT/'kubernetes/platform/ingress/gateway.template.json').read_text()),project));tls['spec']['servers'][0]['tls']['caCertCredentialName']=r['gateway_client_ca_secret']
 # Exact-object admission guards apply before binding writer/TGB. Cluster admins can
 # change admission; effective isolation must still be verified on the actual cluster.
 policyname=N['target_registration']
 actor="request.userInfo.username in ['system:serviceaccount:"+ING+":"+N['binding_writer']+"','system:serviceaccount:kube-system:aws-load-balancer-controller']"
 checks=[actor,"object.metadata.namespace == '"+ING+"' && object.metadata.name == '"+N['gateway']+"'",'object.spec.targetGroupARN == '+json.dumps(p['target_group_arn']),"object.spec.targetType == 'ip'",'object.spec.vpcID == '+json.dumps(p['vpc_id']),"object.spec.serviceRef.name == '"+N['gateway']+"' && object.spec.serviceRef.port == "+str(p['backend_target_port']),"!has(object.spec.networking) && !has(object.spec.iamRoleArnToAssume) && !has(object.spec.nodeSelector)","!has(object.spec.multiClusterTargetGroup) || object.spec.multiClusterTargetGroup == false"]
 policy=resource('ValidatingAdmissionPolicy',policyname,api='admissionregistration.k8s.io/v1',spec={'failurePolicy':'Fail','matchConstraints':{'resourceRules':[{'apiGroups':['elbv2.k8s.aws'],'apiVersions':['v1beta1'],'operations':['CREATE','UPDATE'],'resources':['targetgroupbindings']}]},'validations':[{'expression':x,'message':'Only the reviewed Platform binding/identity is permitted.'} for x in checks]})
 pb=resource('ValidatingAdmissionPolicyBinding',policyname,api='admissionregistration.k8s.io/v1',spec={'policyName':policyname,'validationActions':['Deny']})
 noing=resource('ValidatingAdmissionPolicy',N['no_lb_service'],api='admissionregistration.k8s.io/v1',spec={'failurePolicy':'Fail','matchConstraints':{'namespaceSelector':{'matchLabels':{'portfolio.runtime/ingress':'true'}},'resourceRules':[{'apiGroups':['networking.k8s.io'],'apiVersions':['v1'],'operations':['CREATE','UPDATE'],'resources':['ingresses']},{'apiGroups':[''],'apiVersions':['v1'],'operations':['CREATE','UPDATE'],'resources':['services']}]},'validations':[{'expression':"request.kind.kind == 'Service' && object.spec.type == 'ClusterIP'",'message':'This namespace permits ClusterIP Services, not Ingress or external LB ownership.'}]})
 nb=resource('ValidatingAdmissionPolicyBinding',N['no_lb_service'],api='admissionregistration.k8s.io/v1',spec={'policyName':N['no_lb_service'],'validationActions':['Deny']})
 stages['admission']=[policy,pb,noing,nb]
 stages['binding_writer']=fill(docs((ROOT/'kubernetes/platform/ingress/binding-writer.yaml').read_text()),project)
 stages['ingress']=[tls,binding]
 # Namespace -> CRDs -> controller -> Istiod -> Gateway -> admission -> binding.
 order=['namespaces','base','controller','istiod','gateway','mesh_security','admission','binding_writer','ingress']
 result=[]
 for stage in order:result.extend(stages[stage])
 # Helm may emit unquoted numeric quantities; canonical JSON strings retain the
 # exact quantity and match the published Kubernetes OpenAPI representation.
 for obj in result:
  if obj['kind']=='Deployment':
   for container in obj['spec']['template']['spec']['containers']:
    for profile in container.get('resources',{}).values():
     if isinstance(profile,dict):
      for key,value in list(profile.items()):
       if type(value) in [int,float]:profile[key]=str(value)
 def omit_null(x):
  if isinstance(x,dict):return {k:omit_null(v) for k,v in x.items() if v is not None}
  if isinstance(x,list):return [omit_null(v) for v in x]
  return x
 result=omit_null(result)
 return result,{'status':'rendered','runtime_contract_version':5,'image_lock_sha256':lock_sha,'environment':c['scope']['environment'],'complete_v5':False,'actual_helm_renders':4,'helm_sha256':LOCK['helm']['binary_sha256'],'charts':{k:v['sha256'] for k,v in LOCK['charts'].items()},'input_sha256':sha(json.dumps(d,sort_keys=True,separators=(',',':')).encode()),'raw_chart_counts':raw_counts,'stages':{s:len(stages[s]) for s in order},'manifest_sha256':sha(json.dumps(result,sort_keys=True,separators=(',',':')).encode()),'resource_count':len(result)}
def render_np2b_policies(project, bindings):
    """Build the five successor policies as an isolated render fragment."""
    from common import np2b_offline_inputs

    names(project)
    selectors, networks = np2b_offline_inputs(bindings)
    source = ROOT / "kubernetes/platform/istio/np2b-policies.yaml"
    template, = docs(source.read_text())
    policies = []
    for purpose, plan in template["policies"].items():
        target = selectors[plan["target"]]
        spec = {"podSelector": {"matchLabels": target["match_labels"]}, "policyTypes": []}
        for direction, selector_key in (("ingress", "from"), ("egress", "to")):
            if direction not in plan:
                continue
            spec["policyTypes"].append(direction.title())
            rules = []
            for rule in plan[direction]:
                if "peer" in rule:
                    peer = selectors[rule["peer"]]
                    peers = [{"namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": peer["namespace"]}},
                              "podSelector": {"matchLabels": peer["match_labels"]}}]
                else:
                    peers = [{"ipBlock": {"cidr": cidr}} for cidr in networks[rule["source"]]]
                port = bindings["backend_port"] if rule["port"] == "backend" else rule["port"]
                rules.append({selector_key: peers, "ports": [{"port": port, "protocol": rule["protocol"]}]})
            spec[direction] = rules
        policies.append(resource("NetworkPolicy", project + "-" + purpose, target["namespace"],
                                 api="networking.k8s.io/v1", spec=spec))
    from validate import verify_np2b_policies
    verify_np2b_policies(policies, project, bindings)
    return policies


def render_np2b(legacy, bindings, tool):
    """Render a complete offline successor from the pinned legacy charts."""
    from validate import verify, verify_np2b_bundle

    need(legacy.get("fixture") is True, "NP-2B fixture boundary")
    project = legacy["runtime"]["project"]
    need(bindings["backend_port"] == legacy["private_ingress"]["backend_target_port"], "NP-2B backend Service port")
    policies = render_np2b_policies(project, bindings)
    objects, receipt = render(legacy, tool, fixture=True)
    verify(objects, legacy, fixture=True)
    successor = copy.deepcopy(objects)
    port_alignments = []
    webhook_kinds = {"MutatingWebhookConfiguration", "ValidatingWebhookConfiguration"}
    for obj in successor:
        if obj["kind"] not in webhook_kinds:
            continue
        for webhook in obj["webhooks"]:
            entry = webhook["clientConfig"]["service"]
            need(entry.get("port", 443) == 443, "NP-2B unexpected webhook Service port")
            entry["port"] = 443
            port_alignments.append((entry["namespace"], entry["name"]))
    # Retain the stage order, appending the new policy objects to mesh_security.
    stages = dict(receipt["stages"])
    end = 0
    for stage, count in stages.items():
        end += count
        if stage == "mesh_security":
            break
    successor[end:end] = policies
    stages["mesh_security"] += len(policies)
    verify_np2b_bundle(successor, objects, project, bindings)
    return successor, {"runtime_contract": "np2b-v6", "status": "OFFLINE_FIXTURE", "activation": "PAUSED",
                       "stages": stages, "objects": len(successor), "webhook_refs": sorted(set(port_alignments)),
                       "crd": sum(obj["kind"] == "CustomResourceDefinition" for obj in successor),
                       "network_policies": sum(obj["kind"] == "NetworkPolicy" for obj in successor),
                       "manifest_sha256": sha(json.dumps(successor, sort_keys=True, separators=(",", ":")).encode())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--helm", required=True)
    parser.add_argument("--fixture", action="store_true")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--np2b-offline-input", type=Path)
    modes.add_argument("--np2b-receipt", type=Path)
    parser.add_argument("--np2b-receipt-sha256")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--image-lock", type=Path,
                        help="STG/PROD: kubernetes/images.lock.json with only registry.repository set for that environment")
    args = parser.parse_args()
    data = parse(args.input.read_text())
    need(bool(args.np2b_receipt_sha256) == bool(args.np2b_receipt), "NP-2B receipt requires a fixed digest")
    if args.np2b_receipt:
        from common import np2b_scoped_fixture
        need(args.fixture, "NP-2B requires explicit fixture mode")
        bound = np2b_scoped_fixture(data, parse(args.np2b_receipt.read_text()), args.np2b_receipt_sha256)
        result, evidence = render_np2b(data, bound, args.helm)
        evidence["fixture_receipt_sha256"] = args.np2b_receipt_sha256
    elif args.np2b_offline_input:
        need(args.fixture, "NP-2B requires explicit fixture mode")
        result, evidence = render_np2b(data, parse(args.np2b_offline_input.read_text()), args.helm)
    else:
        result, evidence = render(data, args.helm, args.fixture, args.image_lock)
        from validate import verify
        verify(result, data, args.fixture, args.image_lock)
    args.output.write_text(json.dumps({"apiVersion": "v1", "kind": "List", "items": result}, indent=2) + "\n")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
