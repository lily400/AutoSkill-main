"""Read-only admission for skill-use-v1; never creates grants, budgets or Trials."""
import os
import json
from pathlib import Path

from degradation_lab.io import inside, inventory, read, sha256
from downstream_eval.integration.request_budget import BudgetStop, Ledger
from downstream_eval.integration.skill_use import PROTOCOL
from .corrected_skill.readonly import overlay, configure

AUTH_CONTRACT = 'skill-use-v1-exact-experiment'
AGENT = 'downstream_eval.integration.skill_use_agent:SkillUseTerminus2'


def require(value, reason):
    if not value:
        raise BudgetStop(PROTOCOL + ': ' + reason)


def approval_request(contract_path):
    plan = read(contract_path)
    return {'authorization_contract':AUTH_CONTRACT, 'protocol_id':PROTOCOL,
        'experiment_id':plan['experiment_id'], 'contract_sha256':sha256(contract_path)}


def configure_trial(raw, stage, overlay_path):
    """Use the existing readonly mount; never upload into it during Harbor setup."""
    raw = configure(raw, stage, overlay_path)
    raw['agent']['import_path'] = AGENT
    return raw


def source_identity(gate, task, case_id):
    """Existing Gate schemas bind task ID, task key, or an explicit case identity."""
    expected={'task_id':task['task_id'],'task_key':task['task_key'],'case_id':case_id}
    comparisons=[gate[k]==v for k,v in expected.items() if k in gate]
    requested=gate.get('requested_generation',{})
    if 'case_id' in requested:comparisons.append(requested['case_id']==case_id)
    return bool(comparisons) and all(comparisons)


def verify_origin(root, origin, task_id, task_path):
    """Same real source/bank/generation Gate used by the historical contracts."""
    from degradation_lab.runner import ExperimentRunner
    from degradation_lab.skillbank import SkillBank
    from .pilot import load_binding
    task = load_binding(root, task_id)
    require(inside(root,task['task_path'])==Path(task_path).resolve(),'real task path binding')
    binding = SkillBank(root).binding(origin['binding_id'], task_key=task['task_key'])
    require(binding['snapshot_id']==origin['snapshot_id'] and
            binding['generator_run_id']==origin['generator_run_id'] and not binding['accept_legacy'],
            'source bank identity')
    run = root/'runs/gen/sgb'/binding['generator_case_id']/binding['condition_id']/binding['generator_run_id']
    saved = read(run/'case.json')
    bundle, _, _, config = ExperimentRunner(root).resolve(binding['generator_case_id'],binding['condition_id'],
        generation_config=saved['generation_config'], authorization=saved['execution_gate'])
    gate_path = inside(root,saved['execution_gate']); gate = read(gate_path)
    request = gate['requested_generation']
    require(bundle['case']==saved and gate['status']=='PASS' and
            gate['authorization_contract']=='exact-generation-v1' and
            request['authorization_status']=='AUTHORIZED' and request['run_id']==binding['generator_run_id'] and
            all(request[k]==config[k] for k in ('max_http_calls','max_observed_total_tokens')), 'real generation Gate')
    source_path = inside(root,read(root/'cases/sgb'/binding['generator_case_id']/'case.json')['execution_gate'])
    source=read(source_path)
    require(source['status']=='PASS' and source_identity(source,task,binding['generator_case_id']), 'real source Gate')
    result,invocation = read(run/'official_result.json'),read(run/'invocation.json')
    require(result['status']=='completed' and not result['errors'] and invocation['real_generation'] is True and
            invocation['execution_kind']=='official' and invocation['run_id']==binding['generator_run_id'],
            'completed admitted generation')
    return {str(p):sha256(p) for p in (gate_path,source_path)}


DEFAULT_PROTOCOL_CONFIG = 'configs/sgb/clean_pair_protocol.json'
ALLOWED_PROTOCOL_CONFIGS = frozenset((
    'configs/sgb/clean_pair_protocol.json',
    'configs/sgb/unified_controlled_protocol_v2.json',
))


def resolve_protocol_config(root, profile, plan=None):
    rel = (plan or {}).get('protocol_config') or profile.get('protocol_config') or DEFAULT_PROTOCOL_CONFIG
    require(rel in ALLOWED_PROTOCOL_CONFIGS, 'unsupported protocol config: ' + str(rel))
    if plan is not None and profile.get('protocol_config') != plan.get('protocol_config'):
        require(False, 'profile and plan protocol_config differ')
    path = inside(root, rel)
    return rel, path, read(path)


