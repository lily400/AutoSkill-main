"""B1 config/grant wiring and failed HTTP stop behavior; no real model requests."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch

LAB=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(LAB),str(LAB/'src'),str(LAB/'tests')]
import test_b1_skillbank as fixtures
from degradation_lab.io import read,write,sha256
from degradation_lab.runner import ExperimentRunner

class Wiring(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.Plans('test_plan_creates_no_run_or_model_call')
        self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.root=self.f.root
        self.runner=ExperimentRunner(self.root)
        self.casepath=self.root/'cases/sgb'/self.f.case/'case.json'
        self.original=self.casepath.read_bytes()
        self.cfgpath='configs/runtime/generation_config.json'
        cfg=read(self.root/'configs/generation.json')
        res=self.f.bank.families.resolve(self.f.task['sources'])
        self.f.bank.families.runtime(cfg,res,self.root/'configs/runtime')

    def plan(self,**kw):
        return self.f.bank.plan(self.f.task,self.f.case,'clean','b1new',
            family_mode='classified',generation_config=self.cfgpath,**kw)

    def grant(self):
        case=read(self.casepath);case['execution_gate']='data/gate.json';write(self.casepath,case)
        write(self.root/'data/gate.json',{'status':'PASS','case_id':self.f.case,'task_id':'fixture-task'})
        spec=importlib.util.spec_from_file_location('b1_grant_test',LAB/'scripts/sgb/authorize_generation.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with patch.object(module,'ROOT',self.root),patch.object(sys,'argv',[
            'grant','--case',self.f.case,'--run-id','b1new','--generation-config',self.cfgpath,
            '--authorization-output','data/newgrant.json','--approve']):
            module.main()
        return 'data/newgrant.json'

    def test_override_reaches_prepare_without_changing_case(self):
        p=self.plan()
        run=self.runner.prepare(self.f.case,'clean','b1new',fixture=True,bank_plan=p)
        self.assertEqual(self.casepath.read_bytes(),self.original)
        self.assertEqual(read(run/'case.json')['generation_config'],self.cfgpath)
        self.assertEqual(read(run/'config.json')['pipeline']['family_name'],self.f.bank.families.families['scrapy-framework']['family_name'])
        self.assertEqual(read(run/'bank_build.json')['recipe'],p['recipe'])

    def test_nonfamily_changes_are_rejected(self):
        original=read(self.root/self.cfgpath)
        for field in ('model','budget','order','window'):
            cfg=copy.deepcopy(original)
            if field=='model':cfg['llm']['model']='other'
            if field=='budget':cfg['max_http_calls']+=1
            if field=='order':cfg['pipeline']['extract_workers']=2
            if field=='window':cfg['pipeline']['max_chars_per_chunk']+=1
            write(self.root/self.cfgpath,cfg)
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,'non-Family'):
                self.plan()
        write(self.root/self.cfgpath,original)

    def test_independent_taxonomy_fields_are_rejected(self):
        p=Path(read(self.root/self.cfgpath)['pipeline']['skill_taxonomy_path'])
        text=p.read_text(encoding='utf-8')
        import yaml
        data=yaml.safe_load(text);data['display_name']='Changed independent taxonomy display'
        p.write_text(yaml.safe_dump(data,allow_unicode=True),encoding='utf-8')
        with self.assertRaises(ValueError):self.plan()

    def test_new_grant_preserves_original_and_cannot_overwrite(self):
        grant=self.grant();before=(self.root/'data/gate.json').read_bytes()
        plan=self.plan(authorization=grant)
        self.assertEqual(plan['authorization_sha256'],sha256(self.root/grant))
        self.assertEqual((self.root/'data/gate.json').read_bytes(),before)
        with self.assertRaises(FileExistsError):self.grant()

    def test_admission_or_input_drift_rejected(self):
        grant=self.grant()
        write(self.root/'data/gate.json',{'status':'PASS','extra':'changed'})
        with self.assertRaisesRegex(ValueError,'authorization'):self.plan(authorization=grant)

    def test_grant_wrong_run_rejected_before_adapter(self):
        grant=self.grant()
        data=read(self.root/grant);data['requested_generation']['run_id']='wrong';write(self.root/grant,data)
        plan=self.plan(authorization=grant)
        with patch('degradation_lab.adapter.execute',side_effect=AssertionError('No model execution')):
            with self.assertRaisesRegex(RuntimeError,'not authorized'):
                self.runner.run(self.f.case,'clean','b1new',bank_plan=plan)
        self.assertFalse(Path(plan['generation_path']).exists())

    def test_failed_http_is_recorded_and_cannot_be_resent(self):
        plan=self.plan()
        run=self.runner.prepare(self.f.case,'clean','b1new',fixture=True,bank_plan=plan)
        cfg=read(run/'config.json');cfg['credential_env']='B1_TEST_KEY';write(run/'config.json',cfg)
        from autoskill.llm.openai import OpenAIChatLLM
        from degradation_lab.adapter import execute
        from degradation_lab.provider_adapter import retryable_transport_error
        attempts=[]
        def failure(client,**kwargs):
            attempts.append(1)
            raise TimeoutError('Unknown remote outcome')
        def extract(**kwargs):
            for _ in range(2):
                client=MagicMock();client.model='fake';client._build_url.return_value='fixture://no-network'
                try:
                    OpenAIChatLLM._post_json(client,payload={'model':'fake'},stream=False)
                except RuntimeError as error:
                    self.assertIn('B1_REQUEST_HALTED',str(error))
                    self.assertFalse(retryable_transport_error(error))
            raise RuntimeError('B1_REQUEST_HALTED')
        with patch.dict(os.environ,{'B1_TEST_KEY':'fixture-secret'}), \
                patch('autoskill.AutoSkill'), \
                patch('AutoSkill4Doc.document.file_loader.load_file_units',return_value=(
                    [{'text':'fixture A'},{'text':'fixture B'}],str(run/'inputs'))), \
                patch('AutoSkill4Doc.extract_from_doc',side_effect=extract), \
                patch.object(OpenAIChatLLM,'_post_json',new=failure):
            self.assertEqual(execute(run),1)
        self.assertEqual(len(attempts),1)
        self.assertEqual(len(read(run/'model_calls.json')),1)
        self.assertEqual(read(run/'model_calls.json')[0]['exception_type'],'TimeoutError')
        self.assertEqual(read(run/'invocation.json')['request_failure_policy'],'stop_on_failed_http')

if __name__=='__main__':unittest.main()
