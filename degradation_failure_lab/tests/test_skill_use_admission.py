"""Admission and native wiring tests; fake approvals are only in disposable fixtures."""
import ast
import asyncio
import copy
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import httpx
from degradation_lab.io import read,sha256,write,inventory
from downstream_eval.integration.request_budget import BudgetStop,Ledger
from downstream_eval.integration.skill_use import SkillUseGuard,SkillUseHooks,SkillUseTransport,bind_score,digest,join_chunks
from downstream_eval.sgb.skill_use import SkillUseAdmission,approval_request,configure_trial,validate_configs,execute,AGENT
from downstream_eval.sgb.corrected_skill.readonly import overlay
from downstream_eval.sgb.runner import ExecutionConfig
from test_skill_use import Fixture,FakeActor,body,chunk,BUDGET,ACTION,USAGE

LAB=Path(__file__).resolve().parents[1]


class AdmissionFixture:
    def __init__(self,root,conditions=None):
        self.root=Path(root);self.out=self.root/'runs/eval/sgb/offline-task/offline-skill-use'
        self.conditions=conditions or {'N1':'NoSkill','O1':'OriginalSkill','I1':'ImprovedSkill'}
        self.model=read(LAB/'configs/sgb/clean_pair_protocol.json')['model']
        self.profile=dict(protocol_id='skill-use-v1',task_id='offline-task',experiment_id='offline-skill-use',
            generator_run_id='offline-origin',conditions=self.conditions,arms=list(self.conditions.values()),
            trial_order=list(self.conditions),model=self.model,budget=BUDGET,
            hard_http_budget={'database':str(self.out/'budget.sqlite3'),'global_limit':len(self.conditions)*6,
                'per_arm_limit':6,'order':list(self.conditions)})
        self.plan=dict(protocol_id='skill-use-v1',experiment_id='offline-skill-use',task_id='offline-task',
            conditions=self.conditions,order=list(self.conditions),budget=BUDGET,global_http_limit=len(self.conditions)*6,trials={})
        self.configs={};self.manifests={}
        for label,condition in self.conditions.items():
            stage=self.out/'staged'/condition;stage.mkdir(parents=True)
            if condition!='NoSkill':
                (stage/'one').mkdir();(stage/'one/SKILL.md').write_bytes(body())
            manifest_path=self.out/'manifests'/(label+'.json');mount=self.out/'mounts'/(label+'.json')
            manifest={'arm':label,'generator_run_id':'offline-origin','staged_root':str(stage),'snapshot_id':'offline-'+label,
                'files':inventory(stage),'metadata':{} if condition=='NoSkill' else {'one':{'name':'one','description':'rules'}}}
            self.manifests[label]=manifest;write(manifest_path,manifest);write(mount,overlay(stage))
            raw={'trial_name':'offline-'+label.lower(),'trials_dir':str(self.out/'trials'),
                'task':{'path':str(self.root/'tasks/offline-task')},'verifier':{'disable':True},
                'agent':{'skills':[],'model_name':self.model['name'],'model_base_url':self.model['base_url'],
                    'model_api_format':self.model['api_format'],'override_timeout_sec':300,'override_setup_timeout_sec':90,
                    'kwargs':{'p1_mode':'paid','p1_profile':str(self.out/'profile.json'),'p1_manifest':str(manifest_path),
                        'max_turns':6,'temperature':0,'reasoning_effort':'none','enable_summarize':False,
                        'llm_call_kwargs':{'max_completion_tokens':2048,'num_retries':0,'timeout':45}}},
                'environment':{'type':'docker','delete':False,'kwargs':{'enable_environment_dir_upload':False},
                    'extra_docker_compose':[str(self.root/'downstream_eval/integration/network-none.yaml')]}}
            raw=configure_trial(raw,stage,mount);self.configs[label]=raw
            config_path=self.out/'configs'/(label+'.json');write(config_path,raw)
            self.plan['trials'][label]=dict(trial_id=raw['trial_name'],snapshot_id=manifest['snapshot_id'],
                manifest_path=manifest_path.relative_to(self.root).as_posix(),readonly_overlay=mount.relative_to(self.root).as_posix(),
                config_path=config_path.relative_to(self.root).as_posix(),origin={'offline_fixture_only':True})
        write(self.out/'profile.json',self.profile);write(self.out/'skill_use_contract.json',self.plan)
        deps=['integration/skill_use.py','integration/skill_use_agent.py','sgb/skill_use.py',
            'integration/p1_observer.py','integration/request_budget.py','integration/mount_admission.py',
            'integration/terminus_compat.py','sgb/corrected_skill/guard.py','sgb/corrected_skill/hooks.py',
            'sgb/corrected_skill/readonly.py','sgb/task_adapters/audited/agent.py','sgb/task_adapters/scrapy041/agent.py',
            'integration/skill_install.py','integration/network_isolation.py','integration/network_probe.py','sgb/runner.py',
            'integration/network-none.yaml']
        for dep in deps:
            p=self.root/'downstream_eval'/dep;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((LAB/'downstream_eval'/dep).read_bytes())
        write(self.root/'configs/sgb/clean_pair_protocol.json',read(LAB/'configs/sgb/clean_pair_protocol.json'))
        write(self.root/'tasks/offline-task/task.json',{'offline_fixture':True})
        write(self.root/'gates/offline_gate.json',{'status':'PASS','offline_fixture_only':True})
        self.plan['inputs']={p:h for p,h in inventory(self.root).items() if not p.endswith('/skill_use_contract.json')}
        write(self.out/'skill_use_contract.json',self.plan)
        expected=approval_request(self.out/'skill_use_contract.json')
        proof=self.out/'OFFLINE_FAKE_APPROVAL.json';write(proof,dict(expected,status='HUMAN_APPROVED'))
        write(self.out/'authorization.json',dict(expected,status='AUTHORIZED',approval_evidence={
            'path':proof.relative_to(self.root).as_posix(),'sha256':sha256(proof)}))
        self.freeze()
        frozen=read(self.out/'execution_manifest.json')
        self.policy={'scope':'skill-use-v1/offline-task/offline-skill-use','order':list(self.conditions),
            'budget':BUDGET,'per_trial_limit':6,'global_limit':6*len(self.conditions),
            'trials':{k:r['trial_id'] for k,r in self.plan['trials'].items()},
            'files':{str(self.root/p):h for p,h in frozen.items()}}
        self.ledger=Ledger.create(self.out/'budget.sqlite3',self.policy)

    def freeze(self):
        files={p.relative_to(self.root).as_posix():sha256(p) for p in self.root.rglob('*')
               if p.is_file() and p.name not in ('execution_manifest.json','budget.sqlite3')}
        write(self.out/'execution_manifest.json',files)
    def gates(self,*args):return {str(self.root/'gates/offline_gate.json'):sha256(self.root/'gates/offline_gate.json')}
    def admission(self,label='N1'):
        row=self.plan['trials'][label]
        return SkillUseAdmission(self.root,self.out/'profile.json',self.root/row['manifest_path'],row['trial_id'])


class SkillUseAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='skill-admission-',dir=os.environ.get('CORRECTED_SKILL_TEST_TMP'))
        self.addCleanup(self.tmp.cleanup);self.f=AdmissionFixture(self.tmp.name)
        self.gate=patch('downstream_eval.sgb.skill_use.verify_origin',side_effect=self.f.gates).start()
        self.addCleanup(patch.stopall)

    def test_31_frozen_admission_keeps_real_ledger_and_lease(self):
        f=self.f;a=f.admission();lease=f.ledger.begin('N1','offline-n1')
        with patch.dict(os.environ,{'P1_BUDGET_LEASE':lease}):self.assertIs(a(),a.ledger)
        self.assertTrue(self.gate.called)
        with patch.dict(os.environ,{'P1_BUDGET_LEASE':'wrong'}):
            with self.assertRaises(BudgetStop):a()
        self.assertEqual(f.ledger.snapshot()['attempts'],[])

    def test_32_wrong_experiment_and_old_authorization_fail(self):
        p=self.f.out/'authorization.json';value=read(p);value['experiment_id']='csm01e06';write(p,value);self.f.freeze()
        with self.assertRaises(BudgetStop):self.f.admission()

    def test_33_real_gate_failure_is_not_bypassed(self):
        self.gate.side_effect=BudgetStop('actual Gate refused')
        with self.assertRaises(BudgetStop):self.f.admission()
        self.assertFalse(self.f.ledger.snapshot()['attempts'])

    def test_34_changed_frozen_body_and_missing_ledger_fail(self):
        a=self.f.admission();p=self.f.out/'staged/OriginalSkill/one/SKILL.md';p.write_bytes(body()+b'changed')
        with self.assertRaises(ValueError):self.f.admission()
        self.f.ledger.path.unlink()
        with self.assertRaises(Exception):a()
        self.assertFalse(self.f.ledger.path.exists())

    def test_35_live_policy_change_fails(self):
        a=self.f.admission()
        with self.f.ledger.transaction() as db:db.execute('UPDATE policy SET data=?',(json.dumps(dict(self.f.policy,global_limit=999)),))
        with self.assertRaises(BudgetStop):a()

    def test_36_common_config_rejects_non_treatment_drift(self):
        f=self.f;validate_configs(f.root,f.profile,f.configs,f.plan)
        for key in ('max_turns','enable_summarize','temperature'):
            c=copy.deepcopy(f.configs);c['I1']['agent']['kwargs'][key]='changed'
            with self.subTest(field=key),self.assertRaises(BudgetStop):validate_configs(f.root,f.profile,c,f.plan)
        c=copy.deepcopy(f.configs);c['I1']['extra_instruction_paths']=['secret different instructions']
        with self.assertRaises(BudgetStop):validate_configs(f.root,f.profile,c,f.plan)

    def test_37_network_or_readonly_overlay_cannot_be_relaxed(self):
        f=self.f;c=copy.deepcopy(f.configs);c['N1']['environment']['extra_docker_compose']=[]
        with self.assertRaises(BudgetStop):validate_configs(f.root,f.profile,c,f.plan)
        p=f.root/f.plan['trials']['I1']['readonly_overlay'];v=read(p);v['services']['main']['volumes'][0]['read_only']=False;write(p,v)
        with self.assertRaises(BudgetStop):validate_configs(f.root,f.profile,f.configs,f.plan)

    def test_38_empty_resource_supported_with_exact_single_chunk(self):
        self.assertEqual(join_chunks([chunk('one/empty.txt',b'')],'one/empty.txt',0),b'')
        with self.assertRaises(ValueError):join_chunks([],'one/empty.txt',0)
        with self.assertRaises(ValueError):join_chunks([chunk('one/empty.txt',b'')]*2,'one/empty.txt',0)

    def test_39_native_adapter_inherits_all_audited_isolation_hooks(self):
        tree=ast.parse((LAB/'downstream_eval/integration/skill_use_agent.py').read_text(encoding='utf-8-sig'))
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='SkillUseTerminus2')
        self.assertEqual([n.id for n in cls.bases],['SkillUseHooks','AuditedTerminus2'])
        names={n.name for n in cls.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
        self.assertNotIn('setup',names)
        # Execute exactly the adapter class against a fake parent: no framework start/import.
        class Parent:
            async def run(self,instruction,environment,context):self.seen=instruction;return 'native-loop-result'
        fake_p1=SimpleNamespace(MeteredTransport=object())
        ns={'SkillUseHooks':SkillUseHooks,'AuditedTerminus2':Parent,'patch':patch,'p1_observer':fake_p1,
            'SkillUseTransport':SkillUseTransport,'SkillUseOptions':object}
        exec(compile(ast.Module(body=[cls],type_ignores=[]),'native-adapter-under-test','exec'),ns)
        agent=object.__new__(ns[cls.name]);agent.model_name='offline-model'
        events=[];agent._skill_use=SkillUseGuard({'experiment_id':'offline','trial_id':'t','snapshot_id':'s'},
            {},{},{},event=lambda name,**row:events.append(row),authorize=lambda:None)
        original=fake_p1.MeteredTransport
        with patch.dict('sys.modules',{'litellm':SimpleNamespace(token_counter=lambda **kw:1)}):
            self.assertEqual(asyncio.run(agent.run('task',None,None)),'native-loop-result')
        self.assertIs(fake_p1.MeteredTransport,original)
        self.assertIn(agent._skill_use.context,agent.seen)
        self.assertEqual(events[-1]['junit_result'],'UNSCORED')

    def test_40_score_binding_and_manual_application_are_separate(self):
        p=Path(self.tmp.name)/'extra';p.mkdir();f=Fixture(p);asyncio.run(f.read());asyncio.run(f.send(ACTION))
        candidate=p/'code.py';candidate.write_bytes(b'answer = 1\n');out=p/'oracle';out.mkdir()
        (out/'junit.xml').write_text('<testsuites><testsuite><testcase name="a"/></testsuite></testsuites>')
        score={'infra_ok':True,'candidate_sha256':sha256(candidate),'task_result':{'tests':1,'passed':1,'failed':0,'errors':0,'skipped':0}}
        result=bind_score(f.guard,candidate,out,score)
        self.assertEqual(result['junit_result']['status'],'SCORED');self.assertEqual(result['skills'][0]['application_status'],'UNKNOWN')
        review={'skill_id':'one','status':'APPLIED','reviewer':'manual fixture reviewer','source_evidence':'rule line 8',
            'code_location':'code.py:1','code_sha256':sha256(candidate)}
        self.assertEqual(bind_score(f.guard,candidate,out,score,[review])['skills'][0]['application_status'],'APPLIED')
        with self.assertRaises(ValueError):bind_score(f.guard,candidate,out,dict(score,candidate_sha256='wrong'))
        self.assertEqual(bind_score(f.guard,candidate,out,dict(score,status='UNSCORED'))['junit_result'],'UNSCORED')

    def test_41_native_coordinator_three_conditions_with_fake_transport(self):
        f=self.f
        cfg=ExecutionConfig('offline-task',f.root/'tasks/offline-task','offline-skill-use','offline-origin',
            'skill-use-v1/offline-task/offline-skill-use',AGENT,'offline-',f.conditions,('OriginalSkill','ImprovedSkill'),())
        class Native:
            def __init__(self,raw):self.raw=raw;self.trial_name=raw['trial_name']
            def model_dump(self,**kw):return self.raw
        async def run_trial(native):
            label=next(k for k,r in f.plan['trials'].items() if r['trial_id']==native.trial_name)
            a=f.admission(label);f.ledger.attach(label,native.trial_name,os.environ['P1_BUDGET_LEASE'])
            trial_dir=f.out/'trials'/native.trial_name;trial_dir.mkdir(parents=True)
            x=Fixture.__new__(Fixture);x.trial=native.trial_name;x.arm=label;x.events=[];x.sent=[];x.count=100
            x.http_status=200;x.error=None;x.finish='stop';x.policy=f.policy;x.ledger=f.ledger;x.lease=os.environ['P1_BUDGET_LEASE']
            files={k:(a.stage/k).read_bytes() for k in a.manifest['files']}
            x.guard=SkillUseGuard({'experiment_id':f.plan['experiment_id'],'trial_id':x.trial,'snapshot_id':a.row['snapshot_id']},
                files,a.manifest['metadata'],a.manifest['files'],event=x.event,authorize=a)
            x.actor=FakeActor(x.guard,files,x.event)
            index='<available_skills><skill><name>one</name><description>rules</description><location>/harbor/skills/one/SKILL.md</location></skill></available_skills>' if files else ''
            index=x.guard.set_index(index);x.history=[{'role':'user','content':x.guard.instruction()+'\n'+index}]
            x.transport=SkillUseTransport(f.ledger,label,x.trial,x.lease,guard=x.guard,count_tokens=lambda m:100,inner=httpx.MockTransport(x.reply))
            if files:await x.read()
            await x.send(ACTION);await x.tools()
            candidate=trial_dir/'agent_output.py';candidate.write_bytes(b'answer = 1\n')
            trial=SimpleNamespace(paths=SimpleNamespace(trial_dir=trial_dir),agent=SimpleNamespace(_skill_use=x.guard),
                _scrapy041_export=(candidate,sha256(candidate)))
            return trial,{}
        def grade(trial,out):
            out.mkdir(parents=True);(out/'junit.xml').write_text('<testsuites><testsuite><testcase name="fixture"/></testsuite></testsuites>')
            return {'infra_ok':True,'task_success':True,'candidate_sha256':trial._scrapy041_export[1],
                'task_result':{'tests':1,'passed':1,'failed':0,'errors':0,'skipped':0}}
        execute(f.root,f.out,cfg,run_trial=run_trial,grade=grade,
            exposure=lambda *a:{'model_body_exposed_ids':[]},task_success=lambda score:score['task_success'],native_config=Native)
        self.assertEqual(f.ledger.snapshot()['counts'],{'N1':1,'O1':2,'I1':2},read(f.out/'batch_results.json'))
        for label in f.conditions:
            result=read(f.out/'outcomes'/label/'skill_use_v1.json')
            self.assertEqual(result['junit_result']['status'],'SCORED')
        with self.assertRaises((FileExistsError,BudgetStop)):execute(f.root,f.out,cfg,run_trial=run_trial,grade=grade,
            exposure=lambda *a: {},task_success=lambda score:True,native_config=Native)


    def test_42_existing_source_gate_schemas_require_nonconflicting_identity(self):
        from downstream_eval.sgb.skill_use import source_identity
        task={'task_id':'public-task','task_key':'public-key'}
        for gate in ({'task_id':'public-task'},{'task_key':'public-key','case_id':'public-case'},
                     {'requested_generation':{'case_id':'public-case'}}):
            self.assertTrue(source_identity(gate,task,'public-case'))
        for gate in ({'status':'PASS'},{'task_key':'wrong'},
                     {'task_id':'public-task','case_id':'wrong'},
                     {'task_key':'public-key','requested_generation':{'case_id':'wrong'}}):
            self.assertFalse(source_identity(gate,task,'public-case'))

    def test_43_native_serialized_defaults_allowed_but_overrides_rejected(self):
        f=self.f;c=copy.deepcopy(f.configs)
        defaults={'force_build':False,'stream':False,'cpu_enforcement_policy':'auto',
            'memory_enforcement_policy':'auto','extra_allowed_hosts':[]}
        for raw in c.values():
            raw['environment'].update(defaults);raw['timeout_multiplier']=1.0;raw['install_only']=False
        validate_configs(f.root,f.profile,c,f.plan)
        for field,value in (('extra_allowed_hosts',['example.org']),('mounts',[{'target':'/oracle'}]),('force_build',True)):
            changed=copy.deepcopy(c)
            for raw in changed.values():raw['environment'][field]=value
            with self.subTest(field=field),self.assertRaises(BudgetStop):validate_configs(f.root,f.profile,changed,f.plan)
        for raw in c.values():raw['timeout_multiplier']=2.0
        with self.assertRaises(BudgetStop):validate_configs(f.root,f.profile,c,f.plan)

    def test_45_native_resource_defaults_allow_only_null(self):
        f=self.f;c=copy.deepcopy(f.configs)
        fields=('override_cpus','override_memory_mb','override_storage_mb','override_gpus','override_tpu')
        for raw in c.values():raw['environment'].update(dict.fromkeys(fields))
        validate_configs(f.root,f.profile,c,f.plan)
        for field in fields:
            changed=copy.deepcopy(c)
            # Even a common override across all arms must be rejected.
            for raw in changed.values():raw['environment'][field]=1
            with self.subTest(field=field),self.assertRaises(BudgetStop):
                validate_configs(f.root,f.profile,changed,f.plan)

    def test_46_actual_harbor_model_dump_preserves_admission(self):
        try:
            from harbor.models.trial.config import TrialConfig
        except ModuleNotFoundError:
            self.skipTest('Run in the pinned Harbor Linux environment')
        f=self.f
        configs={k:TrialConfig.model_validate(v).model_dump(mode='json') for k,v in f.configs.items()}
        validate_configs(f.root,f.profile,configs,f.plan)

    def test_44_old_approval_cannot_cover_replaced_skill_and_refrozen_manifest(self):
        f=self.f;contract_hash=sha256(f.out/'skill_use_contract.json');grant_hash=sha256(f.out/'authorization.json')
        p=f.out/'staged/ImprovedSkill/one/SKILL.md';p.write_bytes(body()+b'Unapproved fact.\n')
        m=f.out/'manifests/I1.json';value=read(m);value['files']['one/SKILL.md']=sha256(p);write(m,value);f.freeze()
        self.assertEqual(sha256(f.out/'skill_use_contract.json'),contract_hash)
        self.assertEqual(sha256(f.out/'authorization.json'),grant_hash)
        with self.assertRaisesRegex(BudgetStop,'human approval does not bind'):f.admission('I1')
