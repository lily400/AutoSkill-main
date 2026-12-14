"""Private zero-model registration-continuation fixtures; no experiment execution."""
import json,os,shutil,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
LAB=Path(__file__).resolve().parents[1];sys.path[:0]=[str(LAB),str(LAB/'src')]
from degradation_lab.artifacts import _registration_continuation,inspect_run
from degradation_lab.io import read,write,inventory,sha256
from degradation_lab.resume import window_key
from test_framework import fixture_catalog

class RegistrationAudit(unittest.TestCase):
 def setUp(self):
  temp=tempfile.TemporaryDirectory(prefix='resume-audit-',dir=r'D:\ASdoc' if os.name=='nt' else None);self.addCleanup(temp.cleanup);self.root=Path(temp.name);fixture_catalog(self.root)
  for target in ('socket.create_connection','socket.socket.connect','urllib.request.urlopen','subprocess.Popen'):
   g=patch(target,side_effect=AssertionError('No network/model/subprocess'));g.start();self.addCleanup(g.stop)
  self.p=self.root/'runs/gen/sgb/case002_fixture/clean/parent';self.c=self.p.parent/'child';self.p.mkdir(parents=True);self.c.mkdir()
  self.cfg={'pipeline':{},'llm':{'model':'fixture'},'max_http_calls':8,'max_observed_total_tokens':200};self.old={**self.cfg,'max_http_calls':4,'max_observed_total_tokens':100}
  self.case={'generation_config':'base.json','execution_gate':'grant.json'};cp=self.p/'SkillBank/.runtime/intermediate_runs/checkpoint'
  self.w={'window_id':'w','doc_id':'doc','text':'fixture','span':{'start':0,'end':7}}
  write(cp/'status.json',{'status':'failed','completed_stages':['ingest','extract','compile'],'metadata':{'resume_key':'key'}})
  write(cp/'ingest/result.json',{'documents':[{'doc_id':'doc'}],'windows':[self.w]})
  write(cp/'extract/documents/doc.json',{'complete':True,'failed':False})
  write(cp/'compile/documents/doc.json',{'errors':[],'skipped':False,'skill_specs':[{'skill_id':'cached'},{'skill_id':'new'}]})
  write(cp/'register/documents/doc.json',{'skipped':True,'errors':[{'error':'budget'}]})
  write(cp/'register/decisions/cached.json',{'skill_id':'cached','skill':{'skill_id':'cached'}})
  for phase in ('extract','compile','register'):write(cp/phase/'result.json',{'upserted_store_skills':[]})
  calls=[self.call(self.p,n,f,'cached') for n,f in enumerate(('_outline_matches_from_llm','_plan_unit_skills','_compile_group','classify_change'),1)]
  write(self.p/'model_calls.json',calls);write(self.p/'config.json',self.old);write(self.p/'status.json',{'state':'FAILED'})
  write(self.p/'invocation.json',self.inv('parent',[]));write(self.p/'official_result.json',{'status':'partial','errors':[],'skipped_documents':0,'reused_nodes':[],'intermediate':{'run_id':'checkpoint','run_dir':str(cp)}})
  for name in ('input_manifest.json','sources.json','condition.json','conditions.json','rules.json'):write(self.p/name,{'private_fixture':name})
  self.usage={'prompt_tokens':40,'completion_tokens':12,'total_tokens':52};write(self.p/'execution.json',{'exit_code':2,'http_attempts':4,'usage_totals':self.usage,'cumulative_http_attempts':4,'cumulative_usage_totals':self.usage});self.seal(self.p)
  for name in ('input_manifest.json','sources.json','condition.json','conditions.json','rules.json'):shutil.copyfile(self.p/name,self.c/name)
  seed=inventory(self.p/'SkillBank');shutil.copytree(self.p/'SkillBank',self.c/'SkillBank');cc=self.c/'SkillBank/.runtime/intermediate_runs/checkpoint'
  write(cc/'status.json',{'status':'completed','metadata':{'resume_key':'key','resumed_from_run_id':'checkpoint'}})
  write(cc/'register/result.json',{'upserted_store_skills':[{'id':'new'}]});write(self.c/'SkillBank/.runtime/document_registry/skills/new.json',{'skill_id':'new','status':'active'})
  self.resume={'parent_run_id':'parent','parent_path':str(self.p),'parent_manifest_sha256':sha256(self.p/'artifact_manifest.json'),'checkpoint_id':'checkpoint','resume_key':'key','completed_registration_doc_ids':[],'cached_registration_decision_ids':['cached'],'completed_window_ids':['w'],'completed_window_keys':[window_key({'excerpt':'fixture','section':{'span':self.w['span']}})],'pending_window_ids':[],'excluded_checkpoint_artifacts':{},'budget_replayed_call_numbers':[],'seed_skillbank':seed,'prior_http_attempts':4,'prior_usage_totals':self.usage,'budget_before':{k:self.old[k] for k in ('max_http_calls','max_observed_total_tokens')},'budget_after':{k:self.cfg[k] for k in ('max_http_calls','max_observed_total_tokens')}}
  write(self.c/'resume.json',self.resume);iv=self.inv('child',sorted(seed));iv['resume_from']='parent';write(self.c/'invocation.json',iv)
  write(self.c/'config.json',self.cfg);write(self.c/'case.json',self.case);write(self.c/'status.json',{'state':'COMPLETED'})
  write(self.c/'official_result.json',{'status':'completed','errors':[],'intermediate':{'run_id':'checkpoint','run_dir':str(cc),'resumed':True}})
  write(self.c/'model_calls.json',[self.call(self.c,1,'classify_change','new')]);write(self.c/'execution.json',{'exit_code':0,'http_attempts':1,'http_successes':1,'usage_totals':{'prompt_tokens':10,'completion_tokens':3,'total_tokens':13},'cumulative_http_attempts':5,'cumulative_usage_totals':{'prompt_tokens':50,'completion_tokens':15,'total_tokens':65}})
  write(self.root/'grant.json',{'continuation_authorization':{'fixture':'public resolve validates proof'},'requested_generation':{'run_id':'child','resume_from':'parent','parent_manifest_sha256':self.resume['parent_manifest_sha256']}});self.seal(self.c)
  g=patch('degradation_lab.runner.ExperimentRunner.resolve',return_value=({'case':self.case},{},{},self.cfg));self.auth=g.start();self.addCleanup(g.stop)
 def inv(self,name,entries):return {'case_id':'case002_fixture','condition_id':'clean','run_id':name,'execution_kind':'official','real_generation':True,'initial_store_entries':entries}
 def call(self,path,n,function,candidate):
  write(path/'http'/f'{n:03d}'/'request.json',{'messages':[{'role':'user','content':json.dumps({'candidate_skill':{'skill_id':candidate}})}]});f=path/'http'/f'{n:03d}'/'response.json';f.write_text('{}',encoding='utf-8')
  return {'number':n,'success':True,'response_id':'fixture','returned_body_unchanged':True,'response_sha256':sha256(f),'usage':{'prompt_tokens':10,'completion_tokens':3,'total_tokens':13},'stack':[{'function':v} for v in ([function,'register_versions'] if function=='classify_change' else [function])]}
 def seal(self,path):
  x=inventory(path);x.pop('artifact_manifest.json',None);write(path/'artifact_manifest.json',x)
 def change(self,path,key,value):
  x=read(path);x[key]=value;write(path,x);self.seal(self.c)
 def audit(self):return _registration_continuation(self.root,self.c)
 def rejected(self,path,key,value,reason):
  self.change(path,key,value)
  with self.assertRaisesRegex((ValueError,RuntimeError),reason):self.audit()
 def test_valid(self):
  proof,calls=self.audit();self.assertFalse(proof['independent_generation']);self.assertEqual(len(calls),4);self.auth.assert_called_once()
 def test_parent_tamper(self):
  write(self.p/'config.json',{'tampered':True})
  with self.assertRaisesRegex(ValueError,'history changed'):self.audit()
 def test_parent_manifest(self):self.rejected(self.c/'resume.json','parent_manifest_sha256','0'*64,'identity differs')
 def test_seed(self):self.rejected(self.c/'resume.json','seed_skillbank',{},'seed differs')
 def test_exclusions(self):self.rejected(self.c/'resume.json','excluded_checkpoint_artifacts',{'foreign':'0'*64},'seed differs')
 def test_entries(self):self.rejected(self.c/'invocation.json','initial_store_entries',[],'seed differs')
 def test_checkpoint(self):self.rejected(self.c/'resume.json','resume_key','other','identity differs')
 def test_cached(self):self.rejected(self.c/'resume.json','cached_registration_decision_ids',[],'cached decisions')
 def test_completed_docs(self):self.rejected(self.c/'resume.json','completed_registration_doc_ids',['doc'],'cached decisions')
 def test_windows(self):self.rejected(self.c/'resume.json','completed_window_keys',['other'],'window exposure')
 def test_resend(self):self.rejected(self.c/'http/001/request.json','messages',[{'role':'user','content':json.dumps({'candidate_skill':{'skill_id':'cached'}})}],'resend a cached')
 def test_outline(self):
  x=read(self.c/'model_calls.json');x[0]['stack']=[{'function':'_outline_matches_from_llm'}];write(self.c/'model_calls.json',x);self.seal(self.c)
  with self.assertRaisesRegex(RuntimeError,'Outline'):self.audit()
 def test_compile(self):
  x=read(self.c/'model_calls.json');x[0]['stack']=[{'function':'compile_skills'}];write(self.c/'model_calls.json',x);self.seal(self.c)
  with self.assertRaisesRegex(RuntimeError,'extraction/compilation'):self.audit()
 def test_prior_usage(self):self.rejected(self.c/'resume.json','prior_http_attempts',0,'inherited usage')
 def test_cumulative(self):self.rejected(self.c/'execution.json','cumulative_http_attempts',1,'cumulative execution')
 def test_usage(self):self.rejected(self.c/'execution.json','usage_totals',{'total_tokens':12},'cumulative execution')
 def test_authorization(self):
  self.auth.side_effect=ValueError('Exact authorization changed')
  with self.assertRaisesRegex(ValueError,'authorization changed'):self.audit()
 def test_grant_run(self):
  x=read(self.root/'grant.json');x['requested_generation']['run_id']='other';write(self.root/'grant.json',x)
  with self.assertRaisesRegex(ValueError,'exact authorization'):self.audit()
 def test_config(self):self.rejected(self.c/'config.json','llm',{'model':'different'},'exact authorization')
 def test_root_empty(self):
  self.change(self.p/'invocation.json','initial_store_entries',['foreign']);self.seal(self.p);self.change(self.c/'resume.json','parent_manifest_sha256',sha256(self.p/'artifact_manifest.json'))
  with self.assertRaisesRegex(ValueError,'root was not'):self.audit()


 def test_child_frozen_source_manifest_must_match_parent(self):self.rejected(self.c/'input_manifest.json','foreign',True,'source/condition exposure')
 def test_child_condition_must_match_parent(self):self.rejected(self.c/'condition.json','foreign',True,'source/condition exposure')
 def test_inherited_tokens_must_equal_parent(self):self.rejected(self.c/'resume.json','prior_usage_totals',{'total_tokens':0},'inherited usage')
 def test_http_cap_accounts_for_prior_requests(self):
  cfg={**self.cfg,'max_http_calls':4};self.change(self.c/'config.json','max_http_calls',4);self.change(self.c/'resume.json','budget_after',{'max_http_calls':4,'max_observed_total_tokens':200});self.auth.return_value=({'case':self.case},{},{},cfg)
  with self.assertRaisesRegex(ValueError,'cumulative budget'):self.audit()
 def test_response_bytes_must_match_record(self):
  (self.c/'http/001/response.json').write_text('changed',encoding='utf-8');self.seal(self.c)
  with self.assertRaisesRegex(ValueError,'request/response'):self.audit()
 def test_cumulative_token_total_is_exact(self):self.rejected(self.c/'execution.json','cumulative_usage_totals',{'prompt_tokens':50,'completion_tokens':15,'total_tokens':64},'cumulative execution')

