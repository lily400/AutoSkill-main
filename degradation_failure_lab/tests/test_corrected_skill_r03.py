"""Offline transport and command-boundary acceptance. No native Agent or scorer runs."""
import asyncio
import copy
import json
import os
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import httpx

from degradation_lab.io import read
from downstream_eval.integration.request_budget import BudgetStop, Ledger
from downstream_eval.integration.network_isolation import environment_config
from downstream_eval.sgb.corrected_skill.guard import (
    ExposureGuard, GuardedTransport, SKILL_ID, READ_COMMAND, READ_RESPONSE, digest, normalize)
from downstream_eval.sgb.corrected_skill.hooks import ExposureHooks
from downstream_eval.sgb.corrected_skill_r03.contract import (
    ORDER, CONDITIONS, A_HASH, B_HASH, CONFIG, AUTH_CONTRACT, PROTOCOL, TASK,
    authorization_request, validate_grant, verify_pair, protocol, native_files,
    native_configs, fairness, verify_origin, require_authorized, output_path)

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT/'runs/gen/sgb/case101_monitor/clean/_snapshots/b1m01g04/skills'
SOURCE = Path(os.environ.get('CORRECTED_SKILL_SOURCE',
    'D:/ASdoc/2026-11-05_CorrectedSkill前三类问题逐案修复分析/drafts/M01-R03'))
BODY = (ORIGINAL/SKILL_ID/'SKILL.md').read_bytes()
BUDGET = read(ROOT/CONFIG)['budget']
MODEL = {'model':'gpt-5.4-mini-2026-03-17','temperature':0,
         'reasoning_effort':'none','max_completion_tokens':2048}
ACTION = {'analysis':'Use the observed Skill.', 'plan':'Implement.',
          'commands':[{'keystrokes':'fake implementation command\n','duration':0.2}],
          'task_complete':False}
USAGE = SimpleNamespace(prompt_tokens=100,cache_tokens=0,completion_tokens=20)
GOOD = {'infra_ok':True,'task_success':False,'skill_read':True}


def commands(parsed):
    return [SimpleNamespace(keystrokes=c['keystrokes'],duration_sec=c['duration'])
            for c in parsed['commands']]


class FakeEnvironment:
    """A fake container boundary, including real remote_hashes request/response parsing."""
    def __init__(self, body):
        self.stdout=body.decode('utf-8')
        self.hashes={SKILL_ID+'/SKILL.md':digest(body)}
        self.calls=[]
        self.return_code=0
        self.stderr=''

    async def exec(self, command, timeout_sec):
        self.calls.append(command)
        if command.startswith('python3 -c '):
            return SimpleNamespace(stdout=json.dumps(self.hashes),stderr='',return_code=0)
        if command != READ_COMMAND.rstrip('\n'):
            raise AssertionError('Unexpected tool in read-only phase')
        return SimpleNamespace(stdout=self.stdout,stderr=self.stderr,return_code=self.return_code)


class FakeBase:
    async def _execute_commands(self, batch, session):
        self.implementations.append([(c.keystrokes,c.duration_sec) for c in batch])
        return False, 'fake implementation result'


class FakeActor(ExposureHooks, FakeBase):
    def __init__(self, guard, event, body):
        self._exposure=guard
        self._event=event
        self._p1_environment=FakeEnvironment(body)
        self._p1_manifest={'files':dict(self._p1_environment.hashes)}
        self._p1_actor='model_tool'
        self._p1_tool_events=[]
        self.implementations=[]

    async def _capture_reads(self):
        return [{'skill_id':SKILL_ID,'actor':self._p1_actor}]


