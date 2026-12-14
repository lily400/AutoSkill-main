"""B1 continuation authorization and checkpoint accounting; invented ASdoc fixtures only."""
import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

LAB = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(LAB), str(LAB/'src'), str(LAB/'tests')]
import test_b1_generation_grants as grant_fixture
from degradation_lab.io import read, write, sha256, inventory
from degradation_lab.resume import prepare_resume


class ContinuationGrants(unittest.TestCase):
    def setUp(self):
        self.f = grant_fixture.GenerationGrants('test_b1_without_budget_override_remains_compatible')
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.f.fresh()
        self.parent_id = 'fresh-b1-fixture'
        self.child_id = 'fixture-child'
        self.grant = 'data/fixture-continuation.json'
        self.proof = 'data/current-resume-approval.md'
        (self.f.root/self.proof).write_text('Invented approval for this private zero-model recovery fixture.', encoding='utf-8')
        plan = self.f.f.bank.plan(self.f.f.task, self.f.case, 'clean', self.parent_id,
                                 family_mode='classified', generation_config=self.f.cfgrel,
                                 authorization=self.f.output)
        self.parent = self.f.runner.prepare(self.f.case, 'clean', self.parent_id, fixture=True, bank_plan=plan)
        self.child = self.parent.parent/self.child_id
        invocation = read(self.parent/'invocation.json')
        invocation.update(execution_kind='official', real_generation=True)
        write(self.parent/'invocation.json', invocation)
        write(self.parent/'status.json', {'state':'FAILED','real_generation':True})
        write(self.parent/'upstream_after.json', read(self.parent/'upstream_before.json'))
        self.checkpoint = self.parent/'SkillBank/.runtime/intermediate_runs/fixture-checkpoint'
        windows = [{'window_id':'window-'+str(i), 'doc_id':'document-'+str(i),
                    'text':'Invented excerpt '+str(i), 'span':{'start':i,'end':i}} for i in (1,2)]
        ingest = {'documents':[{'doc_id':'document-1'},{'doc_id':'document-2'}], 'windows':windows}
        write(self.checkpoint/'ingest/result.json', ingest)
        write(self.checkpoint/'status.json', {'status':'failed','completed_stages':['ingest'],
                                             'metadata':{'resume_key':'fixture-resume-key'}})
        write(self.checkpoint/'extract/windows/document-1/window-1.json',
              {'complete':True,'failed':False,'skill_drafts':[]})
        write(self.parent/'official_result.json',
              {'status':'failed','intermediate':{'run_id':'fixture-checkpoint'},
               'errors':[{'error':'Invented gaierror failure'}]})
        calls = []
        for n,window in enumerate(windows,1):
            payload = {'messages':[{'role':'user','content':json.dumps({
                'document':{'doc_id':window['doc_id']},'excerpt':window['text'],
                'section':{'span':window['span']}})}]}
            write(self.parent/'http'/f'{n:03d}'/'request.json', payload)
            calls.append({'number':n,'success':n==1,
                          'stack':[{'function':'_plan_unit_skills'}],
                          'usage':{'total_tokens':100} if n==1 else {}})
        write(self.parent/'model_calls.json', calls)
        write(self.parent/'execution.json', {'exit_code':1,'http_attempts':2,
            'usage_totals':{'total_tokens':100},'cumulative_http_attempts':2,
            'cumulative_usage_totals':{'total_tokens':100}})
        self.refresh_manifest()

    def refresh_manifest(self):
        write(self.parent/'artifact_manifest.json',
              {p:h for p,h in inventory(self.parent).items() if p!='artifact_manifest.json'})

    def call(self, extra=(), approve=True):
        args = ['authorize-generation','--case',self.f.case,'--run-id',self.child_id,
                '--resume-from',self.parent_id,'--authorization-output',self.grant,
                '--max-http-calls',str(self.f.limits['max_http_calls']),
                '--max-observed-total-tokens',str(self.f.limits['max_observed_total_tokens']),
                '--approval-evidence',self.proof]
        if approve:
            args += ['--approve']
        with patch.object(self.f.cli,'ROOT',self.f.root), patch.object(sys,'argv',args+list(extra)), \
                contextlib.redirect_stdout(io.StringIO()) as stream:
            self.f.cli.main()
        return stream.getvalue()

    def resolve(self):
        return self.f.runner.resolve(self.f.case,'clean',generation_config=self.f.cfgrel,
                                     authorization=self.grant)

    def test_preview_preserves_parent_and_does_not_authorize_or_prepare_child(self):
        before = inventory(self.parent)
        output = self.call(approve=False)
        grant,_ = json.JSONDecoder().raw_decode(output)
        self.assertEqual(grant['requested_generation']['resume_from'],self.parent_id)
        self.assertEqual(grant['requested_generation']['parent_manifest_sha256'],
                         sha256(self.parent/'artifact_manifest.json'))
        self.assertFalse((self.f.root/self.grant).exists())
        self.assertFalse(self.child.exists())
        self.assertEqual(inventory(self.parent),before)

    def test_current_proof_and_exact_unchanged_caps_are_required(self):
        for args in (['--approval-evidence','data/missing.md'],
                     ['--max-http-calls',str(self.f.limits['max_http_calls']+1)],
                     ['--max-observed-total-tokens',str(self.f.limits['max_observed_total_tokens']-1)]):
            with self.subTest(args=args),self.assertRaises(SystemExit):
                self.call(args)
        self.assertFalse((self.f.root/self.grant).exists())

    def test_new_generation_config_or_transport_is_not_allowed_for_resume(self):
        for args in (['--generation-config',self.f.cfgrel],['--proxy-mode','direct']):
            with self.subTest(args=args),self.assertRaisesRegex(SystemExit,'inherit'):
                self.call(args)

    def test_new_grant_resolves_and_preserves_original_parent_gate(self):
        before = (self.f.root/self.f.output).read_bytes()
        self.call()
        bundle,_,_,config = self.resolve()
        self.assertEqual(bundle['case']['execution_gate'],self.grant)
        self.assertEqual(config['max_http_calls'],self.f.limits['max_http_calls'])
        self.assertEqual((self.f.root/self.f.output).read_bytes(),before)
        grant = read(self.f.root/self.grant)
        proof = {'path':self.proof,'sha256':sha256(self.f.root/self.proof)}
        self.assertEqual(grant['requested_generation']['approval_evidence'],proof)
        self.assertEqual(grant['fresh_budget_authorization']['approval_evidence'],proof)

    def test_parent_manifest_gate_configuration_input_or_proof_drift_is_rejected(self):
        self.call()
        paths = [self.parent/'artifact_manifest.json',self.f.root/self.f.output,
                 self.parent/'config.json',self.parent/'input_manifest.json',self.f.root/self.proof]
        for path in paths:
            before = path.read_bytes()
            path.write_bytes(before+b'\n')
            with self.subTest(path=path),self.assertRaises((ValueError,OSError)):
                self.resolve()
            path.write_bytes(before)

    def test_source_admission_drift_and_ordered_source_changes_are_rejected(self):
        before = self.f.gatepath.read_bytes()
        self.f.gatepath.write_bytes(before+b'\n')
        with self.assertRaisesRegex(ValueError,'authorization'):
            self.call()
        self.f.gatepath.write_bytes(before)
        path = self.parent/'input_manifest.json'
        manifest = read(path)
        manifest['inputs'].reverse()
        write(path,manifest)
        self.refresh_manifest()
        with self.assertRaisesRegex(ValueError,'ordered sources'):
            self.call()

    def test_selected_model_window_and_taxonomy_changes_are_rejected(self):
        original = read(self.f.root/self.f.cfgrel)
        for field in ('model','window'):
            config = copy.deepcopy(original)
            if field=='model':
                config['llm']['model']='invented-other-model'
            else:
                config['pipeline']['max_chars_per_chunk']+=1
            write(self.f.root/self.f.cfgrel,config)
            with self.subTest(field=field),self.assertRaises(ValueError):
                self.call()
        write(self.f.root/self.f.cfgrel,original)
        taxonomy = Path(original['pipeline']['skill_taxonomy_path'])
        before = taxonomy.read_bytes()
        taxonomy.write_bytes(before+b'\n')
        with self.assertRaisesRegex(ValueError,'generation settings'):
            self.call()

    def test_tampered_child_provenance_and_budget_are_rejected(self):
        self.call()
        path=self.f.root/self.grant
        original=read(path)
        for field in ('parent-manifest','parent-gate','parent-config','parent-input','budget','repeat','task'):
            grant=copy.deepcopy(original)
            request=grant['requested_generation']
            record=grant['continuation_authorization']
            if field=='parent-manifest':
                request['parent_manifest_sha256']='0'*64
            elif field=='parent-gate':
                record['parent_authorization']['sha256']='0'*64
            elif field=='parent-config':
                record['parent_configuration_sha256']='0'*64
            elif field=='parent-input':
                record['parent_input_manifest_sha256']='0'*64
            elif field=='budget':
                request['max_http_calls']+=1
            elif field=='repeat':
                request['repeat']=2
            else:
                grant['task_id']='invented-other-task'
            write(path,grant)
            with self.subTest(field=field),self.assertRaises(ValueError):
                self.resolve()

    def test_actual_existing_prepare_preserves_ledger_and_captures_nonindependent_recipe(self):
        self.call()
        parent_before=inventory(self.parent)
        grant_before=(self.f.root/self.f.output).read_bytes()
        with patch.dict('os.environ',{self.f.config['credential_env']:'fixture-only'}), \
                patch('degradation_lab.adapter.execute',return_value=0) as execute:
            target,code=self.f.runner.run(self.f.case,'clean',self.child_id,resume_from=self.parent_id,
                authorization=self.grant,resume_budget=self.f.limits)
        self.assertEqual((target,code),(self.child,0))
        execute.assert_called_once_with(target)
        resume=read(target/'resume.json')
        self.assertEqual(resume['prior_http_attempts'],2)
        self.assertEqual(resume['prior_usage_totals']['total_tokens'],100)
        self.assertEqual(resume['budget_before'],resume['budget_after'])
        self.assertEqual(read(target/'case.json')['execution_gate'],self.grant)
        captured=read(target/'bank_build.json')
        self.assertFalse(captured['build_run']['independent_generation'])
        self.assertEqual(captured['build_run']['parent_run_id'],self.parent_id)
        self.assertEqual(captured['recipe']['conditions']['initial_store']['kind'],'resume_checkpoint')
        self.assertEqual(captured['recipe']['conditions']['model_visible_metadata']['lab_run_id'],self.parent_id)
        self.assertEqual(inventory(self.parent),parent_before)
        self.assertEqual((self.f.root/self.f.output).read_bytes(),grant_before)

    def test_parent_exact_request_run_or_caps_drift_is_rejected(self):
        path=self.f.root/self.f.output
        original=read(path)
        for field in ('run_id','max_http_calls','configuration_sha256'):
            grant=copy.deepcopy(original)
            grant['requested_generation'][field]='wrong' if field!='max_http_calls' else 1
            write(path,grant)
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,'parent exact'):
                self.call()
        write(path,original)

    def test_child_grant_for_another_run_is_rejected_before_prepare(self):
        self.call()
        path=self.f.root/self.grant
        grant=read(path)
        grant['requested_generation']['run_id']='other-child'
        write(path,grant)
        with patch.dict('os.environ',{self.f.config['credential_env']:'fixture-only'}), \
                patch('degradation_lab.resume.prepare_resume',side_effect=AssertionError('No preparation')):
            with self.assertRaisesRegex(RuntimeError,'not authorized'):
                self.f.runner.run(self.f.case,'clean',self.child_id,resume_from=self.parent_id,
                                  authorization=self.grant)
        self.assertFalse(self.child.exists())

    def test_original_fresh_grant_does_not_authorize_child_execution(self):
        with patch.dict('os.environ',{self.f.config['credential_env']:'fixture-only'}), \
                patch('degradation_lab.adapter.execute',side_effect=AssertionError('No model execution')):
            with self.assertRaisesRegex(RuntimeError,'not authorized'):
                self.f.runner.run(self.f.case,'clean',self.child_id,resume_from=self.parent_id)
        self.assertFalse(self.child.exists())

    def test_incomplete_expand_and_zero_complete_windows_still_refuse_resume(self):
        calls=read(self.parent/'model_calls.json')
        calls[-1]['success']=True
        calls.append({'number':3,'success':False,'stack':[{'function':'_expand_planned_skill'}]})
        write(self.parent/'model_calls.json',calls)
        write(self.parent/'http/003/request.json',read(self.parent/'http/002/request.json'))
        self.refresh_manifest()
        with self.assertRaisesRegex(ValueError,'uncheckpointed calls'):
            prepare_resume(self.f.root,self.parent_id,self.child_id)
        self.assertFalse(self.child.exists())
        (self.checkpoint/'extract/windows/document-1/window-1.json').unlink()
        self.refresh_manifest()
        with self.assertRaisesRegex(ValueError,'Missing or changed completed'):
            prepare_resume(self.f.root,self.parent_id,self.child_id)
        self.assertFalse(self.child.exists())

    def test_existing_lab_resume_cli_passes_explicit_grant_to_existing_runner(self):
        from degradation_lab import cli
        with patch.object(sys,'argv',['lab.py','--root',str(self.f.root),'resume','--run',self.parent_id,
            '--run-id',self.child_id,'--authorization',self.grant]), \
                patch('degradation_lab.runner.ExperimentRunner.run',return_value=(self.child,0)) as run, \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(),0)
        run.assert_called_once_with(self.f.case,'clean',self.child_id,resume_from=self.parent_id,
                                    authorization=self.grant)


if __name__=='__main__':
    unittest.main()