def expected_model_from_protocol(fixed):
    model = dict(fixed['model'])
    model.pop('endpoint', None)
    model.pop('expected_request_model', None)
    model.pop('expected_response_model', None)
    return model


class SkillUseAdmission:
    def __init__(self, root, profile_path, manifest_path, trial):
        from .runner import verify_frozen
        self.root = Path(root).resolve()
        self.output = Path(profile_path).resolve().parent
        require(self.output.is_relative_to(self.root),'output outside project')
        self.profile = read(profile_path)
        require(self.profile.get('protocol_id')==PROTOCOL,'new explicit skill-use-v1 profile required')
        contract_path = self.output/'skill_use_contract.json'
        self.contract = read(contract_path)
        plan = self.contract
        require(plan.get('protocol_id')==PROTOCOL and plan['experiment_id']==self.profile['experiment_id'] and
                plan['task_id']==self.profile['task_id'],'protocol/experiment/task identity')
        self.trial = trial
        self.label = next((k for k,v in plan['trials'].items() if v['trial_id']==trial),None)
        require(self.label is not None,'unknown Trial')
        self.row = plan['trials'][self.label]
        manifest_path = Path(manifest_path).resolve()
        self.manifest = read(manifest_path)
        require(manifest_path==inside(self.root,self.row['manifest_path']) and
                self.manifest['arm']==self.label and self.manifest['snapshot_id']==self.row['snapshot_id'],
                'Trial manifest/snapshot identity')
        require(self.profile['budget']==plan['budget'] and list(plan['trials'])==plan['order'] and
                len({r['trial_id'] for r in plan['trials'].values()})==len(plan['trials']), 'budget/Trial order')
        proto_rel, proto_path, fixed_protocol = resolve_protocol_config(self.root, self.profile, plan)
        limits = fixed_protocol['budget']
        require(plan['budget']==limits,'existing hard limits must remain unchanged')
        max_requests = plan['budget']['max_requests']
        require(type(max_requests) is int and max_requests > 0, 'positive max_requests required')
        require(plan['conditions']==self.profile['conditions'] and set(plan['conditions'])==set(plan['trials']) and
                set(plan['conditions'].values())<= {'NoSkill','OriginalSkill','ImprovedSkill'},'explicit conditions')
        hard=self.profile['hard_http_budget']
        require(type(plan['global_http_limit']) is int and 0<plan['global_http_limit']<=max_requests*len(plan['order']) and
                hard['global_limit']==plan['global_http_limit'] and hard['per_arm_limit']==max_requests and hard['order']==plan['order'] and
                Path(hard['database']).resolve()==self.output/'budget.sqlite3','budget ledger identity/limits')
        self.stage=Path(self.manifest['staged_root']).resolve()
        require(self.stage.is_relative_to(self.output/'staged') and self.stage.is_dir() and
                inventory(self.stage)==self.manifest['files'],'frozen staged package')
        require(not any(p.is_symlink() for p in self.stage.rglob('*')),'package symlink')
        if plan['conditions'][self.label]=='NoSkill':
            require(not self.manifest['files'] and not self.manifest['metadata'],'NoSkill must be empty')
        verify_frozen(self.root,self.output)
        frozen=read(self.output/'execution_manifest.json')
        self.files={str(inside(self.root,p)):h for p,h in frozen.items()}
        # The proof binds the complete new contract; old CorrectedSkill grants cannot match.
        expected=approval_request(contract_path)
        grant_path=self.output/'authorization.json';grant=read(grant_path)
        require({k:v for k,v in grant.items() if k!='approval_evidence'}==dict(expected,status='AUTHORIZED'),
                'exact new human authorization required')
        proof=grant['approval_evidence'];proof_path=inside(self.root,proof['path'])
        require(sha256(proof_path)==proof['sha256'] and read(proof_path)==dict(expected,status='HUMAN_APPROVED'),
                'human approval proof')
        self.config=read(inside(self.root,self.row['config_path']))
        config=self.config; agent=config['agent']; kwargs=agent['kwargs']
        require(config['trial_name']==trial and agent['import_path']==AGENT and agent['skills']==[] and
                kwargs['skills_dir']=='/harbor/skills' and kwargs['p1_mode']=='paid' and
                Path(kwargs['p1_profile']).resolve()==Path(profile_path).resolve() and
                Path(kwargs['p1_manifest']).resolve()==manifest_path,'native adapter/config binding')
        overlay_path=inside(self.root,self.row['readonly_overlay'])
        require(read(overlay_path)==overlay(self.stage) and str(overlay_path) in config['environment']['extra_docker_compose'],
                'readonly overlay')
        network=self.root/'downstream_eval/integration/network-none.yaml'
        require(str(network) in config['environment']['extra_docker_compose'],'network isolation overlay')
        configs={k:read(inside(self.root,v['config_path'])) for k,v in plan['trials'].items()}
        validate_configs(self.root,self.profile,configs,plan)
        needed=[Path(profile_path).resolve(),manifest_path,contract_path,grant_path,proof_path,
            inside(self.root,self.row['config_path']),overlay_path,network,proto_path]
        task_path=Path(config['task']['path']).resolve()
        require(task_path.is_relative_to(self.root) and task_path.name==plan['task_id'],'task path identity')
        needed += [task_path/p for p in inventory(task_path)]
        needed += [self.stage/p for p in self.manifest['files']]
        needed += [self.root/p for p in ('downstream_eval/integration/skill_use.py',
            'downstream_eval/integration/skill_use_agent.py','downstream_eval/sgb/skill_use.py',
            'downstream_eval/integration/p1_observer.py','downstream_eval/integration/request_budget.py',
            'downstream_eval/integration/mount_admission.py','downstream_eval/integration/terminus_compat.py',
            'downstream_eval/sgb/task_adapters/audited/agent.py','downstream_eval/sgb/task_adapters/scrapy041/agent.py',
            'downstream_eval/integration/skill_install.py','downstream_eval/integration/network_isolation.py',
            'downstream_eval/integration/network_probe.py','downstream_eval/sgb/runner.py',
            'downstream_eval/sgb/corrected_skill/guard.py','downstream_eval/sgb/corrected_skill/hooks.py',
            'downstream_eval/sgb/corrected_skill/readonly.py')]
        for p in needed:require(self.files.get(str(p))==sha256(p),'unfrozen execution dependency: '+str(p))
        gate_files=verify_origin(self.root,self.row['origin'],plan['task_id'],task_path)
        require(all(self.files.get(p)==h for p,h in gate_files.items()),'unfrozen real Gates')
        approved={str(inside(self.root,p)):h for p,h in plan['inputs'].items()}
        # Grant/proof/contract cannot hash themselves. All execution inputs can,
        # and must be bound before the human approves this exact contract.
        required_inputs=[p for p in needed if p not in (contract_path,grant_path,proof_path)]
        require(all(approved.get(str(p))==sha256(p) for p in required_inputs) and
                all(approved.get(p)==h for p,h in gate_files.items()) and
                all(self.files.get(p)==h for p,h in approved.items()),
                'human approval does not bind these execution inputs')
        self.ledger=Ledger(self.output/'budget.sqlite3')
        with self.ledger.transaction() as db:
            policy=self.ledger.policy(db)
        expected_policy={'scope':PROTOCOL+'/'+plan['task_id']+'/'+plan['experiment_id'],
            'order':plan['order'],'budget':plan['budget'],'per_trial_limit':max_requests,'global_limit':plan['global_http_limit'],
            'trials':{k:v['trial_id'] for k,v in plan['trials'].items()},'files':self.files}
        if 'endpoint' in policy:
            expected_endpoint = fixed_protocol['model'].get('endpoint')
            require(expected_endpoint and policy['endpoint'] == expected_endpoint, 'persistent ledger endpoint differs')
            expected_policy['endpoint'] = expected_endpoint
        if 'expected_request_model' in policy:
            expected_req_model = fixed_protocol['model'].get('expected_request_model')
            require(expected_req_model and policy['expected_request_model'] == expected_req_model,
                    'persistent ledger expected_request_model differs')
            expected_policy['expected_request_model'] = expected_req_model
        if 'expected_response_model' in policy:
            expected_resp_model = fixed_protocol['model'].get('expected_response_model')
            require(expected_resp_model and policy['expected_response_model'] == expected_resp_model,
                    'persistent ledger expected_response_model differs')
            expected_policy['expected_response_model'] = expected_resp_model
        require(policy==expected_policy,'persistent ledger contract differs')
        self.expected_policy=expected_policy

    def __call__(self):
        # Revalidate after the full original Gate; never create or reset a ledger.
        with self.ledger.transaction() as db:
            require(self.ledger.policy(db)==self.expected_policy,'live policy changed')
            self.ledger.check_parent(self.expected_policy)
            require(not db.execute('SELECT halt FROM policy').fetchone()[0],'live experiment stopped')
            row=self.ledger.owner(db,self.label,self.trial,os.environ.get('P1_BUDGET_LEASE',''),attached=False)
            require(row['pid'] in (None,os.getpid()),'Trial process owner')
        for path,h in self.files.items():require(sha256(path)==h,'live frozen file changed: '+path)
        return self.ledger

