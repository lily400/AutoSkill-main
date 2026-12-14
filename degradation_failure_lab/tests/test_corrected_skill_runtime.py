"""Offline contracts for kernel-readonly admission and the 60s Oracle supervisor."""
import ast
import copy
import errno
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from degradation_lab.io import sha256,read
from downstream_eval.integration.mount_admission import validate_mounts, verify_readonly_filesystem
from downstream_eval.sgb.corrected_skill.readonly import overlay,configure
from downstream_eval.sgb.corrected_skill import scoring_deadline as deadline
from downstream_eval.sgb.corrected_skill.scoring_worker import tag_executor

ROOT=Path(__file__).resolve().parents[1]


def completed(coroutine):
    """Fake awaits do not suspend; avoids Windows event-loop network setup."""
    try:
        coroutine.send(None)
    except StopIteration as result:
        return result.value
    finally:
        coroutine.close()
    raise AssertionError('Offline fake unexpectedly suspended')


class OfflineCase(unittest.TestCase):
    def setUp(self):
        parent=os.environ['CORRECTED_SKILL_TEST_TMP']
        self.directory=Path(tempfile.mkdtemp(prefix=self._testMethodName+'-',dir=parent))
        self.guards=[]
        for name in ('socket.socket.connect','socket.socket.connect_ex','socket.getaddrinfo'):
            guard=patch(name,side_effect=AssertionError('No real network'))
            self.guards.append(guard.start()); self.addCleanup(guard.stop)


