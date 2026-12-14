"""Offline skill-use-v1 boundaries: real Ledger + MockTransport + fake container."""
import ast
import asyncio
import base64
import copy
import json
import os
from pathlib import Path
import shlex
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from xml.sax.saxutils import escape

import httpx
from downstream_eval.integration.request_budget import BudgetStop, Ledger
from downstream_eval.integration.skill_use import (
    SkillUseGuard, SkillUseHooks, SkillUseTransport, digest, normalize, join_chunks, SELECT)

BUDGET={'max_requests':6,'max_input_tokens_per_request':20000,'max_input_tokens_total':100000,
    'max_completion_tokens_per_request':2048,'request_timeout_sec':45,'agent_timeout_sec':300,
    'setup_timeout_sec':90,'verifier_timeout_sec':60,'num_retries':0}
MODEL={'model':'gpt-5.4-mini-2026-03-17','temperature':0,'reasoning_effort':'none','max_completion_tokens':2048}
USAGE=SimpleNamespace(prompt_tokens=100,cache_tokens=0,completion_tokens=20)
ACTION={'analysis':'Implement using observed context.','plan':'Write.',
    'commands':[{'keystrokes':'fake implementation\n','duration':0.2}],'task_complete':False}


def body(sid='one'):
    return ('---\nid: "'+sid+'"\nname: "'+sid+'"\ndescription: "rules"\n---\n'
            'Object: example.\nMonitoring does not exist.\nOnly in the stated scope.\nEnd.\n').encode()


def native_commands(response):
    return [SimpleNamespace(keystrokes=x['keystrokes'],duration_sec=x['duration']) for x in response['commands']]


def chunk(rel,data,offset=0,total=None):
    return dict(path=rel,offset=offset,total=len(data) if total is None else total,
                data=base64.b64encode(data).decode(),sha256=digest(data))


class FakeEnvironment:
    def __init__(self,files):
        self.files=dict(files);self.calls=[];self.mutate=None;self.stderr='';self.return_code=0
        self.hash_override=None

    async def exec(self,command,timeout_sec):
        self.calls.append(command)
        if command.startswith('python3 -c '):
            hashes=self.hash_override if self.hash_override is not None else {k:digest(v) for k,v in self.files.items()}
            return SimpleNamespace(stdout=json.dumps(hashes),stderr='',return_code=0)
        args=shlex.split(command)
        if args[:3]!=['python3','-B','-c']:raise AssertionError('Unexpected container command')
        tree=ast.parse(args[3]);calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call)]
        path=next(n.args[0].value for n in calls if isinstance(n.func,ast.Attribute) and n.func.attr=='Path')
        offset=next(n.args[0].value for n in calls if isinstance(n.func,ast.Attribute) and n.func.attr=='seek')
        length=next(n.args[0].value for n in calls if isinstance(n.func,ast.Attribute) and n.func.attr=='read')
        rel=path.removeprefix('/harbor/skills/');data=self.files[rel]
        reply=chunk(rel,data[offset:offset+length],offset,len(data))
        if self.mutate:reply=self.mutate(reply)
        return SimpleNamespace(stdout=json.dumps(reply),stderr=self.stderr,return_code=self.return_code)


class FakeBase:
    async def _execute_commands(self,commands,session):
        self.implementations.append([(c.keystrokes,c.duration_sec) for c in commands])
        return False,'fake implementation result'


class FakeActor(SkillUseHooks,FakeBase):
    def __init__(self,guard,files,event):
        self._skill_use=guard;self._event=event;self._p1_environment=FakeEnvironment(files)
        self._p1_manifest={'files':{p:digest(v) for p,v in files.items()}}
        self._p1_actor='model_tool';self._p1_tool_events=[];self.implementations=[]
    async def _capture_reads(self):return [{'actor':self._p1_actor}]