class Fixture:
    def __init__(self, directory, *, ledger=None, label='A1', count=100, body=BODY):
        self.directory=Path(directory)
        self.label=label
        self.events=[]
        self.plan={'experiment_id':'csm01-OFFLINE_FIXTURE','authorization_id':'OFFLINE-AUTH',
                   'content_binding_id':'OFFLINE-CONTENT','protocol_id':PROTOCOL}
        self.grant=dict(authorization_request(self.plan),status='AUTHORIZED')
        self.policy={'scope':'OFFLINE_FIXTURE_ONLY','order':ORDER,'files':{},'budget':BUDGET,
                     'per_trial_limit':6,'global_limit':36,
                     'trials':{x:'offline-'+x for x in ORDER}}
        self.ledger=ledger or Ledger.create(self.directory/'offline_budget.sqlite3',self.policy)
        self.trial='offline-'+label
        self.lease=self.ledger.begin(label,self.trial)
        self.ledger.attach(label,self.trial,self.lease)
        self.guard=ExposureGuard(body,digest(body),event=self.event,
                                 authorize=lambda:validate_grant(self.plan,self.grant))
        self.actor=FakeActor(self.guard,self.event,body)
        self.sent=[]
        self.response=READ_RESPONSE
        self.status=200
        self.finish_reason='stop'
        self.error=None
        self.transport=GuardedTransport(self.ledger,label,self.trial,self.lease,
            guard=self.guard,count_tokens=lambda messages:count,
            inner=httpx.MockTransport(self.reply))

    def event(self,name,**values):
        self.events.append({'event':name,**values})

    def reply(self,request):
        # Demonstrate durable reservation occurs before the fake HTTP boundary.
        snapshot=self.ledger.snapshot()
        assert snapshot['counts'][self.label]==len(self.sent)+1
        self.sent.append(json.loads(request.content))
        if self.error:
            raise self.error
        return httpx.Response(self.status,json={'choices':[{
            'finish_reason':self.finish_reason,
            'message':{'role':'assistant','content':json.dumps(self.response,ensure_ascii=False)}}]})

    def context(self, observation=None):
        return [{'role':'system','content':'Offline instruction'},
                {'role':'user','content':'Read '+READ_COMMAND.strip()},
                {'role':'assistant','content':json.dumps(READ_RESPONSE)},
                {'role':'user','content':self.guard.frame if observation is None else observation}]

    def request(self, messages=None, **overrides):
        if messages is None:
            messages=[{'role':'user','content':'Read '+READ_COMMAND.strip()}]
        payload=dict(MODEL,messages=messages,**overrides)
        response=TEST_LOOP.run_until_complete(self.transport.handle_async_request(httpx.Request('POST',
            'https://api.zhizengzeng.com/v1/chat/completions',json=payload)))
        self.ledger.response(self.transport.last_number,USAGE)
        self.guard.check_native_response(response.json()['choices'][0]['message']['content'])
        return response

    def read(self):
        self.request()
        _,observation=TEST_LOOP.run_until_complete(self.actor._execute_commands(commands(READ_RESPONSE),None))
        self.response=ACTION
        return observation

    def implement(self):
        return TEST_LOOP.run_until_complete(self.actor._execute_commands(commands(ACTION),None))

    def save(self):
        (self.directory/('evidence-'+self.label+'.json')).write_text(
            json.dumps({'fixture_only':True,'real_model_calls':0,'sent':self.sent,
                        'events':self.events,'ledger':self.ledger.snapshot(),
                        'implementations':self.actor.implementations},ensure_ascii=False,indent=2),encoding='utf-8')


