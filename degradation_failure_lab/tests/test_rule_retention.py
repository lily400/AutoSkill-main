"""Zero-model behaviour for the isolated Expand experiment."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import httpx

from degradation_lab import rule_ir as ir
from degradation_lab import rule_retention as rr

SOURCE = 'The inlet accepts 20 units.\n\nThe outlet accepts 50 units unless sealed.'
RULE = {
    'fields': {
        'entity': {'state':'STATED', 'value':'inlet','cite':[1]},
        'attribute': {'state':'STATED','value':'accepts','cite':[1]},
        'value': {'state':'STATED','value':'20 units','cite':[1]},
        'polarity': {'state':'STATED','value':'AFFIRMED','cite':[1]},
        'exception': {'state':'NOT_APPLICABLE'},
        'scope': {'state':'UNKNOWN'},
    },
    'quotes':['The inlet accepts 20 units.'],
}


def reply(body, *, why='stop'):
    return dict(id='fixture', model='fixture', choices=[dict(
        finish_reason=why,message={'role':'assistant','content':json.dumps(body)})],
        usage={'prompt_tokens':100,'completion_tokens':20,'total_tokens':120})


class RuleRetentionTests(unittest.TestCase):
    def test_complete_record_keeps_meaning_and_optional_states(self):
        rules, audit = ir.check_rules([RULE], SOURCE)
        self.assertEqual(audit['status'], 'LEXICALLY_LINKED')
        fields = rules[0]['fields']
        self.assertEqual(fields['value']['value'], '20 units')
        self.assertEqual([fields[k]['state'] for k in ('condition','exception','scope')],
                         ['ABSENT','NOT_APPLICABLE','UNKNOWN'])
        self.assertEqual(rules[0]['evidence'][0]['text'], RULE['quotes'][0])
        self.assertIsNone(audit['source_rule_recall'])

    def test_source_spans_resolve_in_both_layouts(self):
        row = deepcopy(RULE)
        row['quotes'] = ['inlet accepts 20 units. The outlet accepts 50 units unless sealed.']
        for text in (SOURCE, ' '.join(SOURCE.split())):
            rules, _ = ir.check_rules([row], text)
            span = rules[0]['evidence'][0]
            self.assertEqual(span['text'], text[span['start']:span['end']])

    def test_absent_wrong_or_substring_value_is_rejected(self):
        for value in ('50 units', '2', '200 units'):
            with self.subTest(value=value):
                row = deepcopy(RULE)
                row['fields']['value']['value'] = value
                rules, audit = ir.check_rules([row], SOURCE)
                self.assertEqual(rules, [])
                self.assertEqual(audit['abstentions'][0]['reason'], 'asserted phrase lacks literal evidence')

    def test_unknown_cannot_assert_an_unseen_value(self):
        row = deepcopy(RULE)
        row['fields']['condition'] = {'state':'UNKNOWN', 'value':'sealed'}
        self.assertEqual(ir.check_rules([row], SOURCE)[0], [])

    def test_cross_span_relation_is_abstained(self):
        row = deepcopy(RULE)
        row['quotes'].append('The outlet accepts 50 units unless sealed.')
        row['fields']['value'] = {'state':'STATED','value':'50 units','cite':[2]}
        rules, audit = ir.check_rules([row], SOURCE)
        self.assertEqual(rules, [])
        self.assertEqual(audit['abstentions'][0]['reason'], 'core relation has no shared source quote')

    def test_lexical_link_does_not_prove_entailment(self):
        row = deepcopy(RULE)
        row['quotes'] = [' '.join(SOURCE.split())]
        row['fields']['value']['value'] = '50 units'
        rules, audit = ir.check_rules([row], SOURCE)
        self.assertEqual(len(rules), 1)
        self.assertEqual(audit['status'],'LEXICALLY_LINKED')
        self.assertIsNone(audit['source_rule_recall'])

    def test_exact_duplicate_coverage_and_condition_survive(self):
        row = deepcopy(RULE)
        row['fields']['entity']['value'] = 'outlet'
        row['fields']['value']['value'] = '50 units'
        row['fields']['exception'] = {'state':'STATED','value':'unless sealed','cite':[1]}
        row['quotes'] = ['The outlet accepts 50 units unless sealed.']
        rules, _ = ir.check_rules([RULE,RULE,row], SOURCE)
        self.assertEqual(len(rules), 2)
        self.assertEqual(len(rules[0]['member_rule_ids']), 2)
        self.assertEqual(rules[1]['fields']['exception']['value'], 'unless sealed')
        with self.assertRaises(ir.RuleError):
            ir.require_coverage(rules,rules[:1])
        result = ir.render_rules(rules)
        ir.verify_rendered(result,rules)
        with self.assertRaises(ir.RuleError):
            ir.verify_rendered(result.replace('50 units','20 units'),rules)

    def test_structured_conflict_requires_abstention(self):
        row = deepcopy(RULE)
        row['fields']['polarity']['value'] = 'NEGATED'
        rows, audit = ir.check_rules([RULE,row], SOURCE)
        self.assertEqual(rows, [])
        self.assertEqual(audit['status'],'ABSTAIN_CONFLICT')

    def window(self, text=SOURCE):
        from AutoSkill4Doc.taxonomy import load_skill_taxonomy
        return dict(original_system='Original Expand prompt.', source_sha256=rr.sha(SOURCE.encode()),
            unit=dict(excerpt=text, document={'doc_id':'test-doc','title':'fixture','source_type':'document'},
                section={'heading':'Parts','span':{'start':0,'end':len(SOURCE)},'unit_type':'window'},
                taxonomy=load_skill_taxonomy(domain_type='generic').to_dict(), max_candidates=1,
                candidate={'name':'Validate inlet','description':'A source-grounded acceptance check'}))

    def test_only_system_treatment_differs(self):
        window = self.window()
        items = [json.loads(rr.request_bytes(window,m)) for m in rr.METHODS]
        self.assertEqual(items[0]['messages'][0]['content'],'Original Expand prompt.')
        self.assertIn(rr.BOUNDARY, items[1]['messages'][0]['content'])
        self.assertIn(rr.BOUNDARY, items[2]['messages'][0]['content'])
        for item in items:
            item['messages'][0]['content'] = '<treatment>'
        self.assertEqual(items,[items[0]]*3)

    def test_extended_json_becomes_real_draft_and_skill(self):
        outcome = rr.build_artifact(self.window(),'C',reply({
            'skill':{'prompt':'Check inlet configuration.','workflow_steps':['Check the documented capacity.']},
            'rules':[RULE]}))
        self.assertEqual(outcome['status'],'DRAFT_RENDERED',outcome)
        self.assertIn('20 units',outcome['markdown'])
        self.assertEqual(outcome['draft']['metadata']['rule_records'][0]['fields']['entity']['value'],'inlet')
        self.assertNotIn(RULE['quotes'][0],outcome['markdown'])
        self.assertEqual(rr.build_artifact(self.window(),'A',reply({},why='length'))['status'],
                         'INCOMPLETE_MODEL_OUTPUT')

    def test_full_matrix_mock_uses_same_meter_without_reference_or_credentials(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            bundle = directory/'generation'
            window_dir = bundle/'windows'/'toy'
            window_dir.mkdir(parents=True)
            replies = directory/'mock.json'
            plan_path = bundle/'smoke.json'
            (directory/'evaluation').mkdir()
            secret = directory/'evaluation/reference.json'
            rr.save(secret,{'answer':'EVALUATION_ONLY_ANSWERS_NEVER_SENT'})
            for condition in rr.CONDITIONS:
                rr.save(window_dir/(condition+'.json'),self.window(
                    SOURCE if condition=='Clean' else ' '.join(SOURCE.split())))
            rows = rr.trial_matrix(bundle,['toy'],1,7)
            rr.save(plan_path,dict(schema=rr.SCHEMA,id='rr-test-smoke',phase='smoke',windows=['toy'],
               repeats=1,order_seed=7,rows=rows,budget=rr.budget(rows),source_admission='BLOCKED',
               frozen={p:rr.file_sha(p) for p in (rr.__file__,ir.__file__)}))
            fixture = {'skill':{'prompt':'Check the inlet.','workflow_steps':['Read rule.']}}
            rr.save(replies,{r['trial_id']:reply(dict(fixture,rules=[RULE]) if r['method']=='C'
                                                else fixture) for r in rows})
            output = bundle/'runs'/'offline'
            current_read = rr.read
            def read(path):
                self.assertNotIn('evaluation',Path(path).parts)
                return current_read(path)
            with patch.object(rr,'read',side_effect=read), \
                 patch.object(httpx.HTTPTransport,'handle_request',side_effect=AssertionError('no provider HTTP')):
                with self.assertRaisesRegex(ValueError,'human approval'):
                    rr.execute(plan_path,bundle/'runs'/'rr-test-smoke')
                saved = rr.execute(plan_path,output,mock_replies=replies)
                with self.assertRaises(FileExistsError):
                    rr.execute(plan_path,output,mock_replies=replies)
            self.assertEqual(saved['mode'],'offline_mock')
            self.assertEqual(len(saved['results']),6)
            self.assertEqual([r['state'] for r in saved['ledger']['attempts']], ['RESPONDED']*6)
            self.assertTrue(all(r['status']=='DRAFT_RENDERED' for r in saved['results']),saved)
            self.assertTrue((output/'fake_budget.sqlite3').is_file())
            self.assertFalse((output/'upstream_budget.sqlite3').exists())
            for row in rows:
                raw = (output/row['trial_id']/'request.json').read_bytes()
                self.assertEqual(rr.sha(raw),row['request_sha256'])
                self.assertNotIn(b'EVALUATION_ONLY_ANSWERS_NEVER_SENT',raw)
            with self.assertRaisesRegex(ValueError,'matrix or budget changed'):
                (window_dir/'Clean.json').write_text(json.dumps(self.window('other text')),encoding='utf-8')
                rr.load_plan(plan_path)
