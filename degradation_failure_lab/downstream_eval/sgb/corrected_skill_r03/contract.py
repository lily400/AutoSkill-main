"""Immutable experiment preparation and explicit authorization, with no model imports."""
import json
import os
import re
import shutil
from pathlib import Path

from degradation_lab.io import read, sha256, inside, inventory
from downstream_eval.integration.request_budget import Ledger, BudgetStop
from ..corrected_skill.guard import digest, normalize, SKILL_ID

TASK = 'monitoring_gap_brief_classifier_001'
GENERATOR = 'b1m01g04'
PROTOCOL = 'corrected-skill-m01-r03-v3'
AUTH_CONTRACT = 'corrected-skill-exact-experiment-v1'
# All mechanisms are mandatory in v3 configuration and runtime admission.
LAUNCH_BLOCKERS = ()
BINDING = 'binding-83f585d38b49918160b3fe3dcec47409901cc47616113dd851fb8979ef8420a6'
SNAPSHOT = 'snapshot-f4f8160f75b40bb5aabcd3bbe11d1013c1a911d281a2f12157372030db1f323e'
ORDER = ['A1','B1','B2','A2','A3','B3']
CONDITIONS = {label:('OriginalSkill' if label[0]=='A' else 'CorrectedSkill') for label in ORDER}
A_HASH = '3b7fec81e1d0d22776e8167f974e8fdb02d6fa5358bb66bd333cf030f651be32'
B_HASH = 'd3ed0a216f0c0225e7302dd31f4ddb7ba4781d7c04de48138e1613d8f652a8c4'
INSERTION = b'Chapter 8 monitoring fact: There is no monitoring for freshwater algae.\r\n\r\n'
CONFIG = 'configs/sgb/corrected_skill_m01_r03_v3.json'
NOTE = 'downstream_eval/sgb/corrected_skill/read_instruction.md'
AGENT = 'downstream_eval.sgb.corrected_skill_r03.agent:CorrectedSkillTerminus2'


def require(condition, reason):
    if not condition:
        raise BudgetStop('CorrectedSkill: ' + reason)


def create_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def identity(value):
    return digest(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',',':')).encode())


def output_path(root, experiment):
    require(experiment=='csm01e06', 'M01-R03 experiment identity required')
    return Path(root).resolve() / 'runs/eval/sgb' / TASK / experiment


def verify_origin(root):
    """Reuse the actual source/bank/generation gate. Never use an old downstream grant."""
    from downstream_eval.sgb.pilot import load_binding
    from degradation_lab.skillbank import SkillBank
    from degradation_lab.runner import ExperimentRunner
    task = load_binding(root, TASK)
    bank = SkillBank(root)
    binding = bank.binding(BINDING, task_key=task['task_key'])
    require(binding['generator_run_id']==GENERATOR and binding['snapshot_id']==SNAPSHOT
            and binding['condition_id']=='clean' and not binding['accept_legacy'], 'original bank binding')
    run = Path(root)/'runs/gen/sgb/case101_monitor/clean'/GENERATOR
    saved = read(run/'case.json')
    bundle, _, _, config = ExperimentRunner(root).resolve('case101_monitor','clean',
        generation_config=saved['generation_config'], authorization=saved['execution_gate'])
    gate_path = inside(root,saved['execution_gate'])
    gate = read(gate_path)
    request = gate['requested_generation']
    require(bundle['case']==saved and gate['status']=='PASS'
            and gate['authorization_contract']=='exact-generation-v1'
            and request['authorization_status']=='AUTHORIZED' and request['run_id']==GENERATOR
            and all(request[k]==config[k] for k in ('max_http_calls','max_observed_total_tokens')),
            'real generation Gate')
    consumer_gate = inside(root, read(Path(root)/'cases/sgb/case101_monitor/case.json')['execution_gate'])
    require(read(consumer_gate)['status']=='PASS' and read(consumer_gate)['task_id']==TASK,'consumer source Gate')
    result, invocation = read(run/'official_result.json'), read(run/'invocation.json')
    require(result['status']=='completed' and not result['errors']
            and invocation['real_generation'] is True and invocation['execution_kind']=='official'
            and invocation['run_id']==GENERATOR, 'completed admitted generation')
    return task, {'generation_gate':{'path':gate_path.relative_to(root).as_posix(),'sha256':sha256(gate_path)},
                  'source_gate':{'path':consumer_gate.relative_to(root).as_posix(),'sha256':sha256(consumer_gate)}}


