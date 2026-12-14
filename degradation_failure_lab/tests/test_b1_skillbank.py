"""Zero-model SkillBank acceptance. Real B0 artifacts are read-only; indexes live in ASdoc."""
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch, MagicMock

LAB=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(LAB),str(LAB/'src')]
import test_b1_family as family_fixture
from degradation_lab.family import create
from degradation_lab.io import read,write,sha256,inventory
from degradation_lab.runner import ExperimentRunner
from degradation_lab.skillbank import SkillBank,make_recipe,build_run,canonical,identity,full_inventory,verify_consumption,POLICY
from downstream_eval.integration.skill_freeze import verify_generation,freeze_generation
from downstream_eval.integration.skill_install import canonical_packages,copy_packages
from downstream_eval.sgb import pilot,runner

GENERATOR='m01g001'
FROZEN=LAB/'runs/eval/sgb/monitoring_gap_brief_classifier_001/m01f004'


class Plans(unittest.TestCase):
    def setUp(self):
        self.fixture=family_fixture.FamilyStage('test_empty_sources_pending')
        self.fixture.setUp();self.addCleanup(self.fixture.doCleanups)
        self.root=self.fixture.root
        create(self.root/POLICY,read(LAB/POLICY))
        self.case='case900_b'
        base=self.root/'cases/sgb'/self.case
        create(self.root/'configs/generation.json',self.fixture.config)
        create(base/'case.json',{'schema_version':1,'case_id':self.case,'dataset_id':'fixture',
            'title':'Invented test case','source_ids':['fixture-a','fixture-b'],
            'generation_config':'configs/generation.json','pipeline_overrides':{}})
        create(base/'rules.json',{'schema_version':1,'case_id':self.case,'classification':'CUSTOM_TEST_DATA',
            'provenance':{},'rules':[{'rule_id':'fixture-rule','text':'Invented rule',
                'source_evidence':[{'source_id':'fixture-a','lines':[1]}],
                'rule_type':'fixture','annotation_status':'pending'}]})
        create(base/'conditions.json',{'schema_version':1,'case_id':self.case,'conditions':[{
            'condition_id':'clean','kind':'clean','input_manifest':f'cases/sgb/{self.case}/inputs/clean.json',
            'operator':None,'parameters':{}}]})
        inputs=[]
        for n,ref in enumerate([self.fixture.a,self.fixture.b],1):
            src=read(self.root/ref['manifest'])
            inputs.append({'input_id':f'input{n:03d}','source_id':ref['source_id'],'source_sha256':ref['sha256'],
                           'path':src['local_path'],'sha256':ref['sha256']})
        create(base/'inputs/clean.json',{'schema_version':1,'case_id':self.case,'condition_id':'clean','inputs':inputs})
        self.bank=SkillBank(self.root)
        self.task={'task_key':'T11-fixture','sources':[self.fixture.a,self.fixture.b]}

    def plan(self,run='sb1'):
        return self.bank.plan(self.task,self.case,'clean',run,family_mode='default-control')

    def test_source_set_is_stable_under_order_and_aliases(self):
        first=self.bank.source_set(self.task['sources'])
        second=self.bank.source_set(list(reversed(self.task['sources'])))
        self.assertEqual(first['source_set_id'],second['source_set_id'])
        self.assertNotIn('task_key',first)
        alias=self.fixture.source('fixture-alias','Invented first framework rule.')
        third=self.bank.source_set([alias,self.fixture.b])
        self.assertEqual(first['source_set_id'],third['source_set_id'])
        self.assertIn('fixture-alias',{x['source_id'] for x in third['aliases']})

    def test_partial_or_superset_sources_have_different_ids(self):
        self.assertNotEqual(self.bank.source_set([self.fixture.a])['source_set_id'],
                            self.bank.source_set(self.task['sources'])['source_set_id'])

    def test_empty_source_set_rejected(self):
        with self.assertRaises(ValueError):self.bank.source_set([])

    def test_plan_creates_no_run_or_model_call(self):
        result=self.plan()
        self.assertEqual(result['decision'],'NEED_GENERATION')
        self.assertFalse(Path(result['generation_path']).exists())
        self.assertEqual(result['recipe']['conditions']['initial_store'],{'kind':'empty'})

    def test_order_changes_recipe(self):
        one=self.plan()
        p=self.root/f'cases/sgb/{self.case}/inputs/clean.json'
        manifest=read(p);manifest['inputs'].reverse();write(p,manifest)
        two=self.plan()
        self.assertEqual(one['source_set']['source_set_id'],two['source_set']['source_set_id'])
        self.assertNotEqual(one['recipe']['recipe_id'],two['recipe']['recipe_id'])

    def test_model_change_changes_recipe(self):
        one=self.plan();p=self.root/'configs/generation.json';cfg=read(p)
        cfg['llm']['model']='fixture-alternate-model';write(p,cfg)
        self.assertNotEqual(one['recipe']['recipe_id'],self.plan()['recipe']['recipe_id'])

    def test_taxonomy_bytes_change_changes_recipe(self):
        cfg=read(self.root/'configs/generation.json')
        resolution=self.bank.families.resolve(self.task['sources'])
        out=self.bank.families.runtime(cfg,resolution,self.root/'runtime')
        runtime=read(out['generation_config'])
        write(self.root/'configs/generation.json',runtime)
        one=self.bank.plan(self.task,self.case,'clean','sb1',family_mode='classified')
        p=Path(out['taxonomy_path']);p.write_text(p.read_text(encoding='utf-8')+'\n',encoding='utf-8')
        two=self.bank.plan(self.task,self.case,'clean','sb1',family_mode='classified')
        self.assertNotEqual(one['recipe']['recipe_id'],two['recipe']['recipe_id'])

    def test_family_classification_and_code_fingerprints_affect_identity(self):
        recipe=self.plan()['recipe']
        for field in ('classification','generator_code'):
            with self.subTest(field=field):
                conditions=copy.deepcopy(recipe['conditions']);conditions.pop('schema_version')
                conditions[field]['fixture_change']=True
                self.assertNotEqual(recipe['recipe_id'],make_recipe(**conditions)['recipe_id'])

    def test_legacy_prompt_values_affect_recipe(self):
        one=self.plan('sb1');two=self.plan('sb2')
        self.assertNotEqual(one['recipe']['recipe_id'],two['recipe']['recipe_id'])
        self.assertEqual(two['recipe']['conditions']['model_visible_metadata']['lab_run_id'],'sb2')

    def test_source_scoped_policy_cannot_be_enabled_silently(self):
        conditions=copy.deepcopy(self.plan()['recipe']['conditions']);conditions.pop('schema_version')
        conditions['prompt_metadata_policy']='source_scoped'
        with self.assertRaises(ValueError):make_recipe(**conditions)

    def test_recipe_supports_distinct_run_plans_without_cache_repetition(self):
        recipe=self.plan()['recipe']
        one,two=build_run(recipe,'sb1'),build_run(recipe,'sb2')
        self.assertEqual(one['recipe_id'],two['recipe_id'])
        self.assertNotEqual(one['run_id'],two['run_id'])
        self.assertTrue(two['legacy_context_rebind_required'])
        self.assertEqual(two['state'],'PLANNED')

    def test_existing_executed_run_id_is_not_reused(self):
        plan=self.plan()
        ExperimentRunner(self.root).prepare(self.case,'clean','sb1',fixture=True,bank_plan=plan)
        with self.assertRaises(ValueError):self.plan()

    def test_prepare_uses_existing_runner_and_snapshots_taxonomy(self):
        cfg=read(self.root/'configs/generation.json');resolved=self.bank.families.resolve(self.task['sources'])
        out=self.bank.families.runtime(cfg,resolved,self.root/'runtime')
        write(self.root/'configs/generation.json',read(out['generation_config']))
        plan=self.bank.plan(self.task,self.case,'clean','sb1',family_mode='classified')
        run=ExperimentRunner(self.root).prepare(self.case,'clean','sb1',fixture=True,bank_plan=plan)
        self.assertEqual(read(run/'bank_build.json')['recipe'],plan['recipe'])
        self.assertTrue((run/'taxonomy.yaml').is_file())
        self.assertEqual(list((run/'SkillBank').iterdir()),[])
        self.assertEqual(read(run/'invocation.json')['execution_kind'],'fixture')

    def test_changed_plan_is_rejected_before_prepare_creates_run(self):
        plan=self.plan();plan['recipe']['conditions']['generation_config']['llm']['model']='tampered'
        with self.assertRaises(ValueError):
            ExperimentRunner(self.root).prepare(self.case,'clean','sb1',fixture=True,bank_plan=plan)
        self.assertFalse(Path(plan['generation_path']).exists())

    def test_source_case_mismatch_blocks(self):
        task={'task_key':'T11','sources':[self.fixture.a]}
        self.assertEqual(self.bank.plan(task,self.case,'clean','sb1',family_mode='default-control')['decision'],'BLOCKED')

    def test_unknown_or_routing_source_blocks(self):
        new=self.fixture.source('fixture-new','Unreviewed source.')
        for sources in ([new],[]):
            result=self.bank.plan({'task_key':'T11','sources':sources},self.case,'clean','sb1',family_mode='default-control')
            self.assertEqual(result['decision'],'BLOCKED')

    def test_declared_conflict_blocks_before_generation(self):
        task=dict(self.task,rule_conflicts=['Unresolved fixture conflict'])
        self.assertEqual(self.bank.plan(task,self.case,'clean','sb1',family_mode='default-control')['decision'],'BLOCKED')

    def test_no_compatible_snapshot_returns_generation_requirement(self):
        result=self.bank.find(self.task)
        self.assertEqual(result['decision'],'NEED_GENERATION')
        self.assertEqual(result['generation_plan']['initial_store'],'empty')
        self.assertFalse(result['generation_plan']['partial_overlap_reuse'])


    def test_budget_change_changes_recipe_without_resetting_any_ledger(self):
        one=self.plan();p=self.root/'configs/generation.json';cfg=read(p)
        cfg['max_http_calls']+=1;write(p,cfg)
        self.assertNotEqual(one['recipe']['recipe_id'],self.plan()['recipe']['recipe_id'])
        self.assertEqual(list(self.root.rglob('budget.sqlite3')),[])

    def test_bank_plan_does_not_bypass_existing_execution_gate(self):
        p=self.root/f'cases/sgb/{self.case}/case.json'
        case=read(p);case['execution_gate']='data/gate.json';write(p,case)
        create(self.root/'data/gate.json',{'status':'BLOCKED'})
        plan=self.plan()
        with patch('degradation_lab.adapter.execute',side_effect=AssertionError('No model execution')):
            with self.assertRaisesRegex(RuntimeError,'execution gate'):
                ExperimentRunner(self.root).run(self.case,'clean','sb1',bank_plan=plan)
        self.assertFalse(Path(plan['generation_path']).exists())

    def test_continuation_records_parent_budget_and_prompt_context(self):
        parent=ExperimentRunner(self.root).prepare(self.case,'clean','sb1',fixture=True,bank_plan=self.plan())
        write(parent/'execution.json',{'exit_code':2,'cumulative_http_attempts':3,
                                      'cumulative_usage_totals':{'total_tokens':40}})
        write(parent/'artifact_manifest.json',inventory(parent))
        child=ExperimentRunner(self.root).prepare(self.case,'clean','sb2',fixture=True)
        write(child/'input_manifest.json',read(parent/'input_manifest.json'))
        config=read(child/'config.json');config['max_http_calls']+=3;write(child/'config.json',config)
        write(child/'resume.json',{'parent_run_id':'sb1','parent_manifest_sha256':sha256(parent/'artifact_manifest.json'),
                                 'pipeline_run_id':'sb1','prior_http_attempts':3})
        self.bank.capture_continuation(child)
        captured=read(child/'bank_build.json')
        self.assertFalse(captured['build_run']['independent_generation'])
        self.assertEqual(captured['recipe']['conditions']['initial_store']['kind'],'resume_checkpoint')
        self.assertEqual(captured['recipe']['conditions']['model_visible_metadata']['lab_run_id'],'sb1')
        self.assertEqual(captured['recipe']['conditions']['lineage'][0]['execution']['cumulative_http_attempts'],3)
        self.assertEqual(read(child/'resume.json')['prior_http_attempts'],3)


    def test_prepared_fixture_cannot_become_formal_snapshot(self):
        plan=self.plan()
        run=ExperimentRunner(self.root).prepare(self.case,'clean','sb1',fixture=True,bank_plan=plan)
        with self.assertRaises((ValueError,OSError,KeyError)):
            self.bank.freeze('sb1')
        self.assertEqual(self.bank.rows('bank_registry.v1.jsonl'),[])