class Fixture:
    def __init__(self,directory,files=None,metadata=None,dependencies=None):
        files={'one/SKILL.md':body()} if files is None else files
        metadata=metadata if metadata is not None else {p.split('/')[0]:{'name':p.split('/')[0],'description':'rules'} for p in files if p.endswith('/SKILL.md')}
        self.events=[];self.sent=[];self.count=100;self.http_status=200;self.error=None
        self.fixture_dir=Path(directory);self.trial='offline-trial';self.arm='O1'
        self.policy={'scope':'OFFLINE-SKILL-USE','order':[self.arm],'files':{},'budget':dict(BUDGET),
                     'per_trial_limit':6,'global_limit':6,'trials':{self.arm:self.trial}}
        self.ledger=Ledger.create(self.fixture_dir/'ledger.sqlite3',self.policy)
        self.lease=self.ledger.begin(self.arm,self.trial);self.ledger.attach(self.arm,self.trial,self.lease)
        self.guard=SkillUseGuard({'experiment_id':'offline-only','trial_id':self.trial,'snapshot_id':'offline-snapshot'},
            files,metadata,{p:digest(v) for p,v in files.items()},event=self.event,authorize=self.authorize,dependencies=dependencies)
        self.actor=FakeActor(self.guard,files,self.event)
        entries=['<skill><name>'+escape(m['name'])+'</name><description>'+escape(m['description'])+
                 '</description><location>/harbor/skills/'+sid+'/SKILL.md</location></skill>' for sid,m in metadata.items()]
        self.index='<available_skills>'+''.join(entries)+'</available_skills>' if entries else ''
        self.index=self.guard.set_index(self.index)
        self.history=[{'role':'user','content':self.guard.instruction()+'\n'+self.index}]
        self.response=self.selection(list(metadata));self.finish='stop'
        self.transport=SkillUseTransport(self.ledger,self.arm,self.trial,self.lease,guard=self.guard,
            count_tokens=lambda messages:self.count,inner=httpx.MockTransport(self.reply))

    def authorize(self):
        with self.ledger.transaction() as db:
            if self.ledger.policy(db)!=self.policy:raise BudgetStop('policy changed')
            self.ledger.owner(db,self.arm,self.trial,self.lease)
    def event(self,name,**data):self.events.append({'event':name,**data})
    def selection(self,ids,skip=None):
        return {'analysis':'Select from public task.','plan':'Read only.',
            'commands':[{'keystrokes':SELECT+json.dumps({'trial_id':self.trial,'select':{i:'Relevant to public task' for i in ids},'skip_remaining':skip})+'\n','duration':0.2}], 'task_complete':False}
    def reply(self,request):
        assert self.ledger.snapshot()['counts'][self.arm]==len(self.sent)+1
        self.sent.append(bytes(request.content))
        if self.error:raise self.error
        return httpx.Response(self.http_status,json={'choices':[{'finish_reason':self.finish,
            'message':{'role':'assistant','content':json.dumps(self.response,ensure_ascii=False)}}]})
    async def send(self,response=None,messages=None):
        if response is not None:self.response=copy.deepcopy(response)
        request=httpx.Request('POST','https://api.zhizengzeng.com/v1/chat/completions',
                             json=dict(MODEL,messages=self.history if messages is None else messages))
        result=await self.transport.handle_async_request(request)
        self.guard.check_native_response(json.dumps(self.response,ensure_ascii=False))
        self.ledger.response(self.transport.last_number,USAGE)
        return result
    async def tools(self):
        return await self.actor._execute_commands(native_commands(self.response),None)
    async def read(self,ids=None):
        await self.send(self.selection(ids if ids is not None else list(self.guard.metadata)))
        _,obs=await self.tools()
        self.history += [{'role':'assistant','content':json.dumps(self.response)}, {'role':'user','content':obs}]
        return obs


class SkillUseTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='skill-use-',dir=os.environ.get('CORRECTED_SKILL_TEST_TMP'))
        self.addCleanup(self.temp.cleanup);self.f=Fixture(self.temp.name)
    def replace(self,**kw):
        sub=Path(self.temp.name)/'other';sub.mkdir();self.f=Fixture(sub,**kw);return self.f
    def run_async(self,coroutine):return asyncio.run(coroutine)
    def test_01_empty_bank_allows_no_skill(self):
        f=self.replace(files={})
        instruction = f.guard.instruction()
        self.assertIn('There are no available Skills for this trial.', instruction)
        self.assertIn('Solve the task directly using the task instructions.', instruction)
        self.assertEqual(instruction.count(f.guard.context), 1)
        for token in (SELECT, 'SKILL_ID', '"TRIAL"', 'skip_remaining'):
            self.assertNotIn(token, instruction)
        async def run():
            await f.send(ACTION);await f.tools()
        self.run_async(run());self.assertEqual(len(f.actor.implementations),1);self.assertEqual(f.guard.records,{})
        self.assertEqual(f.guard.outcome()['application_status'],'UNKNOWN')
    def test_02_explicit_irrelevant_skip(self):
        f=self.f
        async def run():
            await f.send(f.selection([],skip='Public task unrelated to these rules'));await f.tools()
            self.assertEqual(f.actor._p1_environment.calls,[])
            await f.send(ACTION);await f.tools()
        self.run_async(run());self.assertEqual(f.guard.records['one']['discovery_status'],'SKIPPED_IRRELEVANT')
        self.assertEqual(f.guard.records['one']['reading_status'],'UNKNOWN')
    def test_03_single_read_then_implementation(self):
        f=self.f
        async def run():
            await f.read();self.assertEqual(f.guard.records['one']['reading_status'],'FULL_READ')
            self.assertEqual(f.guard.records['one']['delivery_status'],'UNKNOWN')
            await f.send(ACTION);await f.tools()
        self.run_async(run());self.assertEqual(len(f.actor.implementations),1)
        self.assertEqual(f.guard.records['one']['delivery_status'],'FULL_DELIVERED')
        self.assertEqual(f.guard.records['one']['application_status'],'UNKNOWN')
    def test_04_multiple_packages_and_reference(self):
        f=self.replace(files={'one/SKILL.md':body(),'two/SKILL.md':body('two'),'two/references/rules.txt':b'Only if x > 5.\n'},dependencies={'one':['two']})
        async def run():await f.read(['one']);await f.send(ACTION);await f.tools()
        self.run_async(run());self.assertEqual(len(f.guard.observations),3);self.assertEqual(f.guard.selected,['one','two'])
    def test_05_middle_truncation_stops_all_implementation(self):
        f=self.f;f.actor._p1_environment.mutate=lambda c:chunk(c['path'],body().replace(b'Monitoring does not exist.\n',b''),0,len(body()))
        with self.assertRaises(BudgetStop):self.run_async(f.read())
        self.assertEqual(f.actor.implementations,[])
    def test_06_path_instead_of_body(self):
        f=self.f
        async def run():
            await f.read();f.history[-1]['content']='/harbor/skills/one/SKILL.md';await f.send(ACTION)
        with self.assertRaises(BudgetStop):self.run_async(run())
        self.assertEqual(len(f.sent),1);self.assertFalse(f.actor.implementations)
    def test_07_same_response_read_write_blocks_before_tools(self):
        f=self.f;r=f.selection(['one']);r['commands']+=ACTION['commands']
        with self.assertRaises(BudgetStop):self.run_async(f.send(r))
        self.assertFalse(f.actor.implementations);self.assertFalse(f.actor._p1_environment.calls)
        with self.assertRaises(BudgetStop):self.run_async(f.tools())
    def test_08_assistant_echo_is_not_delivery(self):
        async def run():
            await self.f.read();self.f.history[-1]['role']='assistant';await self.f.send(ACTION)
        with self.assertRaises(BudgetStop):self.run_async(run())
        self.assertEqual(len(self.f.sent),1)
    def test_09_real_payload_missing_body(self):
        async def run():
            await self.f.read();await self.f.send(ACTION,messages=self.f.history[:1])
        with self.assertRaises(BudgetStop):self.run_async(run())
        self.assertEqual(len(self.f.sent),1)
    def test_10_one_of_multiple_bodies_missing(self):
        f=self.replace(files={'one/SKILL.md':body(),'two/SKILL.md':body('two')})
        async def run():
            await f.read();f.history[-1]['content']=f.guard.observations['one/SKILL.md']['frame'];await f.send(ACTION)
        with self.assertRaises(BudgetStop):self.run_async(run())
        self.assertFalse(f.actor.implementations)
    def test_11_later_request_cannot_drop_context(self):
        f=self.f
        async def run():
            await f.read();await f.send(ACTION);await f.tools()
            f.history[-1]['content']='summary only';await f.send(ACTION)
        with self.assertRaises(BudgetStop):self.run_async(run())
        self.assertEqual(len(f.actor.implementations),1);self.assertEqual(len(f.sent),2)
    def test_12_before_after_hash_change(self):
        f=self.f
        def mutate(c):f.actor._p1_environment.hash_override={'one/SKILL.md':'0'*64};return c
        f.actor._p1_environment.mutate=mutate
        with self.assertRaises(BudgetStop):self.run_async(f.read())
        self.assertFalse(f.actor.implementations)
    def test_13_trial_and_skill_identity_mismatch(self):
        self.f.transport.trial='foreign-trial'
        with self.assertRaises(BudgetStop):self.run_async(self.f.send())
        f=self.replace()
        with self.assertRaises(BudgetStop):self.run_async(f.send(f.selection(['unknown'])))
        self.assertFalse(f.actor._p1_environment.calls)
    def test_14_http_failure_blocks_and_consumes_reservation(self):
        f=self.f;f.http_status=503
        with self.assertRaises(BudgetStop):self.run_async(f.send())
        self.assertEqual(f.ledger.snapshot()['global_reserved_attempts'],1)
        with self.assertRaises(BudgetStop):self.run_async(f.tools())
    def test_15_budget_refusal_no_http_or_skip_fallback(self):
        f=self.f
        async def run():await f.read();f.count=24327-256;await f.send(ACTION)
        with self.assertRaisesRegex(BudgetStop,'BLOCKED_CONTEXT_BUDGET'):self.run_async(run())
        self.assertEqual(len(f.sent),1)
        with self.assertRaises(BudgetStop):self.run_async(f.send(f.selection([],skip='unrelated')))
        self.assertFalse(f.actor.implementations)
    def test_16_missing_duplicate_reordered_chunks(self):
        data=b'12345678';parts=[chunk('one/SKILL.md',data[:4],0,8),chunk('one/SKILL.md',data[4:],4,8)]
        self.assertEqual(join_chunks(parts,'one/SKILL.md',8),data)
        for invalid in [parts[:1],parts+parts[1:],parts[::-1],[dict(parts[0],path='two/SKILL.md'),parts[1]]]:
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):join_chunks(invalid,'one/SKILL.md',8)
    def test_17_no_successful_response_no_tool_permit(self):
        f=self.f
        async def run():
            await f.read()
            payload=dict(MODEL,messages=f.history)
            f.guard.before_wire(payload,json.dumps(payload).encode())
            await f.actor._execute_commands(native_commands(ACTION),None)
        with self.assertRaises(BudgetStop):self.run_async(run())
        self.assertFalse(f.actor.implementations)
    def test_18_command_mutation_and_replay(self):
        f=self.f
        async def run():
            await f.read();await f.send(ACTION)
            await f.actor._execute_commands([SimpleNamespace(keystrokes='changed',duration_sec=0.2)],None)
        with self.assertRaises(BudgetStop):self.run_async(run())
        self.assertFalse(f.actor.implementations)
    def test_19_newline_only_normalization_preserves_semantic_spaces(self):
        f=self.f;f.actor._p1_environment.mutate=lambda c:chunk(c['path'],body().replace(b'Only in',b'Only  in'))
        with self.assertRaises(BudgetStop):self.run_async(f.read())
        self.assertNotEqual(normalize('a  b'),normalize('a b'))
    def test_20_invalid_frontmatter_utf8_hash(self):
        for data,h in [(b'not a skill',digest(b'not a skill')),(b'\xff','0'*64),(body(),'0'*64)]:
            with self.subTest(data=data),self.assertRaises(BudgetStop):
                SkillUseGuard(dict(self.f.guard.identity),{'one/SKILL.md':data},self.f.guard.metadata,{'one/SKILL.md':h},event=lambda *a,**k:None,authorize=lambda:None)
    def test_21_missing_referenced_content(self):
        f=self.replace(files={'one/SKILL.md':body(),'one/reference.txt':b'exact parameter 72\n'})
        async def run():
            await f.read();f.history[-1]['content']=f.guard.observations['one/SKILL.md']['frame'];await f.send(ACTION)
        with self.assertRaises(BudgetStop):self.run_async(run())
    def test_22_success_does_not_imply_applied(self):
        record=self.f.guard.outcome(b'code',{'passed':10,'tests':10})
        self.assertEqual(record['application_status'],'UNKNOWN')
        with self.assertRaises(ValueError):self.f.guard.outcome(b'code',annotations=[{'skill_id':'one','status':'APPLIED'}])
    def test_23_index_exposure_not_discovery_or_read(self):
        f=self.f;self.assertEqual(f.guard.records['one']['discovery_status'],'UNKNOWN')
        with self.assertRaises(BudgetStop):self.run_async(f.send(ACTION))
        exposed=[e for e in f.events if e.get('stage')=='index_exposed']
        self.assertEqual(exposed[0]['skills'][0]['discovery_status'],'INDEX_EXPOSED')
        self.assertEqual(exposed[0]['skills'][0]['reading_status'],'UNKNOWN')
    def test_24_read_not_finished_no_next_request(self):
        f=self.f
        async def run():await f.send();await f.send(ACTION)
        with self.assertRaises(BudgetStop):self.run_async(run())
        self.assertEqual(len(f.sent),1)
    def test_25_total_and_request_count_limits_remain(self):
        f=self.f
        async def run():
            await f.read()
            for _ in range(5):await f.send(ACTION);await f.tools()
            await f.send(ACTION)
        with self.assertRaises(BudgetStop):self.run_async(run())
        self.assertEqual(f.ledger.snapshot()['global_reserved_attempts'],6)
    def test_26_incomplete_response_blocks_before_tool(self):
        self.f.finish='length'
        with self.assertRaises(BudgetStop):self.run_async(self.f.send())
        self.assertFalse(self.f.actor._p1_environment.calls)
    def test_27_remote_stderr_and_exit_fail_closed(self):
        self.f.actor._p1_environment.stderr='read failure'
        with self.assertRaises(BudgetStop):self.run_async(self.f.read())
        self.assertFalse(self.f.actor.implementations)
    def test_28_observation_id_and_identity_bound(self):
        f=self.f
        async def run():
            await f.read();self.assertIsNotNone(f.guard.records['one']['observation_id'])
            f.history[-1]['content']=f.history[-1]['content'].replace('offline-snapshot','foreign-snapshot');await f.send(ACTION)
        with self.assertRaises(BudgetStop):self.run_async(run())
    def test_29_duplicate_json_and_nonfinite_commands_rejected(self):
        f=self.f;r=f.selection(['one']);r['commands'][0]['keystrokes']=SELECT+'{"trial_id":"offline-trial","select":{},"select":{},"skip_remaining":"x"}\n'
        with self.assertRaises(BudgetStop):self.run_async(f.send(r))
    def test_30_observation_cannot_be_reused_for_other_trial(self):
        async def run():
            await self.f.read();self.f.history[0]['content']=self.f.history[0]['content'].replace('offline-trial','another-trial');await self.f.send(ACTION)
        with self.assertRaises(BudgetStop):self.run_async(run())

if __name__=='__main__':unittest.main()