def verify_pair(a, b, original):
    a, b, original = map(Path,(a,b,original))
    paths = sorted(p.relative_to(a).as_posix() for p in a.rglob('*') if p.is_file())
    other = sorted(p.relative_to(b).as_posix() for p in b.rglob('*') if p.is_file())
    origin = sorted(p.relative_to(original).as_posix() for p in original.rglob('*') if p.is_file())
    require(paths==other==origin and len(paths)==7
            and all(p.endswith('/SKILL.md') for p in paths), 'seven-file bank inventory')
    require(not any(p.is_symlink() for d in (a,b,original) for p in d.rglob('*')), 'symlink bank forbidden')
    changes=[]
    for rel in paths:
        x,y=(a/rel).read_bytes(),(b/rel).read_bytes()
        require(x==(original/rel).read_bytes(),'A differs from original snapshot')
        if x!=y: changes.append(rel)
    rel=SKILL_ID+'/SKILL.md'
    x,y=(a/rel).read_bytes(),(b/rel).read_bytes()
    require(changes==[rel] and digest(x)==A_HASH and digest(y)==B_HASH
            and y.count(INSERTION)==1 and y.replace(INSERTION,b'',1)==x,'M01-R03-only intervention')
    return {arm:{p:sha256(base/p) for p in paths} for arm,base in [('OriginalSkill',a),('CorrectedSkill',b)]}


def protocol(root):
    p = read(Path(root)/CONFIG)
    old = read(Path(root)/'configs/sgb/clean_pair_protocol.json')
    require(p['protocol_id']==PROTOCOL and p['target_rule']=='M01-R03' and p['order']==ORDER and p['conditions']==CONDITIONS
            and p['repeats_per_arm']==3 and p['global_http_limit']==36
            and p['model']==old['model'] and p['budget']==old['budget'], 'protocol drift')
    require(p['budget']=={'max_requests':6,'max_input_tokens_per_request':20000,
            'max_input_tokens_total':100000,'max_completion_tokens_per_request':2048,
            'request_timeout_sec':45,'agent_timeout_sec':300,'setup_timeout_sec':90,
            'verifier_timeout_sec':60,'num_retries':0}, 'fixed budget differs')
    require(p['mechanisms']=={'skill_installation':'readonly-bind-no-native-upload-v1',
            'verification_deadline':'isolated-worker-total-60s-v1',
            'origin_gate':'full-pretrial-live-integrity-lease-v1'}, 'runtime mechanisms differ')
    return p


def execution_config(root, output, plan):
    from downstream_eval.sgb.runner import ExecutionConfig
    return ExecutionConfig(TASK,Path(root)/plan['task_path'],plan['experiment_id'],GENERATOR,
        plan['scope'],AGENT,'cs-'+plan['experiment_id']+'-',CONDITIONS,
        ('OriginalSkill','CorrectedSkill'),())


