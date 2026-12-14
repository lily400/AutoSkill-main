"""Sanctuary continuation downstream contracts; private ASdoc fixtures, no real snapshots."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

LAB=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(LAB),str(LAB/'src'),str(LAB/'tests')]
import test_b1_sanctuary_authorization as fixtures
from degradation_lab.io import read,write,sha256
from downstream_eval.sgb.task_adapters.audited import sanctuary002 as adapter


class Continuation(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.SanctuaryB1Authorization('test_preview_has_no_new_grant_or_budget')
        self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.root=self.f.root;self.parent=self.f.run.parent/'prior-fixture'
        write(self.parent/'artifact_manifest.json',{'fixture':'Invented parent only'})
        write(self.parent/'execution.json',{'http_attempts':7,'usage_totals':{'total_tokens':123}})
        self.resume={'parent_run_id':'prior-fixture',
            'parent_manifest_sha256':sha256(self.parent/'artifact_manifest.json'),
            'prior_http_attempts':7,'prior_usage_totals':{'total_tokens':123},
            'budget_before':dict(self.f.config),'budget_after':dict(self.f.config)}
        write(self.f.run/'resume.json',self.resume)
        self.gate=read(self.root/'data/generation.json')
        self.gate['requested_generation'].update(resume_from='prior-fixture',
            parent_manifest_sha256=self.resume['parent_manifest_sha256'])
        self.gate['continuation_authorization']={'authorization_status':'AUTHORIZED',
                                                'approval_evidence':self.f.genproof}
        write(self.root/'data/generation.json',self.gate)
        from degradation_lab.runner import ExperimentRunner
        self.engine=ExperimentRunner(self.root)
        self.engine.resolve.return_value=({'case':read(self.f.run/'case.json')},{},{},self.f.config)
        self.engine.resume_context.return_value=({},self.parent,{},self.f.config)
        self.lineage=[{'run_id':'b1fixture','manifest_sha256':'fixture-child'},
            {'run_id':'prior-fixture','manifest_sha256':self.resume['parent_manifest_sha256']}]
        self.recipe={'recipe_id':self.f.binding['recipe_id'],'conditions':{'initial_store':{
            'kind':'resume_checkpoint','parent_run_id':'prior-fixture',
            'parent_manifest_sha256':self.resume['parent_manifest_sha256']}}}
        self.payload={'recipe':deepcopy(self.recipe),'build_run':{'run_id':'b1fixture',
            'independent_generation':False,'lineage':deepcopy(self.lineage)}}
        self.verified=(None,None,None,None,self.lineage)
        self.source={'source_set_id':self.f.binding['source_set_id']}
        self.f.bank._run_recipe.return_value=(self.verified,self.source,self.recipe)
        self.f.bank.snapshot.return_value={'payload':self.payload}

    def preview(self):
        return self.f.grant(False)['grant']

    def test_verified_child_records_lineage_same_caps_and_inherited_consumption(self):
        grant=self.preview()
        self.assertFalse(grant['independent_generation'])
        self.assertEqual(grant['generation_lineage'],self.lineage)
        self.assertEqual(grant['generation_continuation']['cumulative_limits'],self.f.config)
        self.assertEqual(grant['generation_continuation']['inherited_http_attempts'],7)
        self.assertEqual(grant['generation_continuation']['inherited_usage_totals'],{'total_tokens':123})
        self.assertEqual(grant['generation_approval_evidence'],self.f.genproof)
        self.assertEqual(grant['max_http_calls'],12)
        self.engine.resume_context.assert_called_once_with('prior-fixture')
        self.f.bank._run_recipe.assert_called_once_with('b1fixture')
        self.f.bank.snapshot.assert_called_once_with(self.f.binding['snapshot_id'])

    def test_original_independent_branch_is_unchanged(self):
        gate=deepcopy(self.gate);gate['requested_generation'].pop('resume_from')
        gate['requested_generation'].pop('parent_manifest_sha256');gate.pop('continuation_authorization')
        write(self.root/'data/generation.json',gate);(self.f.run/'resume.json').unlink()
        grant=self.preview()
        self.assertNotIn('generation_lineage',grant)
        self.engine.resume_context.assert_not_called();self.f.bank._run_recipe.assert_not_called()

    def test_child_parent_recipe_snapshot_validation_failures_propagate(self):
        for method in (self.engine.resolve,self.engine.resume_context,self.f.bank._run_recipe,self.f.bank.snapshot):
            method.side_effect=ValueError('Existing strict boundary refused')
            with self.assertRaisesRegex(ValueError,'strict boundary'):self.preview()
            method.side_effect=None

    def test_missing_or_inconsistent_continuation_context_is_rejected(self):
        for field in ('resume_from','continuation_authorization','case'):
            gate=deepcopy(self.gate)
            if field=='resume_from':gate['requested_generation'].pop(field)
            elif field=='continuation_authorization':gate.pop(field)
            else:self.engine.resolve.return_value=({'case':{}},{},{},self.f.config)
            write(self.root/'data/generation.json',gate)
            with self.subTest(field=field),self.assertRaisesRegex(RuntimeError,'provenance is incomplete'):
                self.preview()
            self.engine.resolve.return_value=({'case':read(self.f.run/'case.json')},{},{},self.f.config)
        write(self.root/'data/generation.json',self.gate);(self.f.run/'resume.json').unlink()
        with self.assertRaisesRegex(RuntimeError,'provenance is incomplete'):self.preview()

    def test_parent_checkpoint_budget_and_consumption_cannot_change(self):
        changes={'parent_run_id':'wrong','parent_manifest_sha256':'0'*64,'prior_http_attempts':0,
            'prior_usage_totals':{'total_tokens':0},'budget_before':dict(self.f.config,max_http_calls=151),
            'budget_after':dict(self.f.config,max_http_calls=151)}
        for field,value in changes.items():
            resume=deepcopy(self.resume);resume[field]=value;write(self.f.run/'resume.json',resume)
            with self.subTest(field=field),self.assertRaisesRegex(RuntimeError,'lineage or cumulative'):
                self.preview()

    def test_source_snapshot_recipe_identity_and_nonindependent_lineage_are_required(self):
        for field in ('source','recipe','initial','independent','run','lineage','child','parent'):
            payload=deepcopy(self.payload);recipe=deepcopy(self.recipe);source=deepcopy(self.source)
            lineage=deepcopy(self.lineage)
            if field=='source':source['source_set_id']='foreign'
            elif field=='recipe':payload['recipe']['recipe_id']='other'
            elif field=='initial':
                recipe['conditions']['initial_store']={'kind':'empty'};payload['recipe']=recipe
            elif field=='independent':payload['build_run']['independent_generation']=True
            elif field=='run':payload['build_run']['run_id']='other'
            elif field=='lineage':payload['build_run']['lineage']=lineage[:1]
            else:
                lineage[0 if field=='child' else 1]['run_id']='wrong'
                payload['build_run']['lineage']=lineage
            self.f.bank._run_recipe.return_value=((None,None,None,None,lineage),source,recipe)
            self.f.bank.snapshot.return_value={'payload':payload}
            with self.subTest(field=field),self.assertRaisesRegex(RuntimeError,'lineage or cumulative'):
                self.preview()

    def test_current_proof_and_frozen_profile_revalidate_full_continuation(self):
        result,output=self.f.prepared()
        self.assertFalse(read(self.root/result['path'])['independent_generation'])
        self.assertEqual(self.f.check(output)['status'],'AUTHORIZED')
        self.engine.resume_context.side_effect=ValueError('Parent changed after freeze')
        with self.assertRaisesRegex(ValueError,'Parent changed'):self.f.check(output)
        self.engine.resume_context.side_effect=None
        (self.root/'generation-approval.json').write_bytes(b'{"changed":true}')
        with self.assertRaisesRegex(RuntimeError,'approval provenance'):self.preview()


if __name__=='__main__':unittest.main()