def validate_configs(root, profile, configs, plan, *, offline_validation=False):
    """Compare every frozen condition, normalizing only explicit treatment paths."""
    root=Path(root)
    require(profile['protocol_id']==PROTOCOL and set(configs)==set(plan['trials']),'generic protocol/config set')
    _, _, fixed = resolve_protocol_config(root, profile, plan)
    expected_model=expected_model_from_protocol(fixed);mode='paid'
    if offline_validation:
        from downstream_eval.integration.offline_http import BASE_URL
        require(profile.get('run_kind')=='offline_validation','offline config identity')
        expected_model=dict(expected_model,base_url=BASE_URL,api_key_environment_variable='SKILL_USE_OFFLINE_KEY')
        mode='offline_validation'
    else:
        require(profile.get('run_kind')!='offline_validation','offline profile cannot enter paid validation')
    require(profile['model']==expected_model and profile['budget']==fixed['budget'],'existing model/budget controls')
    seeded = plan.get('kind') == 'cd' or (offline_validation and profile.get('cd_preflight') is True)
    if seeded:
        seeds = {}
        for label, row in plan['trials'].items():
            require(len(label)==4 and label[:1]=='P' and label[1:3].isdigit() and label[3] in 'CD'
                    and type(row.get('pair_seed')) is int and 0 < row['pair_seed'] < 2**31,
                    'invalid C/D pair identity or seed')
            seeds.setdefault(label[:3], {})[label[3]] = row['pair_seed']
        require(all(set(pair)=={'C','D'} and len(set(pair.values()))==1 for pair in seeds.values()),
                'C/D pair seeds differ')
    identities=[]
    for label,raw in configs.items():
        value=json.loads(json.dumps(raw)); row=plan['trials'][label]
        require(value['trial_name']==row['trial_id'],'native trial name')
        agent=value['agent'];kw=agent['kwargs'];env=value['environment'];b=profile['budget'];m=profile['model']
        require(agent['import_path']==AGENT and agent.get('skills')==[] and kw.get('skills_dir')=='/harbor/skills',
                'one generic adapter and readonly installation')
        require(all(agent.get(k)==v for k,v in {'model_name':m['name'],'model_base_url':m['base_url'],
            'model_api_format':m['api_format'],'override_timeout_sec':b['agent_timeout_sec'],
            'override_setup_timeout_sec':b['setup_timeout_sec']}.items()),'native model/timeouts')
        llm_limits={'max_completion_tokens':b['max_completion_tokens_per_request'],
                    'num_retries':0,'timeout':b['request_timeout_sec']}
        if seeded:
            llm_limits['seed']=row['pair_seed']
        require(kw.get('p1_mode')==mode and kw.get('max_turns')==b['max_requests'] and
            kw.get('temperature')==m['temperature'] and kw.get('reasoning_effort')==m['reasoning_effort'] and
            kw.get('enable_summarize') is False and kw.get('llm_call_kwargs')==llm_limits,
            'native sampling/context/retries')
        if seeded:
            del kw['llm_call_kwargs']['seed']
        mount=inside(root,row['readonly_overlay']);manifest=read(inside(root,row['manifest_path']))
        expected_mount=overlay(Path(manifest['staged_root']))
        if offline_validation:expected_mount['services']['main']['pull_policy']='never'
        require(read(mount)==expected_mount,'per-condition readonly source')
        required_env={'type':'docker','delete':False,'kwargs':{'enable_environment_dir_upload':False},
            'extra_docker_compose':[str(root/'downstream_eval/integration/network-none.yaml'),str(mount)]}
        # Harbor model_dump includes these benign defaults. Unknown overrides,
        # extra hosts, additional mounts or changed defaults still fail closed.
        defaults={'force_build':False,'stream':False,'cpu_enforcement_policy':'auto',
            'memory_enforcement_policy':'auto','extra_allowed_hosts':[],'env':{},'mounts':None,'import_path':None,
            'override_cpus':None,'override_memory_mb':None,'override_storage_mb':None,
            'override_gpus':None,'override_tpu':None}
        require(all(env.get(k)==v for k,v in required_env.items()) and
            all(k in defaults and v==defaults[k] for k,v in env.items() if k not in required_env) and
            value.get('verifier',{}).get('disable') is True,'native network/isolation/independent verifier')
        require(all(value.get(k) in (None,1) for k in ('timeout_multiplier','agent_timeout_multiplier',
            'verifier_timeout_multiplier','agent_setup_timeout_multiplier','environment_build_timeout_multiplier')) and
            value.get('install_only',False) is False and value.get('source_trial') is None and
            value.get('user_agent') is None and agent.get('load_trajectory') is None,
            'fresh Trial and unchanged effective timeout limits')
        require(Path(kw['p1_manifest']).resolve()==inside(root,row['manifest_path']), 'per-condition manifest')
        value.pop('trial_name');kw['p1_manifest']='<trial manifest>'
        value['environment']['extra_docker_compose'][-1]='<readonly treatment mount>'
        identities.append(json.dumps(value,sort_keys=True))
    require(len(set(identities))==1,'conditions differ outside Skill treatment and Trial identity')
    return {'protocol_id':PROTOCOL,'identical_common_configuration':True}