def prepare(root, source, experiment):
    root, source = Path(root).resolve(), Path(source).resolve()
    task, gates = verify_origin(root)
    p = protocol(root)
    original = root/'runs/gen/sgb/case101_monitor/clean/_snapshots'/GENERATOR/'skills'
    a,b=source/'A_OriginalSkill',source/'B_CorrectedSkill'
    files=verify_pair(a,b,original)
    output=output_path(root,experiment)
    require(not output.exists(),'existing experiment must never be overwritten')
    # Freeze all existing gate implementations and runtime inputs as well as this wrapper.
    frozen={}
    for prefix in ['downstream_eval/integration','downstream_eval/sgb','src/degradation_lab',task['task_path']]:
        frozen.update({prefix+'/'+n:v for n,v in inventory(root/prefix).items()})
    for name in [CONFIG,NOTE,'tests/test_corrected_skill_r03.py','configs/downstream_runtime.json','scripts/Invoke-ProjectCredential.ps1','tests/test_corrected_skill_runtime.py','tests/test_corrected_skill_live_admission.py','configs/sgb/clean_pair_protocol.json','configs/datasets/sgb.json',
                 'data/manifests/sgb/tasks.jsonl','configs/tasks/sgb/'+TASK+'.json',
                 'downstream_eval/configs/runner.lock.json',task['profile_template'],
                 'downstream_eval/p1.py','downstream_eval/scoring/results.py']:
        frozen[name]=sha256(root/name)
    for item in gates.values(): frozen[item['path']]=item['sha256']
    runtime=read(root/task['runtime_lock'])
    plan={'schema_version':1,'protocol_id':PROTOCOL,'experiment_id':experiment,
          'task_id':TASK,'task_path':task['task_path'],'generator_run_id':GENERATOR,
          'original_bank_binding_id':BINDING,'original_snapshot_id':SNAPSHOT,
          'scope':'/'.join((TASK,GENERATOR,experiment,PROTOCOL)),
          'conditions':CONDITIONS,'order':ORDER,'repeats_per_arm':3,
          'model':p['model'],'budget':p['budget'],'runtime':runtime,'mechanisms':p['mechanisms'],
          'runtime_versions':{'harbor':'0.24.0','litellm':'1.93.0','openai':'2.24.0','httpx':'0.28.1'},
          'files':files,'gates':gates,'frozen':frozen,
          'budget_database':'budget.sqlite3','authorization_contract':AUTH_CONTRACT}
    plan['content_binding_id']='cs-content-'+identity(files)
    plan['authorization_id']='cs-authorization-'+identity(plan)
    output.mkdir(parents=True)
    for condition,src in [('OriginalSkill',a),('CorrectedSkill',b)]:
        shutil.copytree(src,output/'staged'/condition)
    create_json(output/'plan.json',plan)
    create_json(output/'authorization.request.json',authorization_request(plan))
    create_json(output/'trial_records.json',[{'label':label,'trial_id':'cs-'+experiment+'-'+label.lower(),
        'condition':CONDITIONS[label],'status':'NOT_RUN','model_requests':0,'record_kind':'PRELAUNCH_SNAPSHOT'} for label in ORDER])
    # No authorization record, real ledger, native Agent, or scoring is created here.
    return {'status':'PREPARED_NOT_AUTHORIZED','output':str(output),'plan_sha256':sha256(output/'plan.json'),
            'authorization_id':plan['authorization_id'],'production_budget_created':False,'model_calls':0}


def authorization_request(plan):
    return {'authorization_contract':AUTH_CONTRACT,'authorization_id':plan['authorization_id'],
            'experiment_id':plan['experiment_id'],'protocol_id':PROTOCOL,'plan_identity':identity(plan),
            'content_binding_id':plan['content_binding_id'],'trials':ORDER,
            'per_trial_http_limit':6,'max_http_calls':36,'status':'NOT_AUTHORIZED',
            'readiness_contract':'corrected-skill-zero-model-v3'}