class ReadonlyTests(OfflineCase):
    def setUp(self):
        super().setUp()
        self.stage=self.directory/'stage'; self.stage.mkdir()
        self.file=self.stage/'skill/SKILL.md'; self.file.parent.mkdir()
        self.file.write_text('---\nname: fixture\n---\nBody unchanged.\n',encoding='utf-8')
        self.allowed={'/logs/agent':self.directory/'logs'}
        self.logs={'Destination':'/logs/agent','Source':str(self.allowed['/logs/agent'].resolve())}
        self.mount={'Destination':'/harbor/skills','Source':str(self.stage.resolve()),
                    'Type':'bind','RW':False,'Propagation':'rprivate'}
        self.before=self.file.read_bytes()

    def tearDown(self):
        self.assertEqual(self.file.read_bytes(),self.before)
        self.assertTrue(all(g.call_count==0 for g in self.guards))

    def test_readonly_mount_source_permissions_and_submounts(self):
        validate_mounts([self.logs,self.mount],self.allowed,self.stage)
        for key,value in (('RW',True),('Type','volume'),('Source',str(self.directory)),
                          ('Destination','/harbor/other'),('Propagation','rshared')):
            with self.subTest(key=key):
                with self.assertRaises(RuntimeError):
                    validate_mounts([self.logs,dict(self.mount,**{key:value})],self.allowed,self.stage)
        for mounts in ([self.logs],[self.logs,self.mount,self.mount],
                       [self.logs,self.mount,dict(self.mount,Destination='/harbor/skills/evil')]):
            with self.assertRaises(RuntimeError): validate_mounts(mounts,self.allowed,self.stage)

    def test_legacy_mount_admission_still_rejects_skill_or_host_leak(self):
        validate_mounts([self.logs],self.allowed)
        for mount in (self.mount,dict(self.mount,Destination='/oracle'),
                      dict(self.logs,Source=str(self.directory))):
            with self.assertRaises(RuntimeError): validate_mounts([self.logs,mount],self.allowed)

    def test_probe_requires_EROFS_not_permissions_only(self):
        files={'skill/SKILL.md':sha256(self.file)}
        for readonly,code,expected in ((True,errno.EROFS,True),(False,errno.EROFS,False),
                                        (True,errno.EACCES,False),(True,None,False)):
            with self.subTest(readonly=readonly,code=code):
                body={'readonly_filesystem':readonly,'write_open_errno':{'skill/SKILL.md':code}}
                env=SimpleNamespace(exec=AsyncMock(return_value=SimpleNamespace(
                    return_code=0,stderr='',stdout=json.dumps(body))))
                if expected:
                    result=completed(verify_readonly_filesystem(env,files))
                    self.assertEqual(result['status'],'PASS')
                else:
                    with self.assertRaises(RuntimeError): completed(verify_readonly_filesystem(env,files))
                command=env.exec.call_args.args[0]
                self.assertIn('os.O_WRONLY',command)
                self.assertNotIn('O_TRUNC',command)
                self.assertNotIn('os.write(',command)

    def test_probe_failure_or_incomplete_inventory_is_rejected(self):
        for response in (SimpleNamespace(return_code=1,stderr='',stdout='{}'),
                         SimpleNamespace(return_code=0,stderr='failed',stdout='{}'),
                         SimpleNamespace(return_code=0,stderr='',stdout=json.dumps(
                             {'readonly_filesystem':True,'write_open_errno':{}}))):
            env=SimpleNamespace(exec=AsyncMock(return_value=response))
            with self.assertRaises(RuntimeError):
                completed(verify_readonly_filesystem(env,{'skill/SKILL.md':'hash'}))

    def test_native_upload_is_empty_and_discovery_preserved(self):
        path=self.directory/'overlay.json'
        path.write_text(json.dumps(overlay(self.stage)),encoding='utf-8')
        raw={'agent':{'skills':[str(self.stage)],'kwargs':{}},
             'environment':{'extra_docker_compose':['network-none.yaml']}}
        result=configure(raw,self.stage,path)
        self.assertEqual(result['agent']['skills'],[])
        self.assertEqual(result['agent']['kwargs']['skills_dir'],'/harbor/skills')
        self.assertEqual(result['environment']['extra_docker_compose'],['network-none.yaml',str(path)])
        # Exact pinned Harbor upload method, on a fake Trial object. No Agent lifecycle.
        source=ROOT/'.external/harbor-full/src/harbor/trial/trial.py'
        tree=ast.parse(source.read_text(encoding='utf-8'))
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Trial')
        method=next(n for n in cls.body if isinstance(n,ast.AsyncFunctionDef) and n.name=='_upload_injected_skills')
        module=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0),
                               method],type_ignores=[])
        scope={}
        exec(compile(ast.fix_missing_locations(module),str(source),'exec'),scope)
        env=SimpleNamespace(empty_dirs=Mock(side_effect=AssertionError('No upload allowed')))
        completed(scope['_upload_injected_skills'](SimpleNamespace(_injected_skills=[],agent_environment=env)))
        env.empty_dirs.assert_not_called()

    def test_overlay_tamper_cannot_enable_upload_or_writes(self):
        path=self.directory/'overlay.json'
        value=overlay(self.stage)
        value['services']['main']['volumes'][0]['read_only']=False
        path.write_text(json.dumps(value),encoding='utf-8')
        with self.assertRaises(ValueError):
            configure({'agent':{},'environment':{}},self.stage,path)

    def test_p1_setup_runs_same_network_gate_then_readonly_probe(self):
        from downstream_eval.integration.p1_observer import P1ObservationMixin
        events=[]
        class Native:
            async def setup(self,environment): events.append('native_setup')
        class Harness(P1ObservationMixin,Native):
            def _event(self,name,**values): events.append(name)
            def _readonly_skill_mount(self): return self.stage
        agent=object.__new__(Harness)
        agent.stage=self.stage
        agent._p1={'frozen_agent_image_id':'sha256:fixture'}
        agent._p1_manifest={'files':{'skill/SKILL.md':sha256(self.file)}}
        agent._extra_env={}
        agent.options=SimpleNamespace(p1_mode='paid')
        agent._session=SimpleNamespace(send_keys=AsyncMock())
        paths=SimpleNamespace(agent_dir=self.allowed['/logs/agent'],verifier_dir=self.directory/'verifier',
                              host_artifact_path=lambda *a:self.directory/'artifacts')
        probe={'readonly_filesystem':True,'write_open_errno':{'skill/SKILL.md':30}}
        env=SimpleNamespace(trial_paths=paths,exec=AsyncMock(side_effect=[
            SimpleNamespace(return_code=0),SimpleNamespace(return_code=0,stderr='',stdout=json.dumps(probe))]),
            _run_docker_compose_command=AsyncMock(return_value=SimpleNamespace(stdout='fixture-container')))
        inspect={'mounts':[self.logs,self.mount],'image_id':'sha256:fixture'}
        async def network(environment): events.append('network_gate'); return {'status':'PASS'}
        with patch('downstream_eval.integration.p1_observer.verify_environment_network',network), \
             patch('downstream_eval.integration.p1_observer.asyncio.to_thread',
                   AsyncMock(return_value=SimpleNamespace(stdout=json.dumps(inspect)))):
            completed(agent.setup(env))
        self.assertEqual(events[0],'network_gate')
        self.assertLess(events.index('native_setup'),events.index('readonly-skills'))
        agent._session.send_keys.assert_awaited_once()
        self.assertEqual(env.exec.await_count,2)


