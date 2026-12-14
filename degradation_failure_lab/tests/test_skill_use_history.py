"""Historical failure reproductions; read evidence, never execute historical commands."""
import asyncio
import json
import os
from pathlib import Path
import tempfile
import unittest
from test_skill_use import Fixture, ACTION
from downstream_eval.integration.skill_use import BudgetStop, digest, normalize

ROOT=Path(__file__).resolve().parents[1]
FIXTURE=Path(__file__).parent/'fixtures/skill_use_history.json'
CASES=json.loads(FIXTURE.read_text(encoding='utf-8'))


def verified(item):
    p=ROOT/item['path']
    data=p.read_bytes()
    if digest(data)!=item['sha256']:raise AssertionError('Historical evidence changed: '+str(p))
    return data


class SkillUseHistoryTests(unittest.TestCase):
    def fixture(self,task):
        case=CASES[task]
        tmp=tempfile.TemporaryDirectory(prefix='skill-history-',dir=os.environ.get('CORRECTED_SKILL_TEST_TMP'))
        self.addCleanup(tmp.cleanup)
        files={s['skill_id']+'/SKILL.md':verified(s) for s in case['skills']}
        return Fixture(tmp.name,files=files)

    def mixed(self,task):
        case=CASES[task];f=self.fixture(task)
        lines=verified(case['responses']).decode('utf-8').splitlines()
        response=json.loads(json.loads(lines[case['mixed_response_line']-1])['content'])
        # Replay the actual old model response at the new barrier, not its code.
        self.assertTrue(any('/harbor/skills/' in x['keystrokes'] for x in response['commands']))
        self.assertTrue(any('agent_output.py' in x['keystrokes'] for x in response['commands']))
        with self.assertRaises(BudgetStop):asyncio.run(f.send(response))
        self.assertEqual(f.actor.implementations,[])
        self.assertEqual(f.actor._p1_environment.calls,[])

    def loss(self,task):
        case=CASES[task];loss=case['loss'];f=self.fixture(task)
        original=verified(loss['skill']).decode('utf-8')
        lo,hi=loss['lost_start'],loss['lost_end']
        self.assertEqual(digest(original[lo:hi].encode()),loss['lost_text_sha256'])
        frame=json.loads(verified(case['frames']).decode('utf-8').splitlines()[loss['frame_line']-1])
        # Historical terminal wrapping is used only to identify the lost span.
        # Protocol verification below retains every whitespace character.
        compact=lambda text:''.join(text.split())
        self.assertIn(compact(original),compact(frame['full_output']))
        self.assertNotIn(compact(original),compact(frame['model_visible_output']))
        self.assertTrue(frame['truncated'])
        async def run():
            await f.read()
            self.assertIn(normalize(original),f.history[-1]['content'])
            f.history[-1]['content']=f.history[-1]['content'].replace(normalize(original),normalize(original[:lo]+original[hi:]))
            await f.send(ACTION)
        with self.assertRaises(BudgetStop):asyncio.run(run())
        self.assertEqual(len(f.sent),1)
        self.assertEqual(f.actor.implementations,[])
        self.assertTrue(any(e.get('reason')=='FULL_BODY_ABSENT_FROM_WIRE_CONTEXT' for e in f.events))

    def test_history_mixed_scrapy050(self):self.mixed('Scrapy050')
    def test_history_mixed_pydantic001(self):self.mixed('Pydantic001')
    def test_history_mixed_pydantic004(self):self.mixed('Pydantic004')
    def test_history_loss_scrapy024(self):self.loss('Scrapy024')
    def test_history_loss_pydantic004(self):self.loss('Pydantic004')
    def test_history_loss_reviews(self):self.loss('Reviews')
    def test_history_loss_referee(self):self.loss('Referee')
    def test_history_loss_monitoring(self):self.loss('Monitoring')
    def test_history_loss_capacity(self):self.loss('Capacity')

    def test_history_scrapy041_index_is_not_reading(self):
        f=self.fixture('Scrapy041')
        raw=verified(CASES['Scrapy041']['responses']).decode('utf-8').splitlines()[0]
        response=json.loads(json.loads(raw)['content'])
        with self.assertRaises(BudgetStop):asyncio.run(f.send(response))
        self.assertTrue(f.guard.records)
        self.assertTrue(all(r['discovery_status']=='INDEX_EXPOSED' and r['reading_status']=='UNKNOWN'
                            for r in f.guard.records.values()))
        self.assertFalse(f.actor.implementations)

    def test_history_capacity_budget_cannot_be_bypassed(self):
        f=self.fixture('Capacity')
        async def run():
            await f.read()
            f.count=CASES['Capacity']['blocked_estimated_input']-256
            await f.send(ACTION)
        with self.assertRaises(BudgetStop):asyncio.run(run())
        self.assertEqual(f.guard.state,'HALTED');self.assertEqual(len(f.sent),1)
        self.assertFalse(f.actor.implementations)
        self.assertTrue(any(e.get('reason')=='BLOCKED_CONTEXT_BUDGET' for e in f.events))
        with self.assertRaises(BudgetStop):asyncio.run(f.send(f.selection([],skip='budget fallback')))

    def test_history_sanctuary_complete_body_allows_implementation(self):
        f=self.fixture('Sanctuary')
        async def run():await f.read();await f.send(ACTION);await f.tools()
        asyncio.run(run())
        self.assertEqual(len(f.actor.implementations),1)
        self.assertTrue(all(r['delivery_status']=='FULL_DELIVERED' for r in f.guard.records.values()))
        self.assertTrue(all(r['application_status']=='UNKNOWN' for r in f.guard.records.values()))

    def test_history_all_ten_evidence_hashes_unchanged(self):
        self.assertEqual(len(CASES),10)
        for task,case in CASES.items():
            with self.subTest(task=task):
                for field in ('snapshot','responses','frames','requests','index'):verified(case[field])
                for skill in case['skills']:verified(skill)