def validate_plan(root, output):
    root, output = Path(root).resolve(),Path(output).resolve()
    p=read(output/'plan.json')
    require(output==output_path(root,p['experiment_id']) and p['protocol_id']==PROTOCOL
            and p['task_id']==TASK and p['generator_run_id']==GENERATOR,'experiment identity')
    config=protocol(root)
    require(all(p[k]==config[k] for k in ('conditions','order','repeats_per_arm','model','budget','mechanisms')),'plan protocol')
    task,gates=verify_origin(root)
    require(p['gates']==gates and p['original_bank_binding_id']==BINDING and p['original_snapshot_id']==SNAPSHOT,'Gate binding')
    files=verify_pair(output/'staged/OriginalSkill',output/'staged/CorrectedSkill',
                     root/'runs/gen/sgb/case101_monitor/clean/_snapshots'/GENERATOR/'skills')
    require(p['files']==files and p['content_binding_id']=='cs-content-'+identity(files),'content binding')
    unsigned={k:v for k,v in p.items() if k!='authorization_id'}
    require(p['authorization_id']=='cs-authorization-'+identity(unsigned),'authorization identity')
    for name,d in p['frozen'].items():
        require(sha256(inside(root,name))==d,'frozen input changed: '+name)
    return p


def authorize(root, output, approval_evidence):
    p=validate_plan(root,output)
    require(not LAUNCH_BLOCKERS,'launch protocol incomplete: '+'; '.join(LAUNCH_BLOCKERS))
    acceptance=readiness(output,p)
    evidence=Path(approval_evidence).resolve()
    require(evidence.is_relative_to(Path(root).resolve()),'approval evidence must be in project')
    decision=read(evidence)
    request=authorization_request(p)
    require(decision==dict(request,status='HUMAN_APPROVED'),'exact human approval evidence required')
    grant=dict(request,status='AUTHORIZED',offline_acceptance_sha256=acceptance,approval_evidence={
        'path':evidence.relative_to(root).as_posix(),'sha256':sha256(evidence)})
    create_json(Path(output)/'authorization.json',grant)
    return {'status':'AUTHORIZED','authorization_id':p['authorization_id'],'model_calls':0}


def require_authorized(root, output):
    p=validate_plan(root,output)
    grant_path=Path(output)/'authorization.json'
    require(grant_path.is_file(),'independent human authorization absent')
    grant=read(grant_path)
    validate_grant(p,grant)
    require(grant.get('offline_acceptance_sha256')==readiness(output,p),'offline acceptance changed')
    expected=authorization_request(p)
    evidence=grant.get('approval_evidence',{})
    proof=inside(root,evidence['path'])
    require(sha256(proof)==evidence['sha256']
            and read(proof)==dict(expected,status='HUMAN_APPROVED'),'human approval proof changed')
    return p


def metadata(stage):
    result={}
    for path in sorted(Path(stage).glob('*/SKILL.md')):
        text=normalize(path.read_text(encoding='utf-8'))
        head=text.split('\n---\n',1)[0]
        result[path.parent.name]={key:json.loads(re.search(r'^'+key+r': (".*")$',head,re.M)[1])
                                  for key in ('name','description')}
    return result


def native_files(root, output, plan, *, write=False):
    """Build plain dictionaries only. No Harbor or LLM import."""
    output=Path(output)
    p=plan
    profile={'experiment_id':p['experiment_id'],'task_id':TASK,'generator_run_id':GENERATOR,
             'conditions':CONDITIONS,'arms':['OriginalSkill','CorrectedSkill'],'trial_order':ORDER,
             'repeats_per_arm':3,'model':p['model'],'budget':p['budget'],
             'price_usd_per_million_tokens':None,'frozen_agent_image_id':p['runtime']['agent_image_id'],
             'approval_environment_variable':'CORRECTED_SKILL_ALLOW_PAID','protocol_id':PROTOCOL,
             'authorization_id':p['authorization_id'],'content_binding_id':p['content_binding_id'],
             'hard_http_budget':{'database':str(output/'budget.sqlite3'),'order':ORDER,
                                 'per_arm_limit':6,'global_limit':36}}
    manifests={}
    for label,condition in CONDITIONS.items():
        stage=output/'staged'/condition
        manifests[label]={'arm':label,'generator_run_id':GENERATOR,'staged_root':str(stage),
                         'files':p['files'][condition],'metadata':metadata(stage),
                         'authorization_id':p['authorization_id'],'content_binding_id':p['content_binding_id']}
    if write:
        from ..corrected_skill.readonly import overlay
        for condition in ('OriginalSkill','CorrectedSkill'):
            create_json(output/'mounts'/(condition+'.json'),overlay(output/'staged'/condition))
        create_json(output/'profile.json',profile)
        for label,m in manifests.items(): create_json(output/'manifests'/(label+'.json'),m)
    # Raw configuration uses the same existing runner constructor after materialization.
    return profile,manifests


