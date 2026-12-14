"""Sanctuary B1 grants: private synthetic fixtures, no model/Agent execution."""
from copy import deepcopy
from pathlib import Path
import tempfile
import os
import sys
import unittest
from unittest.mock import Mock, patch

LAB=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(LAB),str(LAB/'src')]
from degradation_lab.io import read,write,sha256
from downstream_eval.sgb.task_adapters.audited import sanctuary002 as adapter


class SanctuaryB1Authorization(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(prefix='b1-san-auth-',dir=(r'D:\ASdoc' if os.name=='nt' else '/tmp'))
        self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        for target in ('socket.socket.connect','socket.socket.connect_ex','socket.create_connection','subprocess.Popen'):
            guard=patch(target,side_effect=AssertionError('Zero-model authorization test forbids execution/network'))
            guard.start();self.addCleanup(guard.stop)
        self.task={'task_id':adapter.TASK_ID,'task_key':'t-fixture-san','case_id':adapter.CASE_ID,
            'adapter':'downstream_eval.sgb.task_adapters.audited.sanctuary002',
            'conditions':{'NoSkill1':'NoSkill','CleanSkill1':'CleanSkill'},
            'profile_template':'configs/profile.json'}
        self.proto=read(LAB/'configs/sgb/clean_pair_protocol.json')
        write(self.root/'configs/profile.json',{'model':self.proto['model'],'budget':self.proto['budget']})
        write(self.root/'configs/sgb/clean_pair_protocol.json',self.proto)
        write(self.root/'configs/tasks/sgb'/ (adapter.TASK_ID+'.json'),self.task)
        write(self.root/'approval.json',{'fixture':'Explicit invented test approval'})
        write(self.root/'generation-approval.json',{'fixture':'Independent invented generation approval'})
        self.proof={'path':'approval.json','sha256':sha256(self.root/'approval.json')}
        self.genproof={'path':'generation-approval.json','sha256':sha256(self.root/'generation-approval.json')}
        self.config={'max_http_calls':150,'max_observed_total_tokens':450000}
        write(self.root/'configs/b1.json',self.config)
        write(self.root/'oldgate.json',{'status':'PASS','note':'Historical original gate'})
        self.oldgate=(self.root/'oldgate.json').read_bytes()
        self.run=self.root/'runs/gen/sgb'/adapter.CASE_ID/'clean/b1fixture'
        write(self.run/'case.json',{'case_id':adapter.CASE_ID,'generation_config':'configs/b1.json','execution_gate':'data/generation.json'})
        self.request={'authorization_status':'AUTHORIZED','run_id':'b1fixture','case_id':adapter.CASE_ID,
            'condition_id':'clean','repeat':1,'configuration':'configs/b1.json',
            'configuration_sha256':sha256(self.root/'configs/b1.json'),**self.config,
            'approval_evidence':self.genproof}
        write(self.root/'data/generation.json',{'status':'PASS','scope':'b1-clean-generation',
            'task_id':adapter.TASK_ID,'authorization_contract':'exact-generation-v1','requested_generation':self.request,
            'source_admission':{'path':'oldgate.json','sha256':sha256(self.root/'oldgate.json')}})
        self.review=self.root/'evaluations'/adapter.CASE_ID/'clean/b1fixture/pre_downstream.json'
        self.review_data={'case_id':adapter.CASE_ID,'condition_id':'clean','run_id':'b1fixture','reviewer':'fixture-reviewer',
            'provenance':self.proof,'records':[{'rule_id':'r1','judgment_scope':'rule_preservation','status':'incorrect',
                'error_types':['rule_omission'],'notes':'Invented fixture inspection confirmed absence',
                'skill_ids':[],'generated_evidence':[],'trace_refs':[]}]}
        write(self.review,self.review_data)
        self.binding={'binding_id':'binding-fixture','generator_run_id':'b1fixture','generator_case_id':adapter.CASE_ID,
            'condition_id':'clean','accept_legacy':False,'snapshot_id':'snapshot-fixture','recipe_id':'recipe-fixture',
            'source_set_id':'sources-fixture','classification_version':'sgb-family-v1'}
        self.bank=Mock();self.bank.binding.return_value=self.binding
        mocks=[
            patch('downstream_eval.sgb.pilot.load_binding',return_value=self.task),
            patch('degradation_lab.skillbank.SkillBank',return_value=self.bank),
            patch('degradation_lab.artifacts.resolve_run',return_value=({'case_id':adapter.CASE_ID},self.run)),
            patch('degradation_lab.runner.ExperimentRunner',return_value=Mock(resolve=Mock(return_value=({}, {}, {}, self.config)))),
            patch.object(adapter,'validate_evaluation',side_effect=lambda root,value:value),
            patch.object(adapter,'CaseManager'),
            patch.object(adapter,'LAB',self.root)]
        for mocker in mocks:
            value=mocker.start();self.addCleanup(mocker.stop)
            if mocker.attribute=='CaseManager':
                value.return_value.load.return_value={'rules':{'rules':[{'rule_id':'r1'}]}}
        self.history=self.root/'runs/eval/sgb'/adapter.TASK_ID/'old-experiment'
        write(self.history/'profile.json',{'old':'unchanged'})
        (self.history/'budget.sqlite3').write_bytes(b'untouched historical ledger')
        self.history_bytes=(self.history/'budget.sqlite3').read_bytes()

    def grant(self,approve=True):
        return adapter.authorize_b1(self.root,self.task,'b1fixture','b1new','binding-fixture',self.proof,approve=approve)

    def prepared(self):
        result=self.grant()
        output=self.root/'runs/eval/sgb'/adapter.TASK_ID/'b1new'
        profile={'task_id':adapter.TASK_ID,'experiment_id':'b1new','generator_run_id':'b1fixture',
            'bank_binding_id':'binding-fixture','snapshot_id':'snapshot-fixture','conditions':self.task['conditions'],
            'repeats_per_arm':1,'protocol_id':'clean-pair-v1','model':self.proto['model'],'budget':self.proto['budget'],
            'hard_http_budget':{'per_arm_limit':6,'global_limit':12}}
        write(output/'profile.json',profile)
        with patch.object(adapter,'_configure',return_value='unchanged-native-config') as native:
            self.assertEqual(adapter.configure(output,'CleanSkill1','probe',None),'unchanged-native-config')
            native.assert_called_once_with(output,'CleanSkill1','probe',None)
        write(output/'execution_manifest.json',{(output/'profile.json').relative_to(self.root).as_posix():sha256(output/'profile.json')})
        return result,output

    def check(self,output):
        return adapter.check_authorization('downstream','b1fixture','b1new',binding_id='binding-fixture',output=output)

    def test_preview_has_no_new_grant_or_budget(self):
        result=self.grant(False)
        self.assertEqual(result['status'],'PREVIEW')
        self.assertFalse((self.root/result['path']).exists())
        self.assertEqual(list(self.root.rglob('budget.sqlite3')),[self.history/'budget.sqlite3'])

    def test_grant_preserves_negative_complete_review_and_old_artifacts(self):
        result=self.grant();value=read(self.root/result['path'])
        self.assertEqual(value['quality_review']['sha256'],sha256(self.review))
        self.assertEqual(value['max_http_calls'],12)
        self.assertEqual(value['generation_approval_evidence'],self.genproof)
        self.assertEqual((self.root/'oldgate.json').read_bytes(),self.oldgate)
        self.assertEqual((self.history/'budget.sqlite3').read_bytes(),self.history_bytes)
        self.bank.binding.assert_called_once_with('binding-fixture',task_key=self.task['task_key'])

    def test_existing_grant_never_overwritten(self):
        result=self.grant();path=self.root/result['path'];original=path.read_bytes()
        self.assertEqual(self.grant()['sha256'],result['sha256'])
        self.assertEqual(path.read_bytes(),original)
        value=read(path);value['max_http_calls']=13;write(path,value)
        with self.assertRaisesRegex(RuntimeError,'immutable'):self.grant()
        self.assertEqual(read(path)['max_http_calls'],13)

    def test_missing_rule_review_blocks(self):
        value=deepcopy(self.review_data);value['records']=[];write(self.review,value)
        with self.assertRaisesRegex(RuntimeError,'every target rule'):self.grant()

    def test_unreviewed_or_no_rationale_blocks(self):
        for field,value in [('status','unreviewed'),('notes','')]:
            review=deepcopy(self.review_data);review['records'][0][field]=value;write(self.review,review)
            with self.subTest(field=field),self.assertRaises(RuntimeError):self.grant()

    def test_generation_repeat_identity_and_budget_are_checked(self):
        for field,value in [('repeat',2),('run_id','oldrun'),('max_http_calls',151),('condition_id','degraded')]:
            gate=read(self.root/'data/generation.json');gate['requested_generation']=dict(self.request,**{field:value})
            write(self.root/'data/generation.json',gate)
            with self.subTest(field=field),self.assertRaisesRegex(RuntimeError,'generation authorization'):self.grant()

    def test_approval_hash_change_blocks(self):
        write(self.root/'approval.json',{'changed':True})
        with self.assertRaisesRegex(RuntimeError,'approval provenance'):self.grant()

    def test_snapshot_source_verification_failure_is_not_bypassed(self):
        self.bank.binding.side_effect=ValueError('Source set or snapshot file hashes differ')
        with self.assertRaises(ValueError):self.grant()

    def test_binding_to_other_generation_or_legacy_is_rejected(self):
        for field,value in [('generator_run_id','wrong'),('generator_case_id','other'),('accept_legacy',True)]:
            self.bank.binding.return_value=dict(self.binding,**{field:value})
            with self.subTest(field=field),self.assertRaises(ValueError):self.grant()

    def test_profile_grant_reference_is_frozen_and_paid_batch_passes_it(self):
        result,output=self.prepared()
        self.assertEqual(read(output/'profile.json')['sanctuary_b1_authorization'],{'path':result['path'],'sha256':result['sha256']})
        self.assertEqual(self.check(output)['status'],'AUTHORIZED')
        with patch.object(adapter,'check_authorization') as gate,patch.object(adapter,'_paid_batch',return_value=7) as native:
            self.assertEqual(adapter.paid_batch(output),7)
            gate.assert_called_once_with('downstream','b1fixture','b1new',binding_id='binding-fixture',output=output)
            native.assert_called_once_with(output)

    def test_grant_byte_change_after_prepare_is_detected(self):
        result,output=self.prepared();path=self.root/result['path'];path.write_bytes(path.read_bytes()+b'\n')
        with self.assertRaisesRegex(RuntimeError,'profile or frozen grant reference'):self.check(output)

    def test_quality_review_change_after_authorization_is_detected(self):
        result=self.grant();self.review.write_bytes(self.review.read_bytes()+b'\n')
        with self.assertRaisesRegex(RuntimeError,'immutable'):self.grant()

    def test_wrong_profile_budget_or_profile_hash_is_rejected(self):
        _,output=self.prepared();profile=read(output/'profile.json');profile['hard_http_budget']['global_limit']=13;write(output/'profile.json',profile)
        with self.assertRaisesRegex(RuntimeError,'profile or frozen grant reference'):self.check(output)

    def test_configure_cannot_add_reference_to_an_already_prepared_profile(self):
        _,output=self.prepared();profile=read(output/'profile.json');profile.pop('sanctuary_b1_authorization');write(output/'profile.json',profile)
        with patch.object(adapter,'_configure',side_effect=AssertionError('Must block before native configure')):
            with self.assertRaisesRegex(RuntimeError,'cannot be replaced'):adapter.configure(output,'CleanSkill1','paid',None)

    def test_existing_experiment_cannot_receive_new_grant(self):
        output=self.root/'runs/eval/sgb'/adapter.TASK_ID/'b1new';output.mkdir(parents=True)
        with self.assertRaisesRegex(RuntimeError,'before preparation'):self.grant()


if __name__=='__main__':unittest.main()
