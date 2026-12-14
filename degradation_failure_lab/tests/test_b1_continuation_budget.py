"""Exact proof-bound cumulative continuation budget extensions; zero-model ASdoc fixtures."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

LAB=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(LAB),str(LAB/'src'),str(LAB/'tests')]
import test_b1_continuation_grants as fixtures
from degradation_lab.io import read,write,inventory


class BudgetExtensions(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.ContinuationGrants('test_preview_preserves_parent_and_does_not_authorize_or_prepare_child')
        self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.limits=dict(self.f.f.limits)
        self.limits['max_observed_total_tokens']+=100000
        self.proof={'authority':'explicit_human_current_answer','answer':'Invented exact fixture authorization',
            'case_id':self.f.f.case,'condition_id':'clean','parent_run_id':self.f.parent_id,
            'run_id':self.f.child_id,'cumulative_limits':self.limits,
            'required_inherited_consumption':{'http_attempts':2,'total_tokens':100}}
        write(self.f.f.root/self.f.proof,self.proof)

    def authorize(self,extra=(),approve=True):
        return self.f.call(['--extend-cumulative-budget','--max-http-calls',str(self.limits['max_http_calls']),
            '--max-observed-total-tokens',str(self.limits['max_observed_total_tokens']),*extra],approve=approve)

    def test_explicit_preview_binds_new_limits_full_config_and_true_inherited_usage(self):
        before=inventory(self.f.parent)
        text=self.authorize(approve=False)
        grant,_=json.JSONDecoder().raw_decode(text)
        record=grant['continuation_authorization']['budget_extension']
        self.assertEqual(record['limits'],self.limits)
        self.assertEqual(record['parent_limits'],self.f.f.limits)
        self.assertEqual(record['prior_http_attempts'],2)
        self.assertEqual(record['prior_usage_totals'],{'total_tokens':100})
        self.assertEqual(len(record['effective_configuration_sha256']),64)
        self.assertEqual(inventory(self.f.parent),before)
        self.assertFalse((self.f.f.root/self.f.grant).exists())
        self.assertFalse(self.f.child.exists())

    def test_current_proof_must_exactly_bind_run_parent_caps_case_and_usage(self):
        changes={'run_id':'wrong','parent_run_id':'wrong','case_id':'wrong','condition_id':'degraded',
            'authority':'not-human','cumulative_limits':dict(self.limits,max_http_calls=1),
            'required_inherited_consumption':{'http_attempts':0,'total_tokens':0}}
        for field,value in changes.items():
            proof=copy.deepcopy(self.proof);proof[field]=value;write(self.f.f.root/self.f.proof,proof)
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,'Exact current approval'):
                self.authorize()
        self.assertFalse((self.f.f.root/self.f.grant).exists())

    def test_no_flag_missing_limit_decreased_limit_and_missing_evidence_block(self):
        with self.assertRaisesRegex(SystemExit,'unchanged cumulative'):
            self.f.call(['--max-observed-total-tokens',str(self.limits['max_observed_total_tokens'])])
        with self.assertRaisesRegex(SystemExit,'nondecreasing'):
            self.authorize(['--max-http-calls','1'])
        with self.assertRaisesRegex(SystemExit,'Missing current'):
            self.authorize(['--approval-evidence','data/missing.md'])

    def test_valid_extension_resolves_only_new_authorized_caps(self):
        self.authorize()
        bundle,_,_,config=self.f.resolve()
        self.assertEqual(bundle['case']['generation_config'],self.f.f.cfgrel)
        self.assertEqual(bundle['case']['execution_gate'],self.f.grant)
        for key,value in self.limits.items():self.assertEqual(config[key],value)
        recorded=read(self.f.f.root/self.f.grant)
        self.assertEqual(recorded['requested_generation']['configuration_sha256'],
                         read(self.f.f.root/self.f.f.output)['requested_generation']['configuration_sha256'])

    def test_modified_extension_limits_fingerprint_usage_or_request_is_rejected(self):
        self.authorize();path=self.f.f.root/self.f.grant;original=read(path)
        for field in ('fingerprint','limits','usage','parent-limits','request'):
            grant=copy.deepcopy(original);record=grant['continuation_authorization']['budget_extension']
            if field=='fingerprint':record['effective_configuration_sha256']='0'*64
            elif field=='limits':record['limits']['max_http_calls']+=1
            elif field=='usage':record['prior_http_attempts']=0
            elif field=='parent-limits':record['parent_limits']['max_http_calls']=0
            else:grant['requested_generation']['max_observed_total_tokens']+=1
            write(path,grant)
            with self.subTest(field=field),self.assertRaises(ValueError):self.f.resolve()

    def test_parent_or_proof_byte_drift_is_still_rejected(self):
        self.authorize()
        paths=[self.f.parent/'artifact_manifest.json',self.f.parent/'config.json',
            self.f.parent/'input_manifest.json',self.f.f.root/self.f.f.output,self.f.f.root/self.f.proof]
        for path in paths:
            before=path.read_bytes();path.write_bytes(before+b'\n')
            with self.subTest(path=path),self.assertRaises(ValueError):self.f.resolve()
            path.write_bytes(before)

    def test_nonbudget_settings_remain_strictly_inherited(self):
        original=read(self.f.f.root/self.f.f.cfgrel)
        for section,key,value in [('llm','model','wrong'),('llm','proxy_mode','system'),
            ('pipeline','max_chars_per_chunk',original['pipeline']['max_chars_per_chunk']+1)]:
            cfg=copy.deepcopy(original);cfg[section][key]=value;write(self.f.f.root/self.f.f.cfgrel,cfg)
            with self.subTest(key=key),self.assertRaises(ValueError):self.authorize()
        write(self.f.f.root/self.f.f.cfgrel,original)

    def test_existing_prepare_applies_new_caps_without_reset_and_records_continuation(self):
        self.authorize();before=inventory(self.f.parent)
        with patch.dict('os.environ',{self.f.f.config['credential_env']:'fixture-only'}), \
                patch('degradation_lab.adapter.execute',return_value=0) as execute:
            child,code=self.f.f.runner.run(self.f.f.case,'clean',self.f.child_id,
                resume_from=self.f.parent_id,authorization=self.f.grant,resume_budget=self.limits)
        self.assertEqual(code,0);execute.assert_called_once_with(child)
        resume=read(child/'resume.json')
        self.assertEqual(resume['budget_before'],self.f.f.limits)
        self.assertEqual(resume['budget_after'],self.limits)
        self.assertEqual(resume['prior_http_attempts'],2)
        self.assertEqual(resume['prior_usage_totals'],{'total_tokens':100})
        captured=read(child/'bank_build.json')
        self.assertFalse(captured['build_run']['independent_generation'])
        self.assertEqual(captured['recipe']['conditions']['initial_store']['kind'],'resume_checkpoint')
        self.assertEqual(inventory(self.f.parent),before)
        resolved=self.f.resolve()[3]
        self.assertEqual(resolved['max_observed_total_tokens'],self.limits['max_observed_total_tokens'])

    def test_execution_still_blocks_missing_or_different_explicit_caps_before_prepare(self):
        self.authorize()
        for limits in (None,dict(self.limits,max_http_calls=self.limits['max_http_calls']+1)):
            with patch('degradation_lab.resume.prepare_resume',side_effect=AssertionError('No preparation')), \
                    patch.dict('os.environ',{self.f.f.config['credential_env']:'fixture-only'}), \
                    self.subTest(limits=limits),self.assertRaisesRegex(RuntimeError,'not authorized'):
                self.f.f.runner.run(self.f.f.case,'clean',self.f.child_id,resume_from=self.f.parent_id,
                    authorization=self.f.grant,resume_budget=limits)


if __name__=='__main__':unittest.main()