def native_configs(root, output, plan):
    from downstream_eval.sgb import runner
    cfg=execution_config(root,output,plan)
    values={}
    for label in ORDER:
        raw=runner.trial_config(output,label,'paid',cfg)
        raw['extra_instruction_paths']=[str(Path(root)/plan['task_path']/'runtime-note.md'),str(Path(root)/NOTE)]
        from ..corrected_skill.readonly import configure
        values[label]=configure(raw,Path(output)/'staged'/CONDITIONS[label],
                                Path(output)/'mounts'/(CONDITIONS[label]+'.json'))
    return values


def fairness(configs):
    # Only the trial identity, stage path and manifest path may differ.
    reduced=[]
    for label in ORDER:
        c=json.loads(json.dumps(configs[label]))
        require(c['trial_name'].endswith('-'+label.lower()),'trial config label')
        c.pop('trial_name')
        require(c['agent']['skills']==[] and c['agent']['kwargs']['skills_dir']=='/harbor/skills',
                'native upload must be empty for readonly discovery')
        # Compare overlay contents, normalizing only the approved treatment source.
        overlay=read(c['environment']['extra_docker_compose'][-1])
        mount=overlay['services']['main']['volumes'][0]
        require(mount['target']=='/harbor/skills' and mount['read_only'] is True
                and mount['type']=='bind' and mount['bind']=={'propagation':'rprivate','create_host_path':False},
                'readonly overlay policy')
        mount['source']='<treatment>'
        c['environment']['extra_docker_compose'][-1]=overlay
        c['agent']['kwargs']['p1_manifest']='<trial manifest>'
        reduced.append(c)
    require(all(c==reduced[0] for c in reduced),'A/B common configuration differs')
    return identity(reduced[0])


def initialize_ledger(root, output):
    """Only after human authorization. Exclusive create; never reset a database."""
    output=Path(output); p=require_authorized(root,output)
    require(os.name!='nt','initialize production native paths in the pinned Linux controller')
    require(not (output/'budget.sqlite3').exists() and not (output/'profile.json').exists(),'already initialized')
    native_files(root,output,p,write=True)
    configs=native_configs(root,output,p)
    common=fairness(configs)
    for label,c in configs.items(): create_json(output/'configs'/(label+'.json'),c)
    create_json(output/'fairness.json',{'status':'PASS','common_identity':common})
    frozen=dict(p['frozen'])
    for name in ['plan.json','authorization.json','offline_acceptance.json','profile.json',
                 'mounts/OriginalSkill.json','mounts/CorrectedSkill.json',*('manifests/'+x+'.json' for x in ORDER),
                 *('configs/'+x+'.json' for x in ORDER)]:
        frozen[(output/name).relative_to(root).as_posix()]=sha256(output/name)
    for condition,files in p['files'].items():
        for rel,d in files.items(): frozen[(output/'staged'/condition/rel).relative_to(root).as_posix()]=d
    create_json(output/'execution_manifest.json',frozen)
    policy=ledger_policy(root,output,p,frozen)
    Ledger.create(output/'budget.sqlite3',policy)
    return {'status':'INITIALIZED_NOT_STARTED','common_identity':common,'model_calls':0}