def execute(root, output, config=None, *, run_trial, grade=None, exposure=None, task_success=None,
            native_config=None, run_kind='paid', provider_factory=None):
    """Opt-in coordinator bridge; original lifecycle, scorer and persistent meter.

    Call only with a newly approved, frozen contract and initialized ledger.
    No prepare/authorize/reset operation is performed here.
    """
    if run_kind == 'offline_validation':
        require(config is None and grade is None and exposure is None and task_success is None and
                native_config is None and provider_factory is not None,'offline execution forbids paid config/Oracle callbacks')
        from .offline_validation import execute as offline_execute
        return offline_execute(root,output,run_trial=run_trial,provider_factory=provider_factory)
    require(run_kind=='paid' and provider_factory is None,'explicit paid/offline entry required')
    from unittest.mock import patch
    from . import runner, protocol
    from degradation_lab.io import write
    root,output=Path(root).resolve(),Path(output).resolve()
    plan=read(output/'skill_use_contract.json')
    admissions={k:SkillUseAdmission(root,output/'profile.json',inside(root,r['manifest_path']),r['trial_id'])
                for k,r in plan['trials'].items()}
    require(config.agent_import_path==AGENT and config.conditions==plan['conditions'] and
            config.budget_scope==PROTOCOL+'/'+plan['task_id']+'/'+plan['experiment_id'], 'coordinator identity')
    if native_config is None:
        from harbor.models.trial.config import TrialConfig
        native_config=TrialConfig.model_validate
    def configure(out,label,mode,cfg):
        require(Path(out)==output and mode=='paid','frozen native execution only')
        return native_config(admissions[label].config)
    def validate(r,p,configs):
        require(Path(r)==root and p==admissions[next(iter(admissions))].profile,'coordinator profile')
        return validate_configs(r,p,configs,plan)
    scores={}
    def grade_bound(trial,destination):
        value=grade(trial,destination)
        scores[trial.paths.trial_dir.name]=(value,Path(destination))
        return value
    def audit_bound(trial,out,label):
        from downstream_eval.integration.skill_use import bind_score
        guard=trial.agent._skill_use
        require(guard.identity=={'experiment_id':plan['experiment_id'],'trial_id':plan['trials'][label]['trial_id'],
                'snapshot_id':plan['trials'][label]['snapshot_id']},'final audit identity')
        score,score_dir=scores[trial.paths.trial_dir.name]
        candidate=getattr(trial,'_scrapy041_export',(None,None))[0]
        result=bind_score(guard,candidate,score_dir,score)
        write(Path(out)/'outcomes'/label/'skill_use_v1.json',result)
        old=exposure(trial,out,label)
        old['model_body_exposed_ids']=[r['skill_id'] for r in result['skills'] if r['delivery_status']=='FULL_DELIVERED']
        return old
    # This invocation dispatches v1 to its own strict validator; the historical
    # Clean validator and all old execution paths remain byte-for-byte unchanged.
    with patch.object(protocol,'validate',validate):
        return runner.execute_batch(root,output,config,run_trial=run_trial,grade=grade_bound,
            exposure=audit_bound,task_success=task_success,configure_trial=configure)