class Clock:
    def __init__(self): self.now=1000.0
    def __call__(self): return self.now


class FakeProcess:
    def __init__(self,clock,output,duration,*,value=None,late=False,exit_code=0):
        self.clock,self.output,self.duration=clock,Path(output),duration
        self.value=value or {'infra_ok':True,'task_success':True,'task_result':{'tests':10,'passed':10}}
        self.late,self.exit_code=late,exit_code
        self.returncode=None; self.pid=13579; self.wait_limits=[]
    def poll(self): return self.returncode
    def wait(self,timeout):
        self.wait_limits.append(timeout)
        if self.returncode is not None: return self.returncode
        if self.duration>=timeout and not self.late:
            self.clock.now+=timeout
            raise subprocess.TimeoutExpired('fake worker',timeout)
        self.clock.now+=self.duration
        (self.output/'worker_result.json').write_text(json.dumps(self.value),encoding='utf-8')
        self.returncode=self.exit_code
        return self.returncode


class DeadlineTests(OfflineCase):
    def run_fake(self,*,duration=1,spawn=0,late=False,value=None,exit_code=0,cleanup='PASS',cleanup_duration=0):
        clock=Clock()
        output=self.directory/('oracle-'+str(len(list(self.directory.iterdir()))))
        trial=SimpleNamespace(_scrapy041_export=(self.directory/'fake-candidate.py','hash'))
        captured={}
        def start(command,**kwargs):
            captured.update(command=command,kwargs=kwargs)
            clock.now+=spawn
            process=FakeProcess(clock,output,duration,late=late,value=value,exit_code=exit_code)
            captured['process']=process
            return process
        def kill(pid,signal):
            self.assertEqual(pid,13579); captured['process'].returncode=-9; captured['killed']=True
        def clean(token):
            clock.now+=cleanup_duration
            return {'status':cleanup}
        with patch.object(deadline.time,'monotonic',clock), \
             patch.object(deadline.subprocess,'Popen',side_effect=start), \
             patch.object(deadline.os,'killpg',side_effect=kill,create=True), \
             patch.object(deadline.signal,'SIGKILL',9,create=True), \
             patch.object(deadline,'cleanup_worker_containers',side_effect=clean) as cleanup_mock:
            result=deadline.grade_export(ROOT,'monitoring_gap_brief_classifier_001',trial,output)
        self.assertEqual(read(output/'deadline_result.json'),result)
        self.assertTrue(captured['kwargs']['start_new_session'])
        self.assertEqual(cleanup_mock.call_count,1)
        return result,captured

    def test_preparation_observation_and_oracle_share_one_deadline(self):
        # Each phase is individually below 60; their sum must use one common budget.
        for preparation,observation,oracle,expected in ((10,20,15,'SCORED'),(25,25,15,'UNSCORED')):
            with self.subTest(phases=(preparation,observation,oracle)):
                result,captured=self.run_fake(duration=preparation+observation+oracle)
                self.assertEqual(result['status'],expected)
                self.assertEqual(captured['process'].wait_limits[0],60)
                if expected=='UNSCORED':
                    self.assertIsNone(result['task_success'])
                    self.assertEqual(result['failure_category'],'verifier_total_timeout')
                    self.assertTrue(captured['killed'])
                    self.assertEqual(result['verification_deadline']['scoring_elapsed_sec'],60)

    def test_process_startup_consumes_same_total_budget(self):
        result,captured=self.run_fake(spawn=13,duration=50)
        self.assertEqual(captured['process'].wait_limits[0],47)
        self.assertEqual(result['failure_category'],'verifier_total_timeout')

    def test_late_success_is_unscored(self):
        result,_=self.run_fake(duration=61,late=True)
        self.assertEqual(result['status'],'UNSCORED')
        self.assertIsNone(result['task_success'])
        self.assertIsNone(result['task_result'])
        self.assertTrue(result['verification_deadline']['timed_out'])

    def test_cleanup_time_cannot_make_late_score_valid(self):
        result,_=self.run_fake(duration=59,cleanup_duration=2)
        self.assertEqual(result['status'],'UNSCORED')
        self.assertEqual(result['failure_category'],'verifier_total_timeout')
        self.assertIsNone(result['task_success'])

    def test_cleanup_failure_stays_unscored(self):
        result,_=self.run_fake(cleanup='UNKNOWN')
        self.assertEqual(result['status'],'UNSCORED')
        self.assertEqual(result['failure_category'],'verifier_cleanup_unknown')
        self.assertIsNone(result['task_success'])

    def test_worker_error_and_individual_case_timeout_are_unscored(self):
        for options in ({'exit_code':1},{'value':{'infra_ok':False,'task_success':False,
                                               'failure_category':'candidate_timeout','task_result':{'tests':0}}}):
            result,_=self.run_fake(**options)
            self.assertEqual(result['status'],'UNSCORED')
            self.assertIsNone(result['task_success'])

    def test_wrong_answer_is_scored_not_unscored(self):
        result,_=self.run_fake(value={'infra_ok':True,'task_success':False,
                                     'failure_category':'oracle_assertion_failure',
                                     'task_result':{'tests':10,'passed':3}})
        self.assertEqual(result['status'],'SCORED')
        self.assertFalse(result['task_success'])

    def test_missing_export_and_different_deadline_do_not_start_worker(self):
        with patch.object(deadline.subprocess,'Popen',side_effect=AssertionError('No worker')) as process:
            result=deadline.grade_export(ROOT,'task',SimpleNamespace(_scrapy041_export=(None,'missing')),
                                         self.directory/'missing')
            self.assertEqual(result['status'],'UNSCORED')
            with self.assertRaises(ValueError):
                deadline.grade_export(ROOT,'task',None,self.directory/'wrong',total_seconds=61)
        process.assert_not_called()

    def test_cleanup_targets_only_this_worker_label(self):
        token='a'*32
        replies=[SimpleNamespace(stdout='123abc456def\n'),SimpleNamespace(stdout=''),
                 SimpleNamespace(stdout='')]
        with patch.object(deadline.subprocess,'run',side_effect=replies) as run:
            result=deadline.cleanup_worker_containers(token)
        self.assertEqual(result['status'],'PASS')
        self.assertIn('label=correctedskill.scoring='+token,run.call_args_list[0].args[0])
        self.assertEqual(run.call_args_list[1].args[0],['docker','rm','-f','123abc456def'])
        self.assertTrue(all(c.kwargs['timeout']<=5 for c in run.call_args_list))

    def test_invalid_cleanup_identity_is_not_deleted(self):
        with patch.object(deadline.subprocess,'run',return_value=SimpleNamespace(stdout='arbitrary-container-name')) as run:
            result=deadline.cleanup_worker_containers('a'*32)
        self.assertEqual(result['status'],'UNKNOWN')
        self.assertEqual(run.call_count,1)

    def test_worker_tags_containers_without_changing_original_safety_arguments(self):
        calls=[]
        executor=SimpleNamespace(call=lambda args,*a,**kw:calls.append((args,a,kw)))
        tag_executor(executor,'a'*32)
        original=['create','--network','none','--read-only','--cap-drop','ALL','--user','65532:65532','image']
        executor.call(original,timeout=7)
        self.assertEqual(calls[0][0],[original[0],'--label','correctedskill.scoring='+'a'*32,*original[1:]])
        self.assertEqual(calls[0][2],{'timeout':7})
        executor.call(['inspect','cid'])
        self.assertEqual(calls[1][0],['inspect','cid'])

    def test_worker_delegates_to_existing_oracle_adapter(self):
        from downstream_eval.sgb.corrected_skill import scoring_worker
        import downstream_eval.sgb.task_adapters.audited as package
        candidate=self.directory/'candidate.py'; candidate.write_text('fixture only',encoding='utf-8')
        config=self.directory/'configs/tasks/sgb/task.json'; config.parent.mkdir(parents=True)
        config.write_text('{"task_id":"task"}',encoding='utf-8')
        output=self.directory/'worker-output'; output.mkdir()
        adapter=SimpleNamespace(grade_export=Mock(return_value={'infra_ok':True,'task_success':True}))
        fake_json=SimpleNamespace(for_task=Mock(return_value=adapter))
        fake_fla=SimpleNamespace(docker_executor=Mock())
        arguments=['worker','--root',str(self.directory),'--task','task','--candidate',str(candidate),
                   '--sha256',sha256(candidate),'--output',str(output),'--token','a'*32]
        with patch.object(package,'fla',fake_fla,create=True), \
             patch.object(package,'json_task',fake_json,create=True), patch.object(sys,'argv',arguments):
            self.assertEqual(scoring_worker.main(),0)
        trial,destination=adapter.grade_export.call_args.args
        self.assertEqual(trial._scrapy041_export,(candidate,sha256(candidate)))
        self.assertEqual(destination,output)
        self.assertTrue(read(output/'worker_result.json')['infra_ok'])


if __name__=='__main__':
    unittest.main()