def ledger_policy(root,output,plan,frozen):
    return {'scope':plan['scope'],'order':ORDER,'budget':plan['budget'],'global_limit':36,'per_trial_limit':6,
            'authorization_id':plan['authorization_id'],'content_binding_id':plan['content_binding_id'],
            'trials':{x:'cs-'+plan['experiment_id']+'-'+x.lower() for x in ORDER},
            'files':{str(inside(root,k)):v for k,v in frozen.items()}}


def admission(root, output, label=None):
    from downstream_eval.sgb import runner
    p=require_authorized(root,output)
    require(Path(output,'budget.sqlite3').is_file(),'independent ledger absent')
    runner.verify_frozen(root,output)
    configs=native_configs(root,output,p)
    fairness(configs)
    require(all(read(Path(output)/'configs'/(x+'.json'))==configs[x] for x in ORDER),'native config changed')
    ledger=Ledger(Path(output)/'budget.sqlite3')
    with ledger.transaction() as db:
        require(ledger.policy(db)==ledger_policy(root,Path(output),p,read(Path(output)/'execution_manifest.json')),
                'ledger or trial authorization scope')
    if label is not None: require(label in ORDER,'unknown trial')
    return p,ledger,configs


def validate_grant(plan, grant):
    expected=authorization_request(plan)
    require({k:v for k,v in grant.items() if k not in ('approval_evidence','offline_acceptance_sha256')}==dict(expected,status='AUTHORIZED'),
            'wrong experiment or authorization binding')


def validate_acceptance(output, plan, evidence):
    require(evidence.get('acceptance_contract')=='corrected-skill-zero-model-v3'
            and evidence.get('experiment_id')==plan['experiment_id']
            and evidence.get('plan_file_sha256')==sha256(Path(output)/'plan.json')
            and evidence.get('tested_files')==plan['frozen'], 'stale or unbound offline acceptance')
    require(all('test_corrected_skill_live_admission.LiveAdmissionTests.'+name in evidence.get('passed',[]) for name in (
        'test_full_gate_once_live_checks_every_time', 'test_frozen_change_is_rejected',
        'test_approval_change_is_rejected', 'test_halt_and_bad_lease_are_rejected',
        'test_policy_or_owner_change_is_rejected')), 'live admission regression evidence absent')
    required=['test_%02d_' % n for n in range(1,11)]
    passed=evidence.get('passed',[])
    runtime_required=(
        'ReadonlyTests.test_readonly_mount_source_permissions_and_submounts',
        'ReadonlyTests.test_probe_requires_EROFS_not_permissions_only',
        'ReadonlyTests.test_native_upload_is_empty_and_discovery_preserved',
        'DeadlineTests.test_preparation_observation_and_oracle_share_one_deadline',
        'DeadlineTests.test_late_success_is_unscored',
        'DeadlineTests.test_cleanup_failure_stays_unscored',
    )
    require(all('test_corrected_skill_runtime.'+name in passed for name in runtime_required),
            'readonly/deadline zero-model acceptance absent')
    require(evidence.get('status')=='PASS' and not evidence.get('failures')
            and not evidence.get('errors') and not evidence.get('skipped')
            and all(any(name.startswith('test_corrected_skill_r03.CorrectedSkillTests.'+prefix)
                        for name in passed) for prefix in required)
            and evidence.get('tests_run')==len(passed)
            and all(evidence.get(k)==0 for k in ('real_model_calls','native_terminus_runs','harbor_scoring_runs')),
            'required zero-model acceptance did not pass')


def record_acceptance(root, output, evidence_path):
    plan=validate_plan(root,output)
    evidence=read(evidence_path)
    validate_acceptance(output,plan,evidence)
    create_json(Path(output)/'offline_acceptance.json',evidence)
    return {'status':'OFFLINE_ACCEPTED_NOT_AUTHORIZED','model_calls':0,
            'acceptance_sha256':sha256(Path(output)/'offline_acceptance.json')}


def readiness(output,plan):
    path=Path(output)/'offline_acceptance.json'
    require(path.is_file(),'independent offline acceptance absent')
    validate_acceptance(output,plan,read(path))
    return sha256(path)