class RequiredFacts(unittest.TestCase):
 def setUp(self):
  from test_artifacts_registered_specs import RegisteredSpecArtifacts
  RegisteredSpecArtifacts.setUp(self)
 def test_independent(self):
  report,_=inspect_run(self.root,self.run.name);self.assertTrue(report['checks']['fresh_skillbank']);self.assertIn('fresh_skillbank',report['required_checks'])
 def test_resume_requires_proof_not_fresh(self):
  write(self.run/'resume.json',{})
  with patch('degradation_lab.artifacts._registration_continuation',side_effect=ValueError('invalid proof')):report,_=inspect_run(self.root,self.run.name)
  self.assertFalse(report['checks']['fresh_skillbank']);self.assertNotIn('fresh_skillbank',report['required_checks']);self.assertFalse(report['checks']['registration_continuation_verified']);self.assertIn('registration_continuation_verified',report['required_checks'])
 def test_inherited_stage(self):
  write(self.run/'resume.json',{});x=read(self.run/'config.json');x['pipeline']['section_outline_mode']='llm';write(self.run/'config.json',x)
  calls=[('parent',{'number':1,'success':True,'stack':[{'function':'_outline_matches_from_llm'}]})]
  with patch('degradation_lab.artifacts._registration_continuation',return_value=({'kind':'registration_continuation','independent_generation':False},calls)):report,_=inspect_run(self.root,self.run.name)
  self.assertTrue(report['checks']['model_stage_ingest']);self.assertEqual(report['stage_model_evidence']['ingest']['current'],[]);self.assertEqual(report['stage_model_evidence']['ingest']['inherited'],[{'run_id':'parent','call_number':1}])

if __name__=='__main__':unittest.main()
