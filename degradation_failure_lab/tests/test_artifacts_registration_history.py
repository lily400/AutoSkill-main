"""Sealed multi-document registration history; synthetic zero-model fixtures only."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

LAB=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(LAB),str(LAB/'src')]
from degradation_lab.artifacts import inspect_run
from degradation_lab.io import read,write,inventory
import test_artifacts_registered_specs as fixture


class RegistrationHistory(unittest.TestCase):
    def setUp(self):
        fixture.RegisteredSpecArtifacts.setUp(self)
        ing=read(self.mid/'ingest/result.json')
        first=ing['documents'][0]['doc_id']
        second='aaa-second-document'
        doc=deepcopy(ing['documents'][0]);doc['doc_id']=second;ing['documents'].append(doc)
        ing['windows'][1]['doc_id']=second
        ext=read(self.mid/'extract/result.json');ext['skill_drafts'][1]['doc_id']=second
        comp=read(self.mid/'compile/result.json');comp['support_records'][1]['doc_id']=second
        for phase,value in [('ingest',ing),('extract',ext),('compile',comp)]:write(self.mid/phase/'result.json',value)
        self.prior=deepcopy(comp['skill_specs'][0]);self.prior.update(status='active',version='0.1.0',description='prior fixture')
        self.prior['metadata'].update(change_action='create',llm_reason='create fixture')
        self.final['version']='0.1.1';self.final['description']='merged fixture';self.final['metadata'].update(change_action='merge',llm_reason='merge fixture')
        self.docfiles=[]
        for pos,(doc_id,spec,action,added) in enumerate([
                (first,self.prior,'create',['support-fixture']),
                (second,self.final,'merge',['support-second'])],1):
            provenance={'entity_type':'skill','entity_id':'skill-fixture',
                        'doc_ids':[first] if pos==1 else [first,second],
                        'support_added':added,'support_conflicts':[],
                        'related_entity_ids':[] if pos==1 else ['skill-fixture']}
            event={'entity_type':'skill','entity_id':'skill-fixture','action':action,
                   'from_version':'' if pos==1 else '0.1.0','to_version':spec['version'],
                   'from_state':'' if pos==1 else 'active','to_state':'active',
                   'summary':action+' fixture','provenance':provenance}
            payload={'doc_id':doc_id,'processed_documents':pos,'total_documents':2,
                     'skipped':False,'errors':[],'skill_specs':[deepcopy(spec)],
                     'change_logs':[event],'provenance_links':[provenance],
                     'lifecycles':[{'skill_id':'skill-fixture','reason':action,'to_state':'active'}],
                     'version_history':[{'entity_id':'skill-fixture','action':action,'status':'active','version':spec['version']}],
                     'upserted_store_skills':[{k:spec[v] for k,v in [('id','skill_id'),('name','name'),
                         ('description','description'),('version','version'),('status','status')]}]}
            path=self.mid/'register/documents'/(doc_id+'.json');write(path,payload);self.docfiles.append(path)
            candidate=deepcopy(spec);candidate.update(skill_id='skill-fixture' if pos==1 else 'incoming',support_ids=added)
            write(self.mid/'register/decisions'/('create.json' if pos==1 else 'merge.json'),
                  {'skill_id':candidate['skill_id'],'action':action,'matched_skill_ids':[] if pos==1 else ['skill-fixture'],
                   'reason':action+' fixture','skill':candidate})
        reg=read(self.mid/'register/result.json');reg['skill_specs']=[self.prior]
        reg['provenance_links']=[read(path)['provenance_links'][0] for path in self.docfiles]
        write(self.mid/'register/result.json',reg);write(self.active,self.final)
        self.canonical.write_text('---\nid: "skill-fixture"\nversion: "0.1.1"\n---\nCONSOLIDATED final body\n',encoding='utf-8')

    def report(self):
        return fixture.RegisteredSpecArtifacts.report(self)

    def mutate(self,path,key,value):
        data=read(path);data[key]=value;write(path,data)

    def rejected(self,path,key,value):
        self.mutate(path,key,value)
        report,_=self.report()
        self.assertFalse(report['checks']['registration_history'])
        self.assertFalse(report['checks']['registered_spec_consistency'])
        self.assertTrue(report['registration_history_error'])

    def test_document_event_order_resolves_stale_aggregate_without_mutating_it(self):
        before=(self.mid/'register/result.json').read_bytes()
        report,exports=self.report()
        for key in ('registration_history','registered_spec_consistency','final_bodies_preserved','evidence_quotes',
                    'evidence_excerpts_preserved','registered_spec_links','final_provenance'):
            self.assertTrue(report['checks'][key],key)
        self.assertEqual(exports['registered_skill_specs'],[self.final])
        self.assertEqual(exports['registration']['skill_specs'],[self.prior])
        self.assertEqual((self.mid/'register/result.json').read_bytes(),before)
        self.assertEqual([x['to_version'] for x in report['registration_history']['verified_transitions']],['0.1.0','0.1.1'])
        self.assertEqual(report['registration_history']['updated_skill_ids'],['skill-fixture'])

    def test_live_registry_is_only_a_comparison_target(self):
        changed=read(self.active);changed['description']='forged';write(self.active,changed)
        report,_=self.report();self.assertTrue(report['checks']['registration_history'])
        self.assertFalse(report['checks']['registered_spec_consistency'])

    def test_canonical_body_tamper_still_blocks(self):
        self.canonical.write_text('---\nid: "skill-fixture"\n---\nforged\n',encoding='utf-8')
        report,_=self.report();self.assertTrue(report['checks']['registration_history'])
        self.assertFalse(report['checks']['final_bodies_preserved'])

    def test_evidence_support_tamper_still_blocks(self):
        data=read(self.evidence);data['supports']=data['supports'][:1];write(self.evidence,data)
        report,_=self.report();self.assertFalse(report['checks']['evidence_quotes'])

    def test_evidence_quote_tamper_still_blocks(self):
        data=read(self.evidence);data['supports'][1]['quote']='forged quote';write(self.evidence,data)
        report,_=self.report();self.assertFalse(report['checks']['evidence_excerpts_preserved'])

    def test_missing_change_event_blocks(self):self.rejected(self.docfiles[1],'change_logs',[])
    def test_missing_version_history_blocks(self):self.rejected(self.docfiles[1],'version_history',[])
    def test_missing_lifecycle_blocks(self):self.rejected(self.docfiles[1],'lifecycles',[])
    def test_missing_upsert_blocks(self):self.rejected(self.docfiles[1],'upserted_store_skills',[])
    def test_missing_provenance_blocks(self):self.rejected(self.docfiles[1],'provenance_links',[])
    def test_duplicate_document_position_blocks(self):self.rejected(self.docfiles[1],'processed_documents',1)
    def test_noninteger_document_position_blocks(self):self.rejected(self.docfiles[1],'processed_documents','2')
    def test_failed_document_blocks(self):self.rejected(self.docfiles[1],'errors',[{'error':'fixture failure'}])

    def test_missing_document_blocks(self):
        self.docfiles[1].unlink();report,_=self.report();self.assertFalse(report['checks']['registration_history'])

    def test_missing_decision_blocks(self):
        (self.mid/'register/decisions/merge.json').unlink()
        report,_=self.report();self.assertFalse(report['checks']['registration_history'])

    def test_decision_body_and_history_body_cannot_disagree(self):
        path=self.mid/'register/decisions/merge.json';data=read(path);data['skill']['skill_body']='forged';write(path,data)
        report,_=self.report();self.assertFalse(report['checks']['registration_history'])

    def test_wrong_version_ancestry_blocks(self):
        data=read(self.docfiles[1]);data['change_logs'][0]['from_version']='9.0.0';write(self.docfiles[1],data)
        report,_=self.report();self.assertFalse(report['checks']['registration_history'])

    def test_support_union_cannot_be_extended_without_decision(self):
        data=read(self.docfiles[1]);data['skill_specs'][0]['support_ids'].append('foreign');write(self.docfiles[1],data)
        report,_=self.report();self.assertFalse(report['checks']['registration_history'])

    def test_raw_aggregate_must_be_a_real_historical_version(self):
        data=read(self.mid/'register/result.json');data['skill_specs'][0]['skill_body']='forged';write(self.mid/'register/result.json',data)
        report,_=self.report();self.assertFalse(report['checks']['registration_history'])

    def test_unsealed_document_content_blocks_even_if_other_records_match(self):
        manifest=inventory(self.run);manifest.pop('artifact_manifest.json',None);write(self.run/'artifact_manifest.json',manifest)
        data=read(self.docfiles[1]);data['skill_specs'][0]['description']='unsealed';write(self.docfiles[1],data)
        report,_=inspect_run(self.root,self.run.name)
        self.assertFalse(report['checks']['saved_artifact_hashes']);self.assertFalse(report['checks']['registration_history'])


if __name__=='__main__':unittest.main()