class FrozenReferences(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='b1-bank-readonly-',dir=family_fixture.TEMP)
        cls.addClassCleanup(cls.temp.cleanup)
        cls.base_index=Path(cls.temp.name)/'base'
        cls.bank0=SkillBank(LAB,index_dir=cls.base_index)
        with patch('socket.socket.connect',side_effect=AssertionError('No network')), \
             patch('urllib.request.urlopen',side_effect=AssertionError('No model calls')):
            cls.snap=cls.bank0.seal(GENERATOR,FROZEN,allow_legacy=True,manifest_output=cls.base_index/'snapshot.json')
        cls.sid=cls.snap['snapshot_id'];cls.recipe=cls.snap['payload']['recipe']['recipe_id']
        cls.registered=cls.bank0.families.registered_task('monitoring_gap_brief_classifier_001')

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='b1-bank-test-',dir=family_fixture.TEMP)
        self.addCleanup(self.temp.cleanup);self.index=Path(self.temp.name)/'index'
        self.index.mkdir(parents=True)
        for target in ('socket.socket.connect','socket.socket.connect_ex','socket.create_connection','urllib.request.urlopen'):
            guard=patch(target,side_effect=AssertionError('No network/model calls'));guard.start();self.addCleanup(guard.stop)
        snapshot_file=self.index/'snapshot.json';snapshot_file.write_bytes((self.base_index/'snapshot.json').read_bytes())
        create(self.index/'bank_registry.v1.jsonl',[dict(self.bank0.rows('bank_registry.v1.jsonl')[0],manifest_path=str(snapshot_file))],lines=True)
        self.bank=SkillBank(LAB,index_dir=self.index)
        self.task={'task_key':'T11-fixture-consumer','sources':self.registered['sources']}
        self.origin_digest=sha256(FROZEN/'skills_manifest.json'),sha256(FROZEN/'skill_freeze.json')

    def tearDown(self):
        self.assertEqual(self.origin_digest,(sha256(FROZEN/'skills_manifest.json'),sha256(FROZEN/'skill_freeze.json')))

    def bind(self,task=None,**extra):
        return self.bank.bind(task or self.task,self.sid,recipe_id=self.recipe,condition_id='clean',
                              accept_legacy=True,**extra)

    def test_real_snapshot_validation_preserves_historical_classification(self):
        snapshot=self.bank.snapshot(self.sid)
        self.assertEqual(snapshot['payload']['recipe']['conditions']['classification']['classification_version'],'legacy-unrecorded')
        self.assertEqual(len(snapshot['payload']['packages']),7)

    def test_real_freeze_requires_explicit_historical_opt_in(self):
        with self.assertRaises(ValueError):self.bank._run_recipe(GENERATOR)

    def test_fixture_invocation_cannot_be_registered_as_real(self):
        import downstream_eval.integration.skill_freeze as module
        actual=module.read
        def changed(p):
            value=actual(p)
            if Path(p).name=='invocation.json':value=dict(value,execution_kind='fixture')
            return value
        with patch.object(module,'read',side_effect=changed):
            with self.assertRaises(ValueError):self.bank.seal(GENERATOR,FROZEN,allow_legacy=True,manifest_output=self.index/'bad.json')
        self.assertFalse((self.index/'bad.json').exists())

    def test_failed_generation_cannot_be_frozen(self):
        import downstream_eval.integration.skill_freeze as module
        actual=module.load_run
        def failed(*args):
            ident,path,result,stages=actual(*args);return ident,path,dict(result,status='failed'),stages
        with patch.object(module,'load_run',side_effect=failed):
            with self.assertRaises(ValueError):self.bank.seal(GENERATOR,FROZEN,allow_legacy=True,manifest_output=self.index/'bad.json')

    def test_snapshot_payload_tampering_is_detected(self):
        p=self.index/'snapshot.json';data=read(p);data['payload']['state']='COMPLETED';write(p,data)
        with self.assertRaises(ValueError):self.bank.snapshot(self.sid)

    def test_synthetic_payload_cannot_claim_formal_snapshot(self):
        p=self.index/'snapshot.json';data=read(p);data['payload']['evidence_kind']='fixture'
        data['snapshot_id']=identity('snapshot',data['payload']);write(p,data)
        row=self.bank.rows('bank_registry.v1.jsonl')[0];row['snapshot_id']=data['snapshot_id']
        (self.index/'bank_registry.v1.jsonl').write_text(json.dumps(row)+'\n',encoding='utf-8')
        with self.assertRaises(ValueError):self.bank.snapshot(data['snapshot_id'])

    def test_package_tampering_is_rejected_without_editing_b0(self):
        copied=self.index/'copied'
        shutil.copytree(FROZEN/'skills',copied/'skills')
        for name in ('skills_manifest.json','skill_freeze.json'):shutil.copyfile(FROZEN/name,copied/name)
        sid=next(iter(read(copied/'skills_manifest.json')['packages']))
        with (copied/'skills'/sid/'SKILL.md').open('a',encoding='utf-8') as stream:stream.write('tampered')
        with self.assertRaises(ValueError):self.bank._verify_packages(copied,GENERATOR)

    def test_unlisted_extra_package_file_is_rejected(self):
        copied=self.index/'copied'
        shutil.copytree(FROZEN/'skills',copied/'skills')
        for name in ('skills_manifest.json','skill_freeze.json'):shutil.copyfile(FROZEN/name,copied/name)
        sid=next(iter(read(copied/'skills_manifest.json')['packages']))
        (copied/'skills'/sid/'unexpected.pyc').write_bytes(b'extra')
        with self.assertRaises(ValueError):self.bank._verify_packages(copied,GENERATOR)

    def test_exact_recipe_and_selected_snapshot_reuses_frozen(self):
        result=self.bank.lookup(self.task,self.recipe,self.sid)
        self.assertEqual(result['decision'],'REUSE_FROZEN')
        self.assertEqual(result['snapshot_id'],self.sid)

    def test_different_recipe_does_not_hit_existing_bank(self):
        self.assertEqual(self.bank.lookup(self.task,'recipe-'+'0'*64)['decision'],'NEED_GENERATION')
        self.assertEqual(self.bank.lookup(self.task,'recipe-'+'0'*64,self.sid)['decision'],'BLOCKED')

    def test_force_independent_repeat_does_not_return_cached_snapshot(self):
        result=self.bank.lookup(self.task,self.recipe,self.sid,force_generation=True)
        self.assertEqual(result['decision'],'NEED_GENERATION')

    def test_same_family_but_other_source_set_cannot_reuse(self):
        other=self.bank.families.registered_task('scrapy-task-024')
        self.assertEqual(self.bank.lookup(other,self.recipe,self.sid)['decision'],'BLOCKED')

    def test_superset_and_partial_overlap_cannot_reuse(self):
        other=self.bank.families.registered_task('monitoring_gap_brief_classifier_001')
        unrelated=self.bank.families.registered_task('scrapy-task-024')['sources'][0]
        task={'task_key':'T11','sources':other['sources']+[unrelated]}
        self.assertEqual(self.bank.lookup(task,self.recipe,self.sid)['decision'],'BLOCKED')

    def test_two_consumers_share_snapshot_and_install_identical_bytes(self):
        one=self.bind()
        two=self.bind(dict(self.task,task_key='T12-fixture-consumer'))
        self.assertEqual(one['snapshot_id'],two['snapshot_id'])
        a,b=self.index/'consumer-a',self.index/'consumer-b'
        self.bank.materialize(one['binding_id'],one['task_key'],a)
        self.bank.materialize(two['binding_id'],two['task_key'],b)
        self.assertEqual(full_inventory(a/'skills'),full_inventory(b/'skills'))
        self.assertEqual(full_inventory(a/'skills'),read(FROZEN/'skill_freeze.json')['files'])

    def test_consumer_and_generation_case_remain_separate(self):
        binding=self.bind()
        self.assertEqual(binding['task_key'],'T11-fixture-consumer')
        self.assertEqual(binding['generator_run_id'],GENERATOR)
        self.assertEqual(binding['generator_case_id'],'case101_monitor')
        self.assertEqual(binding['snapshot_id'],self.sid)


    def test_force_generation_still_blocks_missing_sources(self):
        result=self.bank.lookup({'task_key':'unknown','sources':[]},self.recipe,self.sid,force_generation=True)
        self.assertEqual(result['decision'],'BLOCKED')

    def test_registered_task_cannot_claim_another_tasks_source_set(self):
        impostor=dict(self.task,task_key=self.bank.families.registered_task('scrapy-task-024')['task_key'])
        result=self.bank.lookup(impostor,self.recipe,self.sid)
        self.assertEqual(result['decision'],'BLOCKED')
        self.assertEqual(result['reason'],'REGISTERED_TASK_SOURCE_MISMATCH')


    def test_wrong_consumer_key_is_rejected(self):
        binding=self.bind()
        with self.assertRaises(ValueError):self.bank.binding(binding['binding_id'],task_key='another-task')

    def test_wrong_condition_is_rejected(self):
        with self.assertRaises(ValueError):
            self.bank.bind(self.task,self.sid,recipe_id=self.recipe,condition_id='degraded',accept_legacy=True)

    def test_old_snapshot_requires_explicit_consumer_acceptance(self):
        with self.assertRaises(ValueError):self.bank.bind(self.task,self.sid,recipe_id=self.recipe,condition_id='clean')

    def test_mixed_scope_cannot_be_misrepresented(self):
        with self.assertRaises(ValueError):self.bind(required_scope='primary_batch')

    def test_binding_tampering_is_detected(self):
        binding=self.bind();p=self.index/'task_bindings.v1.jsonl'
        binding['condition_id']='other';p.write_text(json.dumps(binding)+'\n',encoding='utf-8')
        with self.assertRaises(ValueError):self.bank.binding(binding['binding_id'])

    def test_install_compatibility_branch_uses_snapshot_without_case_bypass(self):
        binding=self.bind()
        with patch('degradation_lab.skillbank.SkillBank',return_value=self.bank):
            packages=canonical_packages(LAB,{'bank_binding_id':binding['binding_id'],'task_key':binding['task_key'],
                                             'case_id':'different_consumer_case','generator_run_id':GENERATOR})
        self.assertEqual(len(packages),7)

    def test_legacy_canonical_install_path_still_checks_case(self):
        with self.assertRaises(ValueError):
            canonical_packages(LAB,{'generator_run_id':GENERATOR,'case_id':'wrong-case','condition':'clean'})

    def test_pilot_snapshot_plan_allows_different_generation_case(self):
        binding=self.bind(self.registered)
        task=pilot.load_binding(LAB,'monitoring_gap_brief_classifier_001')
        task=dict(task,case_id='case999_consumer')
        with patch('degradation_lab.skillbank.SkillBank',return_value=self.bank):
            plan=pilot.plan(LAB,task,None,'b1-unit-plan-only',bank_binding_id=binding['binding_id'])
        self.assertEqual(plan['snapshot_id'],self.sid)
        self.assertEqual(plan['consumer_case_id'],'case999_consumer')
        self.assertFalse(Path(plan['output']).exists())

    def test_legacy_pilot_still_requires_matching_case(self):
        task=dict(pilot.load_binding(LAB,'monitoring_gap_brief_classifier_001'),case_id='case999_consumer')
        with self.assertRaises(ValueError):pilot.plan(LAB,task,GENERATOR,'b1-unit-plan-only')

    def test_legacy_pilot_and_budget_status_are_read_only(self):
        task=pilot.load_binding(LAB,'scrapy-task-041')
        ledger=LAB/'runs/eval/sgb/scrapy-task-041/s41d001/budget.sqlite3'
        before=sha256(ledger)
        self.assertEqual(pilot.plan(LAB,task,'s41r003','b1-unit-legacy-plan')['model_calls'],0)
        self.assertEqual(pilot.status(LAB,task,'s41d001')['status'],'COMPLETED')
        self.assertEqual(sha256(ledger),before)

    def test_staging_carries_snapshot_binding_and_consumer_trace(self):
        binding=self.bind()
        output=self.index/'runs/eval/sgb/T11-fixture-consumer/test'
        self.bank.materialize(binding['binding_id'],binding['task_key'],output)
        packages=read(output/'skills_manifest.json')['packages']
        pilot._stage(output,packages,GENERATOR,{'N':'NoSkill','C':'CleanSkill'})
        for label in ('N','C'):
            stage=read(output/'manifests'/f'{label}.json')
            self.assertEqual(stage['snapshot_id'],self.sid)
            self.assertEqual(stage['task_key'],binding['task_key'])
        self.assertEqual(inventory(output/'staged/NoSkill'),{})

    def test_consumer_byte_changes_are_rejected(self):
        binding=self.bind();output=self.index/'consumer'
        self.bank.materialize(binding['binding_id'],binding['task_key'],output)
        body=next((output/'skills').rglob('SKILL.md'));body.write_bytes(body.read_bytes()+b'tampered')
        with patch('degradation_lab.skillbank.SkillBank',return_value=self.bank):
            with self.assertRaises(ValueError):verify_consumption(LAB,output,task_key=binding['task_key'])

    def test_consumer_reference_is_not_writable_through_to_bank(self):
        binding=self.bind();output=self.index/'consumer'
        self.bank.materialize(binding['binding_id'],binding['task_key'],output)
        before=full_inventory(FROZEN/'skills')
        ref=read(output/'skillbank_reference.json');ref['task_key']='changed';write(output/'skillbank_reference.json',ref)
        with patch('degradation_lab.skillbank.SkillBank',return_value=self.bank):
            with self.assertRaises(ValueError):verify_consumption(LAB,output)
        self.assertEqual(full_inventory(FROZEN/'skills'),before)


    def test_same_family_partial_overlap_is_not_component_reuse(self):
        snapshot=self.bank.seal('s41r003',LAB/'runs/eval/sgb/scrapy-task-041/s41d001',
            allow_legacy=True,manifest_output=self.index/'scrapy-snapshot.json')
        task=self.bank.families.registered_task('scrapy-task-041')
        extra=self.bank.families.registered_task('scrapy-task-050')['sources'][-1]
        recipe=snapshot['payload']['recipe']['recipe_id']
        for refs in (task['sources'][:2],task['sources'][:2]+[extra],task['sources']+[extra]):
            with self.subTest(size=len(refs)):
                consumer={'task_key':'T-overlap','sources':refs}
                result=self.bank.lookup(consumer,recipe,snapshot['snapshot_id'])
                self.assertEqual(result['decision'],'BLOCKED')
                self.assertEqual(result['reason'],'SOURCE_SET_MISMATCH')

    def prepared_profile(self):
        binding=self.bind()
        output=self.index/'runs/eval/sgb/T11-fixture-consumer/test'
        self.bank.materialize(binding['binding_id'],binding['task_key'],output)
        conditions={'N':'NoSkill','C':'CleanSkill'}
        pilot._stage(output,read(output/'skills_manifest.json')['packages'],GENERATOR,conditions)
        profile=read(FROZEN/'profile.json')
        profile.update(task_id=binding['task_key'],task_key=binding['task_key'],experiment_id='test',
                       bank_binding_id=binding['binding_id'],snapshot_id=self.sid,
                       trial_order=list(conditions),arms=list(conditions.values()))
        profile['hard_http_budget'].update(database=str(output/'budget.sqlite3'),order=list(conditions))
        write(output/'profile.json',profile);write(output/'task_config.json',{'task_key':binding['task_key']})
        config=runner.ExecutionConfig(task_id=binding['task_key'],task_path=self.index/binding['task_key'],
            experiment_id='test',generator_run_id=GENERATOR,budget_scope='fixture/test',
            agent_import_path='fixture:NoAgent',trial_prefix='fixture-',conditions=conditions,
            skill_conditions=('CleanSkill',),unscorable_categories=())
        return output,config

    def test_existing_runner_builds_trial_from_verified_snapshot(self):
        output,config=self.prepared_profile()
        with patch('degradation_lab.skillbank.SkillBank',return_value=self.bank):
            result=runner.trial_config(output,'C','probe',config)
        self.assertEqual(result['agent']['skills'],[str(output/'staged/CleanSkill')])
        self.assertNotIn('model_api_key_name',result['agent'])

    def test_runner_rejects_stage_from_another_snapshot(self):
        output,config=self.prepared_profile()
        p=output/'manifests/C.json';data=read(p);data['snapshot_id']='snapshot-wrong';write(p,data)
        with patch('degradation_lab.skillbank.SkillBank',return_value=self.bank):
            with self.assertRaises(ValueError):runner.trial_config(output,'C','probe',config)



    def test_consumer_auxiliary_manifest_tampering_is_rejected(self):
        binding=self.bind();output=self.index/'consumer'
        self.bank.materialize(binding['binding_id'],binding['task_key'],output)
        p=output/'skills_manifest.json';p.write_bytes(p.read_bytes()+b'\n')
        with patch('degradation_lab.skillbank.SkillBank',return_value=self.bank):
            with self.assertRaises(ValueError):verify_consumption(LAB,output)

    def test_unlisted_staged_cache_file_is_rejected(self):
        output,config=self.prepared_profile()
        folder=next((output/'staged/CleanSkill').iterdir())
        (folder/'unexpected.pyc').write_bytes(b'extra')
        with patch('degradation_lab.skillbank.SkillBank',return_value=self.bank):
            with self.assertRaises(ValueError):runner.trial_config(output,'C','probe',config)



    def test_snapshot_manifest_whitespace_change_is_detected(self):
        p=self.index/'snapshot.json';p.write_bytes(p.read_bytes()+b'\n')
        with self.assertRaises(ValueError):self.bank.snapshot(self.sid)

    def test_owned_snapshot_directory_rejects_extra_root_file(self):
        copied=self.index/'owned-copy'
        shutil.copytree(FROZEN/'skills',copied/'skills')
        for name in ('skills_manifest.json','skill_freeze.json'):shutil.copyfile(FROZEN/name,copied/name)
        self.bank._freeze_files(copied,owned=True)
        (copied/'extra.txt').write_text('unlisted',encoding='utf-8')
        with self.assertRaises(ValueError):self.bank._freeze_files(copied,owned=True)


    def test_real_origin_hash_drift_is_detected(self):
        import degradation_lab.skillbank as module
        actual=module.sha256
        _,run=module.resolve_run(LAB,GENERATOR)
        with patch.object(module,'sha256',side_effect=lambda p:'0'*64 if Path(p)==run/'config.json' else actual(p)):
            with self.assertRaises(ValueError):self.bank.snapshot(self.sid)


if __name__=='__main__':
    unittest.main()