class CorrectedSkillTests(unittest.TestCase):
    def setUp(self):
        parent=os.environ.get('CORRECTED_SKILL_TEST_TMP')
        if not parent or not Path(parent).is_absolute():
            raise RuntimeError('Set absolute CORRECTED_SKILL_TEST_TMP for offline evidence')
        self.directory=Path(tempfile.mkdtemp(prefix=self._testMethodName+'-',dir=parent))
        self.fixtures=[]
        # Windows creates a local socket pair for the event loop before the network guard.
        global TEST_LOOP
        TEST_LOOP=asyncio.new_event_loop()
        self.addCleanup(TEST_LOOP.close)
        self.network=patch('socket.socket.connect',side_effect=AssertionError('Network forbidden in offline acceptance')).start()
        self.tripwires=[patch(name,side_effect=AssertionError('Real I/O forbidden in offline acceptance')).start()
            for name in ('socket.socket.connect_ex','socket.getaddrinfo','subprocess.Popen',
                         'httpx.AsyncHTTPTransport.handle_async_request','httpx.HTTPTransport.handle_request')]
        self.addCleanup(patch.stopall)

    def tearDown(self):
        for fixture in self.fixtures:
            fixture.save()
        self.assertEqual(self.network.call_count,0)
        self.assertTrue(all(guard.call_count==0 for guard in self.tripwires))

    def fixture(self, **kwargs):
        path=self.directory/str(len(self.fixtures)); path.mkdir()
        fixture=Fixture(path,**kwargs); self.fixtures.append(fixture)
        return fixture

    def assert_stopped(self, fixture, expected_sends):
        with self.assertRaises(BudgetStop):
            fixture.request(fixture.context())
        with self.assertRaises(BudgetStop):
            fixture.implement()
        self.assertEqual(len(fixture.sent),expected_sends)
        self.assertEqual(fixture.actor.implementations,[])
        self.assertEqual(fixture.guard.state,'HALTED')

    def test_01_full_body_read_and_wire_delivery(self):
        for body in (BODY,(SOURCE/'B_CorrectedSkill'/SKILL_ID/'SKILL.md').read_bytes()):
            with self.subTest(sha256=digest(body)):
                f=self.fixture(body=body)
                observed=f.read()
                self.assertEqual(observed,f.guard.frame)
                self.assertEqual(f.actor.implementations,[])
                self.assertEqual(f.actor._p1_environment.calls.count(READ_COMMAND.rstrip('\n')),1)
                f.request(f.context(observed))
                f.implement()
                self.assertEqual(len(f.sent),2)
                self.assertEqual(len(f.actor.implementations),1)
                self.assertIn(f.guard.frame,f.sent[1]['messages'][-1]['content'])
                self.assertEqual(f.guard.normalized_sha256,digest(normalize(body.decode()).encode()))

    def test_02_middle_truncation(self):
        f=self.fixture(); f.actor._p1_environment.stdout=f.guard.text[:900]+f.guard.text[1200:]
        f.request()
        with self.assertRaises(BudgetStop):
            TEST_LOOP.run_until_complete(f.actor._execute_commands(commands(READ_RESPONSE),None))
        self.assert_stopped(f,1)

    def test_03_only_path_without_body(self):
        f=self.fixture(); f.actor._p1_environment.stdout=READ_COMMAND
        f.request()
        with self.assertRaises(BudgetStop):
            TEST_LOOP.run_until_complete(f.actor._execute_commands(commands(READ_RESPONSE),None))
        self.assert_stopped(f,1)

    def test_04_same_response_read_and_write(self):
        for variant in ('extra-command','shell-chain','analysis-code'):
            with self.subTest(variant=variant):
                f=self.fixture(); f.response=copy.deepcopy(READ_RESPONSE)
                if variant=='extra-command':
                    f.response['commands']+=ACTION['commands']
                elif variant=='shell-chain':
                    f.response['commands'][0]['keystrokes']=READ_COMMAND.strip()+'; touch /workspace/agent_output.py\n'
                else:
                    f.response['analysis']='def solve(value): return value'
                with self.assertRaises(BudgetStop): f.request()
                self.assertEqual(f.actor._p1_environment.calls,[])
                self.assert_stopped(f,1)

    def test_05_later_context_truncated(self):
        for text in ('summary','middle-truncated','tail-truncated'):
            with self.subTest(text=text):
                f=self.fixture(); frame=f.read()
                truncated={'summary':'Summary: Skill was read.','middle-truncated':frame[:900]+frame[1200:],
                           'tail-truncated':frame[:-100]}[text]
                with self.assertRaises(BudgetStop): f.request(f.context(truncated))
                self.assert_stopped(f,1)

    def test_06_http_failure_no_retry(self):
        for code in (302,500):
            with self.subTest(code=code):
                f=self.fixture(); f.status=code
                with self.assertRaises(BudgetStop): f.request()
                self.assertEqual(f.ledger.snapshot()['attempts'][0]['state'],'UNKNOWN')
                self.assert_stopped(f,1)

    def test_07_budget_rejection_before_http(self):
        f=self.fixture(count=20001)
        with self.assertRaises(BudgetStop): f.request()
        self.assertEqual(f.ledger.snapshot()['global_reserved_attempts'],0)
        self.assert_stopped(f,0)

    def test_08_ab_hash_mismatch(self):
        for body,expected in ((BODY,B_HASH),((SOURCE/'B_CorrectedSkill'/SKILL_ID/'SKILL.md').read_bytes(),A_HASH)):
            with self.subTest(expected=expected):
                events=[]
                with self.assertRaisesRegex(BudgetStop,'SKILL_HASH_MISMATCH'):
                    ExposureGuard(body,expected,event=lambda name,**v:events.append((name,v)),authorize=lambda:None)
                self.assertEqual(events[-1][0],'exposure-stop')
        original=self.directory/'original'; a=self.directory/'a'; b=self.directory/'b'
        shutil.copytree(ORIGINAL,original); shutil.copytree(SOURCE/'A_OriginalSkill',a)
        shutil.copytree(SOURCE/'B_CorrectedSkill',b)
        verify_pair(a,b,original)
        for stage in (a,b):
            target=stage/SKILL_ID/'SKILL.md'; before=target.read_bytes()
            target.write_bytes(before+b'\n')
            with self.assertRaises(BudgetStop): verify_pair(a,b,original)
            target.write_bytes(before)

    def test_09_wrong_experiment_or_authorization(self):
        for key in ('experiment_id','authorization_id','content_binding_id','protocol_id'):
            with self.subTest(key=key):
                f=self.fixture(); f.grant[key]='b1m01e01'
                with self.assertRaises(BudgetStop): f.request()
                self.assert_stopped(f,0)

    def test_10_read_success_without_delivered_body(self):
        f=self.fixture(); f.read()
        context=f.context('cat succeeded; full output omitted')
        context.append({'role':'assistant','content':f.guard.frame})
        with self.assertRaises(BudgetStop): f.request(context)
        self.assert_stopped(f,1)

    def test_11_no_tool_return_no_implementation_request(self):
        f=self.fixture(); f.request(); f.response=ACTION
        with self.assertRaises(BudgetStop): f.request(f.context())
        self.assert_stopped(f,1)

    def test_12_remote_hash_stderr_and_exit_status_fail_closed(self):
        for variant in ('hash','stderr','status','empty'):
            with self.subTest(variant=variant):
                f=self.fixture(); f.request()
                if variant=='hash': f.actor._p1_environment.hashes[SKILL_ID+'/SKILL.md']='0'*64
                if variant=='stderr': f.actor._p1_environment.stderr='read error'
                if variant=='status': f.actor._p1_environment.return_code=1
                if variant=='empty': f.actor._p1_environment.stdout=''
                with self.assertRaises(BudgetStop):
                    TEST_LOOP.run_until_complete(f.actor._execute_commands(commands(READ_RESPONSE),None))
                self.assert_stopped(f,1)

    def test_13_wire_timeout_consumed_no_retry(self):
        f=self.fixture(); f.error=httpx.ReadTimeout('offline timeout')
        with self.assertRaises(BudgetStop): f.request()
        self.assertEqual(f.ledger.snapshot()['global_reserved_attempts'],1)
        self.assert_stopped(f,1)

    def test_14_truncated_response_and_native_parser_mutation(self):
        f=self.fixture(); f.finish_reason='length'
        with self.assertRaises(BudgetStop): f.request()
        self.assert_stopped(f,1)
        f=self.fixture(); f.request()
        with self.assertRaises(BudgetStop): f.guard.check_native_response('different content')
        self.assert_stopped(f,1)

    def test_15_tool_mutation_rejected_before_execution(self):
        f=self.fixture(); f.read(); f.request(f.context())
        bad=commands(ACTION); bad[0].keystrokes+='extra'
        with self.assertRaises(BudgetStop): TEST_LOOP.run_until_complete(f.actor._execute_commands(bad,None))
        self.assert_stopped(f,2)

    def test_16_six_trial_order_and_independent_six_request_budgets(self):
        ledger=None
        for label in ORDER:
            f=self.fixture(ledger=ledger,label=label); ledger=f.ledger
            f.read()
            for _ in range(5):
                f.request(f.context()); f.implement()
            self.assertTrue(ledger.finish(label,f.trial,f.lease,GOOD))
        snapshot=ledger.snapshot()
        self.assertEqual([x['arm'] for x in snapshot['arms']],ORDER)
        self.assertEqual(snapshot['counts'],dict.fromkeys(ORDER,6))
        self.assertEqual(snapshot['global_reserved_attempts'],36)
        with self.assertRaises(BudgetStop): ledger.begin('A1','offline-A1')
        with self.assertRaises(FileExistsError): Ledger.create(ledger.path,f.policy)

    def test_17_seventh_request_rejected(self):
        f=self.fixture(); f.read()
        for _ in range(5):
            f.request(f.context()); f.implement()
        with self.assertRaises(BudgetStop): f.request(f.context())
        self.assertEqual(len(f.sent),6)
        self.assertEqual(len(f.actor.implementations),5)

    def test_18_total_input_limit_and_no_transfer(self):
        f=self.fixture(count=19744); f.read()
        for _ in range(4):
            f.request(f.context()); f.implement()
        with self.assertRaises(BudgetStop): f.request(f.context())
        self.assertEqual(len(f.sent),5)
        self.assertEqual(sum(a['input_estimate'] for a in f.ledger.snapshot()['attempts']),100000)
        with self.assertRaises(BudgetStop): f.ledger.begin('B1','offline-B1')
        with self.assertRaises(BudgetStop): f.ledger.attach('A1',f.trial,f.lease)

    def test_19_common_config_and_only_M01_R03_difference(self):
        files=verify_pair(SOURCE/'A_OriginalSkill',SOURCE/'B_CorrectedSkill',ORIGINAL)
        self.assertEqual(sum(files['OriginalSkill'][p]!=files['CorrectedSkill'][p] for p in files['OriginalSkill']),1)
        config=protocol(ROOT); task,gates=verify_origin(ROOT)
        for arm,src in [('OriginalSkill','A_OriginalSkill'),('CorrectedSkill','B_CorrectedSkill')]:
            shutil.copytree(SOURCE/src,self.directory/'staged'/arm)
        plan={'experiment_id':'csm01-OFFLINE_PREVIEW','generator_run_id':'b1m01g04',
              'task_path':task['task_path'],'scope':'OFFLINE_PREVIEW_ONLY','model':config['model'],
              'budget':config['budget'],'files':files,'runtime':read(ROOT/task['runtime_lock']),
              'authorization_id':'NOT_AUTHORIZED','content_binding_id':'OFFLINE_PREVIEW'}
        profile,_=native_files(ROOT,self.directory,plan,write=True)
        configs=native_configs(ROOT,self.directory,plan)
        common=fairness(configs)
        self.assertEqual(len(common),64)
        for raw in configs.values():
            actual=copy.deepcopy(raw['environment'])
            actual['extra_docker_compose']=actual['extra_docker_compose'][:-1]
            self.assertEqual(actual,environment_config())
            self.assertEqual(raw['agent']['skills'],[])
            self.assertEqual(raw['agent']['kwargs']['skills_dir'],'/harbor/skills')
            self.assertFalse(raw['agent']['kwargs']['enable_summarize'])
            self.assertEqual(raw['agent']['kwargs']['llm_call_kwargs'],
                {'max_completion_tokens':2048,'num_retries':0,'timeout':45})
            self.assertEqual(raw['agent']['kwargs']['max_turns'],6)
        (self.directory/'native-preview.json').write_text(json.dumps(
            {'profile':profile,'configs':configs,'common_identity':common,'gates':gates},
            ensure_ascii=False,indent=2),encoding='utf-8')
        # The existing two-condition gate must still reject the independent six-trial protocol.
        from downstream_eval.sgb.protocol import validate
        with self.assertRaisesRegex(ValueError,'frozen Clean protocol'): validate(ROOT,profile,configs)

    def test_20_no_production_authorization_from_old_grant(self):
        # Real current Gate validation, read-only. No fake grant written into the project.
        from downstream_eval.sgb.corrected_skill_r03.contract import validate_plan
        output=output_path(ROOT,os.environ.get('CORRECTED_SKILL_EXPERIMENT','csm01e06'))
        if not output.is_dir():
            self.fail('Run offline prepare before acceptance')
        p=validate_plan(ROOT,output)
        self.assertEqual(p['authorization_contract'],AUTH_CONTRACT)
        self.assertFalse((output/'authorization.json').exists())
        self.assertFalse((output/'budget.sqlite3').exists())
        with self.assertRaisesRegex(BudgetStop,'human authorization absent'):
            require_authorized(ROOT,output)

    def test_23_real_initialization_and_historical_grant_rejected(self):
        from downstream_eval.sgb.corrected_skill_r03.contract import validate_plan, initialize_ledger
        output=output_path(ROOT,os.environ.get('CORRECTED_SKILL_EXPERIMENT','csm01e06'))
        p=validate_plan(ROOT,output)
        for run_id in ('b1m01e01', 'csm01e05'):
            old=read(ROOT/'runs/eval/sgb'/TASK/run_id/'authorization.json')
            with self.subTest(run_id=run_id), self.assertRaisesRegex(BudgetStop,'wrong experiment or authorization'):
                validate_grant(p,old)
        with self.assertRaisesRegex(BudgetStop,'human authorization absent'):
            initialize_ledger(ROOT,output)
        self.assertFalse((output/'budget.sqlite3').exists())
        self.assertFalse((output/'profile.json').exists())

    def test_24_stale_or_incomplete_acceptance_cannot_be_recorded(self):
        from downstream_eval.sgb.corrected_skill_r03 import contract
        from corrected_skill_acceptance_fixture import check_invalid_acceptance
        check_invalid_acceptance(self, contract, ROOT, SOURCE, 'test_corrected_skill_r03')

    def test_27_historical_plan_rejects_changed_current_runtime(self):
        from downstream_eval.sgb.corrected_skill_r03 import contract
        from corrected_skill_acceptance_fixture import check_historical_plan
        check_historical_plan(self, contract, ROOT, 'csm01e06')

    def test_25_repairs_do_not_grant_paid_authorization(self):
        from downstream_eval.sgb.corrected_skill_r03.contract import authorize, LAUNCH_BLOCKERS
        from downstream_eval.sgb.corrected_skill_r03.runtime import run
        output=output_path(ROOT,os.environ.get('CORRECTED_SKILL_EXPERIMENT','csm01e06'))
        self.assertEqual(LAUNCH_BLOCKERS,())
        with patch.dict(os.environ,{'CORRECTED_SKILL_ALLOW_PAID':'1'}):
            with self.assertRaisesRegex(BudgetStop,'human authorization absent'):
                run(ROOT,output)
        self.assertFalse((output/'authorization.json').exists())
        self.assertFalse((output/'budget.sqlite3').exists())
        self.assertFalse((output/'batch.started').exists())

    def test_21_wire_model_and_streaming_rejected(self):
        for override in ({'model':'wrong'}, {'max_completion_tokens':4096},
                         {'stream':True}, {'temperature':1}):
            with self.subTest(override=override):
                f=self.fixture()
                with self.assertRaises(BudgetStop): f.request(**override)
                self.assert_stopped(f,0)

    def test_22_first_response_cannot_mark_task_complete(self):
        f=self.fixture(); f.response=dict(READ_RESPONSE,task_complete=True)
        with self.assertRaises(BudgetStop): f.request()
        self.assert_stopped(f,1)


if __name__=='__main__':
    unittest.main()
