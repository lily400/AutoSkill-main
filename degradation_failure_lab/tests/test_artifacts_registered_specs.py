"""Registration-stage consolidation checks; private synthetic fixtures only."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
import test_artifacts_upstream_paths as fixture

LAB=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(LAB),str(LAB/'src')]
from degradation_lab.artifacts import inspect_run
from degradation_lab.io import read,write,inventory


class RegisteredSpecArtifacts(unittest.TestCase):
    def setUp(self):
        fixture.ArtifactUpstreamPaths.setUp(self)
        self.mid=self.run/'SkillBank/.runtime/intermediate_runs/fixture'
        ing=read(self.mid/'ingest/result.json');ext=read(self.mid/'extract/result.json');comp=read(self.mid/'compile/result.json')
        window=deepcopy(ing['windows'][0]);window['window_id']='window-second';ing['windows'].append(window)
        draft=deepcopy(ext['skill_drafts'][0]);draft.update(draft_id='draft-second',support_ids=['support-second']);ext['skill_drafts'].append(draft)
        support=deepcopy(comp['support_records'][0]);support.update(support_id='support-second',excerpt='second fixture quote')
        support['metadata']['window_id']='window-second';comp['support_records'].append(support)
        spec=deepcopy(comp['skill_specs'][0]);spec.update(skill_id='skill-absorbed',skill_body='second compiled body',support_ids=['support-second'])
        spec['metadata']['source_draft_ids']=['draft-second'];comp['skill_specs'].append(spec)
        self.compiled=deepcopy(comp['skill_specs'])
        self.final=deepcopy(comp['skill_specs'][0]);self.final.update(skill_body='CONSOLIDATED final body',
            support_ids=['support-fixture','support-second'],status='active',version='0.1.0')
        self.final['metadata']['source_draft_ids']=['draft-fixture','draft-second']
        reg=read(self.mid/'register/result.json');reg['skill_specs']=[self.final]
        for phase,value in [('ingest',ing),('extract',ext),('compile',comp),('register',reg)]:write(self.mid/phase/'result.json',value)
        self.active=self.run/'SkillBank/.runtime/document_registry/skills/skill-fixture.json';write(self.active,self.final)
        self.canonical=self.run/'SkillBank/Users/fixture-user/fixture-skill/SKILL.md'
        self.canonical.write_text('---\nid: "skill-fixture"\nversion: "0.1.0"\n---\nCONSOLIDATED final body\n',encoding='utf-8')
        self.evidence=self.run/'SkillBank/visible/references/evidence_manifest.json'
        write(self.evidence,{'skill_id':'skill-fixture','supports':[
            {'support_id':'support-fixture','quote':'fixture --flag'},
            {'support_id':'support-second','quote':'second fixture quote'}]})

    def report(self):
        manifest=inventory(self.run);manifest.pop('artifact_manifest.json',None)
        write(self.run/'artifact_manifest.json',manifest)
        report,exports=inspect_run(self.root,self.run.name)
        self.assertEqual(report['status'],'FIXTURE')
        self.assertTrue(report['checks']['saved_artifact_hashes'])
        self.assertFalse(read(self.run/'invocation.json')['real_generation'])
        return report,exports

    def test_consolidation_uses_final_body_evidence_and_complete_trace(self):
        report,exports=self.report()
        for key in ('registered_spec_consistency','registered_spec_links','final_bodies_preserved',
                    'evidence_quotes','evidence_excerpts_preserved','final_provenance','spec_links'):
            self.assertTrue(report['checks'][key],key)
        self.assertEqual(report['counts']['compiled_specs'],2)
        self.assertEqual(report['counts']['registered_skills'],1)
        self.assertEqual(exports['skill_specs'],self.compiled)
        self.assertEqual(exports['registered_skill_specs'],[self.final])
        traces={x['skill_id']:x for x in exports['traceability']}
        final=traces['skill-fixture']
        self.assertEqual(final['spec_stage'],'register')
        self.assertEqual(set(final['support_ids']),{'support-fixture','support-second'})
        self.assertEqual(set(final['source_draft_ids']),{'draft-fixture','draft-second'})
        self.assertEqual(set(final['window_ids']),{'window-fixture','window-second'})
        self.assertFalse(traces['skill-absorbed']['registered'])
        self.assertEqual(traces['skill-absorbed']['spec_stage'],'compile')

    def test_complete_active_dictionary_must_match_even_with_identical_body_and_ids(self):
        active=read(self.active);active['name']='Altered registry metadata';write(self.active,active)
        report,_=self.report();self.assertFalse(report['checks']['registered_spec_consistency'])

    def test_missing_final_spec_never_passes_by_vacuous_filtering(self):
        reg=read(self.mid/'register/result.json');reg['skill_specs']=[];write(self.mid/'register/result.json',reg)
        report,_=self.report()
        for key in ('registered_spec_consistency','registered_spec_links','final_bodies_preserved','evidence_quotes'):
            self.assertFalse(report['checks'][key],key)

    def test_missing_active_registry_record_is_rejected(self):
        self.active.unlink();report,_=self.report();self.assertFalse(report['checks']['registered_spec_consistency'])

    def test_compiled_links_still_have_independent_validation(self):
        comp=read(self.mid/'compile/result.json');comp['skill_specs'][1]['metadata']['source_draft_ids']=['missing-draft']
        write(self.mid/'compile/result.json',comp)
        report,_=self.report();self.assertFalse(report['checks']['spec_links']);self.assertTrue(report['checks']['registered_spec_links'])

    def test_missing_final_support_blocks_registered_links(self):
        reg=read(self.mid/'register/result.json');reg['skill_specs'][0]['support_ids'].append('missing-support')
        write(self.mid/'register/result.json',reg);write(self.active,reg['skill_specs'][0])
        report,_=self.report();self.assertFalse(report['checks']['registered_spec_links'])

    def test_compiled_body_cannot_replace_final_canonical_body(self):
        self.canonical.write_text('---\nid: "skill-fixture"\n---\nfixture body\n',encoding='utf-8')
        report,_=self.report();self.assertFalse(report['checks']['final_bodies_preserved'])

    def test_evidence_ids_and_quotes_follow_final_support_union(self):
        value=read(self.evidence);value['supports']=value['supports'][:1];write(self.evidence,value)
        report,_=self.report();self.assertFalse(report['checks']['evidence_quotes'])
        value['supports'].append({'support_id':'support-second','quote':'wrong quote'});write(self.evidence,value)
        report,_=self.report();self.assertTrue(report['checks']['evidence_quotes']);self.assertFalse(report['checks']['evidence_excerpts_preserved'])

    def test_missing_evidence_is_rejected(self):
        self.evidence.unlink();report,_=self.report();self.assertFalse(report['checks']['evidence_quotes'])
        self.assertFalse(report['checks']['evidence_excerpts_preserved'])

    def test_provenance_event_is_legal_subset_not_entire_final_union(self):
        report,_=self.report();self.assertTrue(report['checks']['final_provenance'])
        reg=read(self.mid/'register/result.json');reg['provenance_links'][0]['support_added']=['foreign-support']
        write(self.mid/'register/result.json',reg)
        report,_=self.report();self.assertFalse(report['checks']['final_provenance'])


if __name__=='__main__':unittest.main()
