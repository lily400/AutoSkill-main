"""B1 exact downstream grants: private fixtures only; no model/runtime execution."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

LAB=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(LAB),str(LAB/'src'),str(LAB/'tests')]
import test_sgb_downstream_authorization as fixtures
from degradation_lab.io import read,write,sha256,inventory
from downstream_eval.sgb import downstream_authorization as auth


class B1DownstreamCli(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.DownstreamAuthorization('test_cli_preview_and_independent_grants_preserve_history_and_gate')
        with patch.object(fixtures.tempfile,'tempdir',r'D:\ASdoc'):
            self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root=self.fixture.root
        self.task=self.fixture.task
        self.task['task_key']='T-fixture'
        self.sync_task()
        self.producer='producer-case'
        self.generator='g2'
        self.generation=self.root/'runs/gen/sgb'/self.producer/'clean'/self.generator
        self.source_taxonomy=self.root/'configs/taxonomy.yaml'
        self.source_taxonomy.parent.mkdir(exist_ok=True)
        self.source_taxonomy.write_text('fixture taxonomy; not a real benchmark taxonomy',encoding='utf-8')
        self.local_taxonomy=self.generation/'taxonomy.yaml'
        self.local_taxonomy.parent.mkdir(parents=True)
        self.local_taxonomy.write_bytes(self.source_taxonomy.read_bytes())
        self.config={'max_http_calls':150,'max_observed_total_tokens':450000,
            'llm':{'model':'fixture-only-model'},'pipeline':{'domain_type':'fixture','family_name':'fixture-family',
            'profile_id':'fixture::family','skill_taxonomy_path':'configs/taxonomy.yaml'}}
        write(self.root/'configs/b1.json',self.config)
        recorded=deepcopy(self.config)
        recorded['pipeline']['skill_taxonomy_path']=self.local_taxonomy.relative_to(self.root).as_posix()
        write(self.generation/'config.json',recorded)
        self.origin_case={'case_id':self.producer,'generation_config':'configs/b1.json',
                          'execution_gate':'new-generation-gate.json'}
        write(self.generation/'case.json',self.origin_case)
        write(self.root/'producer-admission.json',{'status':'PASS','task_id':'producer-task','case_id':self.producer})
        self.grant={'status':'PASS','authorization_contract':'exact-generation-v1','scope':'b1-clean-generation',
            'task_id':'producer-task','case_id':self.producer,
            'source_admission':{'path':'producer-admission.json','sha256':sha256(self.root/'producer-admission.json')},
            'requested_generation':{'authorization_status':'AUTHORIZED','run_id':self.generator,'case_id':self.producer,
            'condition_id':'clean','configuration':'configs/b1.json','configuration_sha256':sha256(self.root/'configs/b1.json'),
            'max_http_calls':150,'max_observed_total_tokens':450000}}
        write(self.root/'new-generation-gate.json',self.grant)
        write(self.generation/'official_result.json',{'status':'completed','errors':[]})
        write(self.generation/'invocation.json',{'run_id':self.generator,'case_id':self.producer,'condition_id':'clean',
             'execution_kind':'official','real_generation':True})
        self.binding={'binding_id':'binding-fixture','snapshot_id':'snapshot-fixture','generator_run_id':self.generator,
                      'generator_case_id':self.producer,'condition_id':'clean'}
        self.bank=Mock()
        self.bank.binding.return_value=self.binding
        self.bank.snapshot.return_value={'payload':{'recipe':{'conditions':{'condition':{'kind':'clean'}}}}}
        self.bank.families.path.side_effect=lambda p:self.root/p
        self.runner=Mock()
        self.runner.resolve.return_value=({'case':self.origin_case},None,None,self.config)
        self.identity={'case_id':self.producer,'condition_id':'clean','run_id':self.generator}
        self.protected={n:sha256(self.root/n) for n in ['gate.json','producer-admission.json','new-generation-gate.json']}
        self.history=inventory(self.fixture.old)

    def sync_task(self):
        task_path=self.root/'configs/tasks/sgb/fixture-task.json'
        write(task_path,self.task)
        row={'original_task_id':'fixture-task','pilot_config':{
            'path':'configs/tasks/sgb/fixture-task.json','sha256':sha256(task_path)}}
        (self.root/'registry.jsonl').write_text(json.dumps(row)+'\n',encoding='utf-8')
        write(self.root/'configs/datasets/sgb.json',{'registry':'registry.jsonl','registry_sha256':sha256(self.root/'registry.jsonl')})

    def call(self,approve=True):
        args=['authorize_downstream.py','--task','fixture-task','--generator-run',self.generator,
              '--experiment','b1-pair','--bank-binding','binding-fixture']
        if approve:args.append('--approve')
        with patch.object(self.fixture.cli,'ROOT',self.root),patch.object(sys,'argv',args), \
             patch('degradation_lab.skillbank.SkillBank',return_value=self.bank), \
             patch('degradation_lab.artifacts.resolve_run',return_value=(self.identity,self.generation)), \
             patch('degradation_lab.runner.ExperimentRunner',return_value=self.runner), \
             redirect_stdout(io.StringIO()) as output:
            self.fixture.cli.main()
        return output.getvalue()

    def assert_no_grant(self):
        self.assertFalse(auth.authorization_path(self.root,'fixture-task','b1-pair').exists())

    def test_legacy_cli_remains_compatible(self):
        self.assertIn('AUTHORIZED_DOWNSTREAM',self.fixture.cli_call())
        self.assertEqual(inventory(self.fixture.old),self.history)

    def test_shared_snapshot_uses_producer_case_and_preserves_b0(self):
        self.assertIn('AUTHORIZED_DOWNSTREAM',self.call())
        self.bank.binding.assert_called_once_with('binding-fixture',task_key='T-fixture')
        self.bank.snapshot.assert_called_once_with('snapshot-fixture')
        self.runner.resolve.assert_called_once_with(self.producer,'clean',generation_config='configs/b1.json',
                                                   authorization='new-generation-gate.json')
        grant=read(auth.authorization_path(self.root,'fixture-task','b1-pair'))
        self.assertEqual(grant['task_id'],'fixture-task')
        self.assertEqual(grant['generator_run_id'],self.generator)
        self.assertEqual(grant['per_arm_http_limit'],6)
        self.assertEqual(grant['max_http_calls'],12)
        self.assertEqual({n:sha256(self.root/n) for n in self.protected},self.protected)
        self.assertEqual(inventory(self.fixture.old),self.history)

    def test_source_or_snapshot_rejection_cannot_create_grant(self):
        for where in ['binding','snapshot']:
            with self.subTest(where=where):
                getattr(self.bank,where).side_effect=ValueError('source/snapshot validation failed')
                with self.assertRaisesRegex(ValueError,'validation failed'):self.call()
                getattr(self.bank,where).side_effect=None
                self.assert_no_grant()

    def test_wrong_binding_origin_or_condition_rejected(self):
        for field,bad in [('generator_run_id','other'),('generator_case_id','other-case'),('condition_id','degraded')]:
            with self.subTest(field=field):
                self.bank.binding.return_value=dict(self.binding,**{field:bad})
                with self.assertRaisesRegex(SystemExit,'identity differ'):self.call()
                self.assert_no_grant()

    def test_original_admission_revalidation_cannot_be_bypassed(self):
        self.runner.resolve.side_effect=ValueError('admitted source/config changed')
        with self.assertRaisesRegex(ValueError,'admitted source'):self.call()
        self.assert_no_grant()

    def test_exact_generation_identity_configuration_and_budget_required(self):
        original=deepcopy(self.grant)
        changes={'run_id':'other','case_id':'other-case','condition_id':'degraded','configuration':'configs/other.json',
                 'configuration_sha256':'0'*64,'max_http_calls':151,'max_observed_total_tokens':450001}
        for field,bad in changes.items():
            with self.subTest(field=field):
                changed=deepcopy(original);changed['requested_generation'][field]=bad
                write(self.root/'new-generation-gate.json',changed)
                with self.assertRaises(SystemExit):self.call()
                self.assert_no_grant()

    def test_recorded_model_change_rejected(self):
        path=self.generation/'config.json';recorded=read(path);recorded['llm']['model']='different'
        write(path,recorded)
        with self.assertRaisesRegex(SystemExit,'configuration or budget'):self.call()
        self.assert_no_grant()

    def test_recorded_taxonomy_bytes_change_rejected(self):
        self.local_taxonomy.write_text('changed taxonomy bytes',encoding='utf-8')
        with self.assertRaisesRegex(SystemExit,'configuration or budget'):self.call()
        self.assert_no_grant()

    def test_consumer_gate_must_stay_frozen_and_passed(self):
        self.task['freeze_files']=[];self.sync_task()
        with self.assertRaisesRegex(SystemExit,'not included in frozen'):self.call()
        self.bank.binding.assert_not_called()
        self.assert_no_grant()

    def test_consumer_gate_must_pass_even_when_producer_valid(self):
        write(self.root/'gate.json',dict(self.fixture.gate,status='BLOCKED'))
        with self.assertRaisesRegex(SystemExit,'Consumer source admission'):self.call()
        self.assert_no_grant()

    def test_new_gate_task_must_match_producer_admission(self):
        grant=deepcopy(self.grant);grant['task_id']='fixture-task';write(self.root/'new-generation-gate.json',grant)
        with self.assertRaisesRegex(SystemExit,'Gate task identity mismatch'):self.call()
        self.assert_no_grant()

    def test_preview_does_not_authorize(self):
        self.assertIn('PREVIEW_ONLY',self.call(approve=False))
        self.assert_no_grant()

    def test_unrelated_adapter_is_not_enabled(self):
        self.task['adapter']='downstream_eval.sgb.task_adapters.audited.sanctuary002';self.sync_task()
        with self.assertRaisesRegex(SystemExit,'supports audited JSON'):self.call()
        self.bank.binding.assert_not_called()
        self.assert_no_grant()


if __name__=='__main__':unittest.main()
