"""Frozen, local-only skill-use-v1 validation; never creates a paid grant."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import re
import shutil

from degradation_lab.io import inventory, sha256, write
from downstream_eval.integration.request_budget import BudgetStop, Ledger
from downstream_eval.integration.offline_http import BASE_URL, controller_network, session
from downstream_eval.integration.skill_use import PROTOCOL, strict_json
from .skill_use import AGENT, require, verify_origin, validate_configs
from .corrected_skill.readonly import overlay

KIND = 'offline_validation'
SCHEMA = 'skill-use-offline-validation'
FAKE_KEY = 'OFFLINE_VALIDATION_ONLY'


def read(path):
    return strict_json(Path(path).read_text(encoding='utf-8'))


def analysis_output(path):
    path = Path(path).resolve()
    base = Path(r'D:\ASdoc') if os.name == 'nt' else Path('/run/desktop/mnt/host/d/ASdoc')
    require(path.is_relative_to(base) and path != base, 'offline output must be inside the analysis workspace')
    require(not any(p.is_symlink() for p in (path, *path.parents)), 'offline output symlink')
    return path


def runtime_files(root, task):
    names = ('integration/skill_use.py','integration/skill_use_agent.py','integration/offline_http.py',
        'integration/request_budget.py','integration/p1_observer.py','integration/model_connectivity.py',
        'integration/terminus_compat.py','integration/skill_install.py','integration/mount_admission.py',
        'integration/network_isolation.py','integration/network_probe.py','integration/network-none.yaml',
        'sgb/skill_use.py','sgb/offline_validation.py','sgb/runner.py',
        'sgb/task_adapters/audited/agent.py','sgb/task_adapters/scrapy041/agent.py',
        'sgb/corrected_skill/guard.py','sgb/corrected_skill/hooks.py','sgb/corrected_skill/readonly.py')
    paths = [root/'downstream_eval'/name for name in names]
    paths += [root/'configs/sgb/clean_pair_protocol.json',root/'tests/test_skill_use_offline_e2e.py',root/'tests/verify_skill_use_offline_e2e.py']
    paths += [task/name for name in inventory(task)]
    lock = read(root/'downstream_eval/configs/runner.lock.json')
    paths += [root/lock['external_source']/name for name in lock['source_files']]
    return paths


def snapshot(label, files, metadata):
    raw = json.dumps({'label':label,'files':files,'metadata':metadata}, sort_keys=True).encode()
    return 'offline-snapshot-' + hashlib.sha256(raw).hexdigest()


def prepare(root, output, validation_id, task_id, trials, provider_id, script):
    """Create ONLY new offline inputs and a Fake Ledger in a new analysis directory.

    Each trial specifies condition, origin (a real admitted bank), and skill_ids.
    The script is a frozen test-response specification, not executable model output.
    """
    from .pilot import load_binding
    from degradation_lab.skillbank import SkillBank
    root = Path(root).resolve(); output = analysis_output(output)
    require(re.fullmatch(r'ov-[a-z0-9-]+', validation_id), 'offline validation ID required')
    require(isinstance(provider_id,str) and provider_id.startswith('OFFLINE_'), 'explicit Fake Provider ID required')
    require(trials and all(re.fullmatch(r'[A-Za-z0-9_-]+', k) for k in trials), 'safe offline Trial labels')
    task = load_binding(root,task_id); task_path = (root/task['task_path']).resolve()
    gates = {}; packages = {}
    for label,row in trials.items():
        gates.update(verify_origin(root,row['origin'],task_id,task_path))
        packages[label] = SkillBank(root).packages(row['origin']['binding_id'],task_key=task['task_key'])
        require(row['condition'] in ('NoSkill','OriginalSkill','ImprovedSkill') and
                isinstance(row['skill_ids'],list) and len(set(row['skill_ids']))==len(row['skill_ids']) and
                set(row['skill_ids']) <= set(packages[label]), 'offline condition or package selection')
        require((not row['skill_ids']) == (row['condition']=='NoSkill'), 'empty bank only for NoSkill')
    output.mkdir(parents=True,exist_ok=False)
    fixed = read(root/'configs/sgb/clean_pair_protocol.json')
    write(output/'configs/sgb/clean_pair_protocol.json',fixed)
    network = output/'downstream_eval/integration/network-none.yaml';network.parent.mkdir(parents=True)
    network.write_bytes((root/'downstream_eval/integration/network-none.yaml').read_bytes())
    write(output/'fake_responses.json',script)
    model = dict(fixed['model'],base_url=BASE_URL,api_key_environment_variable='SKILL_USE_OFFLINE_KEY')
    conditions = {k:v['condition'] for k,v in trials.items()}
    profile = {'run_kind':KIND,'protocol_id':PROTOCOL,'experiment_id':validation_id,'task_id':task_id,
        'model':model,'budget':fixed['budget'],'conditions':conditions,'price_usd_per_million_tokens':None,
        'frozen_agent_image_id':read(task_path/'runtime.lock.json')['agent_image_id']}
    write(output/'profile.json',profile)
    rows = {};configs = {};sources = []
    for label,row in trials.items():
        stage = output/'staged'/label;stage.mkdir(parents=True)
        metadata = {}
        for sid in row['skill_ids']:
            package = packages[label][sid]
            require(not any(p.is_symlink() for p in package['path'].parent.rglob('*')), 'source symlink')
            shutil.copytree(package['path'].parent,stage/sid)
            require(inventory(stage/sid)==package['files'],'offline copy changed source bytes')
            metadata[sid]=package['metadata']
            sources += [package['path'].parent/p for p in package['files']]
        files=inventory(stage);tid=validation_id+'-'+label.lower()
        manifest=output/'manifests'/(label+'.json');mount=output/'mounts'/(label+'.json')
        sm={'run_kind':KIND,'arm':label,'generator_run_id':row['origin']['generator_run_id'],
            'staged_root':str(stage),'snapshot_id':snapshot(label,files,metadata),'files':files,
            'metadata':metadata,'dependencies':{}}
        write(manifest,sm)
        ro=overlay(stage);ro['services']['main']['pull_policy']='never';write(mount,ro)
        b=profile['budget']
        raw={'trial_name':tid,'trials_dir':str(output/'trials'),'task':{'path':str(task_path)},
            'verifier':{'disable':True},'agent':{'import_path':AGENT,'skills':[],
             'model_name':model['name'],'model_base_url':BASE_URL,'model_api_format':model['api_format'],
             'override_timeout_sec':b['agent_timeout_sec'],'override_setup_timeout_sec':b['setup_timeout_sec'],
             'kwargs':{'p1_mode':KIND,'p1_profile':str(output/'profile.json'),'p1_manifest':str(manifest),
                'skills_dir':'/harbor/skills','max_turns':b['max_requests'],'temperature':0,'reasoning_effort':'none',
                'enable_summarize':False,'proactive_summarization_threshold':0,'store_all_messages':True,
                'record_terminal_session':False,'tmux_pane_width':160,'tmux_pane_height':40,
                'llm_kwargs':{'api_key':FAKE_KEY},'llm_call_kwargs':{
                    'max_completion_tokens':b['max_completion_tokens_per_request'],'num_retries':0,'timeout':b['request_timeout_sec']}}},
            'environment':{'type':'docker','delete':False,'force_build':False,
                'kwargs':{'enable_environment_dir_upload':False},'extra_docker_compose':[str(network),str(mount)]}}
        config=output/'configs'/(label+'.json');write(config,raw);configs[label]=raw
        rows[label]={'trial_id':tid,'condition':row['condition'],'origin':row['origin'],
            'snapshot_id':sm['snapshot_id'],'manifest_path':manifest.relative_to(output).as_posix(),
            'config_path':config.relative_to(output).as_posix(),'readonly_overlay':mount.relative_to(output).as_posix()}
    needed=runtime_files(root,task_path)+sources+[Path(p) for p in gates]
    needed += [output/p for p in inventory(output)]
    inputs={str(p.resolve()):sha256(p) for p in needed}
    document={'schema':SCHEMA,'version':1,'run_kind':KIND,'protocol_id':PROTOCOL,'validation_id':validation_id,
        'task_id':task_id,'task_path':str(task_path),'output_root':str(output),'network_mode':'none',
        'allow_real_model':False,'allow_oracle':False,'provider':{'id':provider_id,'base_url':BASE_URL,
            'transport':'httpx.MockTransport','script_path':str(output/'fake_responses.json'),
            'script_sha256':sha256(output/'fake_responses.json')},
        'budget':fixed['budget'],'trials':rows,'order':list(rows),'inputs':inputs}
    validate_configs(output,profile,configs,document,offline_validation=True)
    write(output/'offline_manifest.json',document)
    proof={'schema':'skill-use-offline-proof','version':1,'run_kind':KIND,
        'manifest_sha256':sha256(output/'offline_manifest.json')}
    write(output/'offline_validation.proof.json',proof)
    frozen=dict(inputs)
    frozen[str(output/'offline_manifest.json')]=sha256(output/'offline_manifest.json')
    frozen[str(output/'offline_validation.proof.json')]=sha256(output/'offline_validation.proof.json')
    max_req=fixed['budget']['max_requests']
    policy={'scope':KIND+'/'+task_id+'/'+validation_id,'run_kind':KIND,'order':list(rows),
        'budget':fixed['budget'],'per_trial_limit':max_req,'global_limit':max_req*len(rows),
        'trials':{k:v['trial_id'] for k,v in rows.items()},'files':frozen}
    Ledger.create(output/'fake_budget.sqlite3',policy)
    return output/'offline_manifest.json'


class OfflineValidationAdmission:
    def __init__(self, root, manifest_path, output_root, label):
        self.root=Path(root).resolve();self.output=analysis_output(output_root)
        self.manifest_path=Path(manifest_path).resolve()
        require(self.manifest_path==self.output/'offline_manifest.json','offline manifest/output binding')
        proof_path=self.output/'offline_validation.proof.json';proof=read(proof_path)
        require(proof=={'schema':'skill-use-offline-proof','version':1,'run_kind':KIND,
            'manifest_sha256':sha256(self.manifest_path)},'invalid or changed offline proof/manifest')
        d=self.document=read(self.manifest_path)
        require(set(d)=={'schema','version','run_kind','protocol_id','validation_id','task_id','task_path',
            'output_root','network_mode','allow_real_model','allow_oracle','provider','budget','trials','order','inputs'},
            'offline manifest schema fields')
        require(d['schema']==SCHEMA and type(d['version']) is int and d['version']==1 and d['run_kind']==KIND and
            d['protocol_id']==PROTOCOL and re.fullmatch(r'ov-[a-z0-9-]+',d['validation_id']), 'offline identity/schema/version')
        require(d['output_root']==str(self.output) and d['network_mode']=='none' and d['allow_real_model'] is False and
            d['allow_oracle'] is False,'offline boundary or Oracle forbidden')
        provider=d['provider']
        require(set(provider)=={'id','base_url','transport','script_path','script_sha256'} and
            provider['id'].startswith('OFFLINE_') and provider['base_url']==BASE_URL and
            provider['transport']=='httpx.MockTransport' and provider['script_path']==str(self.output/'fake_responses.json') and
            provider['script_sha256']==sha256(provider['script_path']),'offline provider binding')
        require(label in d['trials'] and d['order']==list(d['trials']) and
            len({r['trial_id'] for r in d['trials'].values()})==len(d['trials']),'offline Trial set/order')
        self.label=label;self.row=d['trials'][label];self.trial=self.row['trial_id']
        require(self.trial==d['validation_id']+'-'+label.lower(),'offline Trial identity')
        self.profile=read(self.output/'profile.json')
        require(self.profile['run_kind']==KIND and self.profile['experiment_id']==d['validation_id'] and
            self.profile['task_id']==d['task_id'] and self.profile['budget']==d['budget'],'offline profile identity')
        def local(name):
            path=(self.output/name).resolve()
            require(not Path(name).is_absolute() and path.is_relative_to(self.output),'offline relative path escape')
            return path
        self.skill_manifest_path=local(self.row['manifest_path']);self.manifest=read(self.skill_manifest_path)
        self.stage=Path(self.manifest['staged_root']).resolve()
        require(self.stage==self.output/'staged'/label and self.manifest['run_kind']==KIND and
            self.manifest['arm']==label and self.manifest['snapshot_id']==self.row['snapshot_id'] and
            self.row['snapshot_id']==snapshot(label,self.manifest['files'],self.manifest['metadata']) and
            inventory(self.stage)==self.manifest['files'],'offline Skill snapshot binding')
        require(not any(p.is_symlink() for p in self.stage.rglob('*')),'offline Skill symlink')
        if self.row['condition']=='NoSkill':
            require(not self.manifest['files'] and not self.manifest['metadata'],'offline NoSkill bank must be empty')
        self.config=read(local(self.row['config_path']))
        task=Path(d['task_path']).resolve()
        gates=verify_origin(self.root,self.row['origin'],d['task_id'],task)
        from degradation_lab.skillbank import SkillBank
        from .pilot import load_binding
        binding=load_binding(self.root,d['task_id'])
        packages=SkillBank(self.root).packages(self.row['origin']['binding_id'],task_key=binding['task_key'])
        for sid,metadata in self.manifest['metadata'].items():
            require(sid in packages and metadata==packages[sid]['metadata'] and
                inventory(self.stage/sid)==packages[sid]['files'],'offline package differs from real frozen origin')
        configs={k:read(local(r['config_path'])) for k,r in d['trials'].items()}
        validate_configs(self.output,self.profile,configs,d,offline_validation=True)
        require(self.config['task']['path']==str(task) and self.config['trial_name']==self.trial and
            self.config['trials_dir']==str(self.output/'trials'),'offline task/output identity')
        for relative in ('configs/sgb/clean_pair_protocol.json','downstream_eval/integration/network-none.yaml'):
            require(sha256(self.output/relative)==sha256(self.root/relative),'offline copied policy differs')
        self.files=dict(d['inputs'])
        needed=runtime_files(self.root,task)+[Path(p) for p in gates]
        needed += [self.output/'profile.json',self.skill_manifest_path,local(self.row['config_path']),
            local(self.row['readonly_overlay']),self.output/'fake_responses.json',
            self.output/'configs/sgb/clean_pair_protocol.json',self.output/'downstream_eval/integration/network-none.yaml']
        needed += [self.stage/p for p in self.manifest['files']]
        require(all(self.files.get(str(p))==sha256(p) for p in needed),'unfrozen offline execution input')
        require(all(Path(p).is_absolute() and str(Path(p).resolve())==p and
            (Path(p).is_relative_to(self.root) or Path(p).is_relative_to(self.output)) for p in self.files),
            'offline frozen input path escape')
        self.files[str(self.manifest_path)]=sha256(self.manifest_path)
        self.files[str(proof_path)]=sha256(proof_path)
        max_req=d['budget']['max_requests']
        self.policy={'scope':KIND+'/'+d['task_id']+'/'+d['validation_id'],'run_kind':KIND,'order':d['order'],
            'budget':d['budget'],'per_trial_limit':max_req,'global_limit':max_req*len(d['trials']),
            'trials':{k:v['trial_id'] for k,v in d['trials'].items()},'files':self.files}
        ledger_path=self.output/'fake_budget.sqlite3'
        require(ledger_path.is_file() and not ledger_path.is_symlink() and ledger_path.resolve()==ledger_path,
                'offline ledger path binding')
        self.ledger=Ledger(ledger_path)
        with self.ledger.transaction() as db:
            require(self.ledger.policy(db)==self.policy,'offline Fake Ledger identity/policy')
        self.check_files()
        self.network=controller_network()

    def check_files(self):
        try:
            require(all(sha256(p)==h for p,h in self.files.items()),'offline frozen input changed')
        except OSError:
            raise BudgetStop('offline_validation: frozen input missing') from None

    def __call__(self):
        require(self.ledger.path==self.output/'fake_budget.sqlite3' and self.ledger.path.is_file() and
                not self.ledger.path.is_symlink() and self.ledger.path.resolve()==self.ledger.path,
                'offline live ledger path binding')
        self.check_files()
        with self.ledger.transaction() as db:
            require(self.ledger.policy(db)==self.policy,'offline live ledger policy changed')
            require(not db.execute('SELECT halt FROM policy').fetchone()[0],'offline ledger halted')
            row=self.ledger.owner(db,self.label,self.trial,os.environ.get('P1_BUDGET_LEASE',''),attached=False)
            require(row['pid'] in (None,os.getpid()),'offline process owner')
        return self.ledger

    def bind_agent(self, agent):
        self()
        require(Path(agent.options.p1_profile).resolve()==self.output/'profile.json' and
            Path(agent.options.p1_manifest).resolve()==self.skill_manifest_path and
            agent.logs_dir.resolve()==self.output/'trials'/self.trial/'agent' and
            agent.options.p1_mode==KIND,'offline native Agent identity')
        expected=dict(self.config['agent']['kwargs']);expected.pop('skills_dir')
        parsed=type(agent).parse_options(expected,{})
        require(agent.options.model_dump()==parsed.model_dump(),'offline Agent options differ from frozen config')
        require(agent.model_name==self.profile['model']['name'] and not agent._extra_env,
                'offline model or environment changed')


def execute(root, output, *, run_trial, provider_factory):
    """Offline branch of the generic entry: same native callbacks, no grade callback."""
    output=analysis_output(output);manifest=output/'offline_manifest.json'
    document=read(manifest);results=[]
    admissions={label:OfflineValidationAdmission(root,manifest,output,label) for label in document['order']}
    with (output/'offline_batch.started').open('x') as stream:
        stream.write('offline_validation only; single use; no paid authorization\n')
    previous=os.environ.get('P1_BUDGET_LEASE')
    try:
        for label,admission in admissions.items():
            lease=admission.ledger.begin(label,admission.trial);os.environ['P1_BUDGET_LEASE']=lease
            error=None;trial=None
            try:
                transport,provider_id=provider_factory(admission)
                with session(admission,transport,provider_id):
                    from harbor.models.trial.config import TrialConfig
                    trial,native=asyncio.run(run_trial(TrialConfig.model_validate(admission.config)))
                result={'label':label,'trial_id':admission.trial,'run_kind':KIND,'status':'PASS',
                    'provider_http_requests':0,'oracle_status':'UNSCORED','native':native}
            except BaseException as caught:
                error=caught
                result={'label':label,'trial_id':admission.trial,'run_kind':KIND,'status':'BLOCKED',
                    'provider_http_requests':0,'oracle_status':'UNSCORED','error_type':type(caught).__name__,'reason':str(caught)}
            if trial is not None:
                result['skill_use']=trial.agent._skill_use.outcome()
            proceed=admission.ledger.finish(label,admission.trial,lease,
                {'infra_ok':error is None,'task_success':False,'skill_read':False})
            result['ledger']=admission.ledger.snapshot();results.append(result)
            write(output/'offline_results.json',{'run_kind':KIND,'results':results})
            if not proceed:break
    finally:
        if previous is None:os.environ.pop('P1_BUDGET_LEASE',None)
        else:os.environ['P1_BUDGET_LEASE']=previous
    return results