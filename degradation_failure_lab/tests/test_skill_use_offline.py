"""Offline boundary tests. Tiny mocked source fixtures are not native A-F evidence."""
import asyncio
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

LAB=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(LAB),str(LAB/'src')]
import httpx
from degradation_lab.io import write,sha256
from degradation_lab.skillbank import SkillBank
from downstream_eval.integration.request_budget import Ledger,MeteredTransport,BudgetStop
from downstream_eval.integration import offline_http
from downstream_eval.sgb import offline_validation as ov
from downstream_eval.sgb.skill_use import validate_configs,execute

DATA={'model':'gpt-5.4-mini-2026-03-17','temperature':0,'reasoning_effort':'none','max_completion_tokens':2048,
      'messages':[{'role':'user','content':'offline fixture'}]}
USAGE=SimpleNamespace(prompt_tokens=10,cache_tokens=0,completion_tokens=2)


class OfflineBoundaryTests(unittest.TestCase):
    def setUp(self):
        directory=os.environ.get('CORRECTED_SKILL_TEST_TMP')
        if not directory:
            self.skipTest('Set CORRECTED_SKILL_TEST_TMP to a disposable directory under D:/ASdoc')
        self.temp=tempfile.TemporaryDirectory(dir=directory);self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name).resolve();self.root=self.base/'lab';self.out=self.base/'output'
        self.task=self.root/'tasks/offline-task'
        write(self.task/'runtime.lock.json',{'agent_image_id':'sha256:offline-fixture'})
        write(self.root/'downstream_eval/configs/runner.lock.json',{'external_source':'.external','source_files':{}})
        for path in ov.runtime_files(self.root,self.task):
            path.parent.mkdir(parents=True,exist_ok=True)
            relative=path.relative_to(self.root);source=LAB/relative
            if not path.exists():path.write_bytes(source.read_bytes() if source.is_file() else b'unit fixture only')
        write(self.root/'configs/sgb/clean_pair_protocol.json',ov.read(self.root/'configs/sgb/clean_pair_protocol.json'))
        self.gate=self.root/'gates/source.json';write(self.gate,{'fixture':True})
        self.gate_patch=patch.object(ov,'verify_origin',return_value={str(self.gate):sha256(self.gate)})
        self.gate_mock=self.gate_patch.start();self.addCleanup(self.gate_patch.stop)
        patches=[patch('downstream_eval.sgb.pilot.load_binding',return_value={'task_path':'tasks/offline-task','task_key':'fixture'}),
                 patch.object(SkillBank,'__init__',return_value=None),
                 patch.object(SkillBank,'packages',return_value={}),
                 patch.object(ov,'controller_network',return_value={'network_mode':'none','fixture':True}),
                 patch.object(offline_http,'controller_network',return_value={'network_mode':'none','fixture':True})]
        for p in patches:p.start();self.addCleanup(p.stop)
        self.manifest=ov.prepare(self.root,self.out,'ov-unit','offline-task',
            {'N':{'condition':'NoSkill','origin':{'binding_id':'fixture','generator_run_id':'fixture'},'skill_ids':[]}},
            'OFFLINE_UNIT',{'fixture':True})
        self.admission=ov.OfflineValidationAdmission(self.root,self.manifest,self.out,'N')
        self.calls=[]

    def fake(self,request):
        a=self.admission;state=a.ledger.snapshot()
        self.assertEqual(state['attempts'][-1]['state'],'RESERVED')
        self.calls.append(bytes(request.content))
        return httpx.Response(200,headers={'x-offline-provider-id':'OFFLINE_UNIT'},json={
            'id':'offline-'+a.trial+'-'+str(len(self.calls)),'object':'chat.completion','created':0,
            'model':DATA['model'],'choices':[{'index':0,'finish_reason':'stop','message':{'role':'assistant','content':'ok'}}],
            'usage':{'prompt_tokens':10,'completion_tokens':2,'total_tokens':12}})

    @contextmanager
    def active(self,handler=None):
        a=self.admission;lease=a.ledger.begin(a.label,a.trial);a.ledger.attach(a.label,a.trial,lease)
        with patch.dict(os.environ,{'P1_BUDGET_LEASE':lease}),offline_http.session(a,httpx.MockTransport(handler or self.fake),'OFFLINE_UNIT') as cap:
            meter=MeteredTransport(a.ledger,a.label,a.trial,lease,cap.transport,offline=cap);meter.input_estimate=100
            yield cap,meter

    def reopen(self):
        return ov.OfflineValidationAdmission(self.root,self.manifest,self.out,'N')

    def test_01_source_gate_and_distinct_offline_identity(self):
        self.assertGreaterEqual(self.gate_mock.call_count,2)
        self.assertEqual(self.admission.profile['run_kind'],'offline_validation')
        self.assertFalse((self.out/'authorization.json').exists())
        self.assertNotIn('HUMAN_APPROVED',self.manifest.read_text())
        self.assertEqual(self.admission.ledger.path,self.out/'fake_budget.sqlite3')

    def test_02_missing_manifest(self):
        self.manifest.unlink()
        with self.assertRaises(FileNotFoundError):self.reopen()

    def test_03_tampered_manifest(self):
        self.manifest.write_bytes(self.manifest.read_bytes()+b' ')
        with self.assertRaises(BudgetStop):self.reopen()

    def test_04_paid_proof_cannot_become_offline(self):
        write(self.out/'offline_validation.proof.json',{'status':'HUMAN_APPROVED','run_kind':'paid'})
        with self.assertRaises(BudgetStop):self.reopen()

    def test_05_offline_cannot_enter_paid_validation_or_coordinator(self):
        a=self.admission
        with self.assertRaises(BudgetStop):validate_configs(self.out,a.profile,{'N':a.config},a.document)
        with self.assertRaises(BudgetStop):execute(self.root,self.out,run_trial=lambda _:None,provider_factory=lambda _:None)

    def test_06_outside_analysis_directory(self):
        with self.assertRaises(BudgetStop):ov.analysis_output(LAB/'runs/offline-forbidden')
        with self.assertRaises(BudgetStop):ov.OfflineValidationAdmission(self.root,self.manifest,self.base/'wrong','N')

    def test_07_schema_and_version_rejected_even_with_new_proof(self):
        for field,value in [('version',2),('run_kind','paid'),('allow_real_model',True),('allow_oracle',True),('network_mode','bridge')]:
            original=ov.read(self.manifest);changed=dict(original);changed[field]=value;write(self.manifest,changed)
            write(self.out/'offline_validation.proof.json',{'schema':'skill-use-offline-proof','version':1,'run_kind':ov.KIND,'manifest_sha256':sha256(self.manifest)})
            with self.subTest(field=field),self.assertRaises(BudgetStop):self.reopen()
            write(self.manifest,original)

    def test_08_input_and_task_gate_hash_change(self):
        self.gate.write_bytes(b'changed')
        with self.assertRaises(BudgetStop):self.reopen()

    def test_09_fake_provider_identity_mismatch(self):
        with self.assertRaises(BudgetStop):
            with offline_http.session(self.admission,httpx.MockTransport(self.fake),'OFFLINE_WRONG'):pass

    def test_10_missing_or_subclass_fake_transport(self):
        class Impostor(httpx.MockTransport):pass
        for transport in (None,Impostor(self.fake)):
            with self.subTest(transport=type(transport).__name__),self.assertRaises(BudgetStop):
                with offline_http.session(self.admission,transport,'OFFLINE_UNIT'):pass

    def test_11_offline_ledger_requires_active_explicit_capability(self):
        with self.assertRaises(BudgetStop):MeteredTransport(self.admission.ledger,'N',self.admission.trial,'',httpx.MockTransport(self.fake))
        with self.assertRaises(BudgetStop):offline_http.current()

    def test_12_replaced_transport_handler_denied(self):
        with self.active() as (cap,meter):
            cap.transport.handler=lambda _:httpx.Response(200)
            with self.assertRaises(BudgetStop):cap.check()
        self.assertFalse(self.calls)

    def test_13_external_url_and_url_mutation_denied_before_reserve(self):
        async def run():
            with self.active() as (cap,meter):
                async with httpx.AsyncClient(transport=meter,trust_env=False,follow_redirects=False) as client:
                    for url in ('http://localhost:9/skill-use-v1/v1/chat/completions','http://127.0.0.2:9/skill-use-v1/v1/chat/completions',
                                'https://127.0.0.1:9/skill-use-v1/v1/chat/completions',offline_http.ENDPOINT+'?bypass=1',
                                'https://provider.invalid/v1/chat/completions'):
                        with self.subTest(url=url),self.assertRaises(BudgetStop):await client.post(url,json=DATA)
                    meter.endpoint='https://provider.invalid/v1/chat/completions'
                    with self.assertRaises(BudgetStop):await client.post(meter.endpoint,json=DATA)
        asyncio.run(run());self.assertEqual(self.admission.ledger.snapshot()['global_reserved_attempts'],0)

    def test_14_paid_meter_rejects_local_url(self):
        ledger=Ledger.create(self.base/'paid-fixture.sqlite3',{'order':['N'],'trials':{'N':'fixture'},'files':{},'budget':self.admission.profile['budget']})
        lease=ledger.begin('N','fixture');ledger.attach('N','fixture',lease)
        meter=MeteredTransport(ledger,'N','fixture',lease,httpx.MockTransport(self.fake))
        async def run():
            with self.assertRaises(BudgetStop):await meter.handle_async_request(httpx.Request('POST',offline_http.ENDPOINT,json=DATA))
        asyncio.run(run());self.assertFalse(self.calls)

    def test_15_redirect_consumed_and_permanently_halts(self):
        async def run():
            with self.active(lambda _:httpx.Response(302,headers={'location':offline_http.ENDPOINT})) as (cap,meter):
                async with httpx.AsyncClient(transport=meter,trust_env=False) as client:
                    with self.assertRaises(BudgetStop):await client.post(offline_http.ENDPOINT,json=DATA)
        asyncio.run(run());s=self.admission.ledger.snapshot()
        self.assertEqual(s['global_reserved_attempts'],1);self.assertEqual(s['halt'],'OFFLINE_REDIRECT_REJECTED')

    def test_16_transport_exception_consumed(self):
        def fail(_):raise httpx.ReadTimeout('offline fault')
        async def run():
            with self.active(fail) as (cap,meter):
                async with httpx.AsyncClient(transport=meter,trust_env=False) as client:
                    with self.assertRaises(BudgetStop):await client.post(offline_http.ENDPOINT,json=DATA)
        asyncio.run(run());s=self.admission.ledger.snapshot()
        self.assertEqual(s['attempts'][0]['state'],'UNKNOWN');self.assertEqual(s['halt'],'ReadTimeout')

    def test_17_http_failure_stops_next_dispatch(self):
        async def run():
            with self.active(lambda _:httpx.Response(500,json={'error':'offline fault'})) as (cap,meter):
                async with httpx.AsyncClient(transport=meter,trust_env=False) as client:
                    self.assertEqual((await client.post(offline_http.ENDPOINT,json=DATA)).status_code,500)
                    with self.assertRaises(BudgetStop):await client.post(offline_http.ENDPOINT,json=DATA)
        asyncio.run(run());self.assertEqual(self.admission.ledger.snapshot()['global_reserved_attempts'],1)

    def test_18_original_reserve_response_six_limit_and_no_restart(self):
        async def run():
            with self.active() as (cap,meter):
                async with httpx.AsyncClient(transport=meter,trust_env=False) as client:
                    for _ in range(6):
                        await client.post(offline_http.ENDPOINT,json=DATA)
                        self.admission.ledger.response(meter.last_number,USAGE)
                    with self.assertRaises(BudgetStop):await client.post(offline_http.ENDPOINT,json=DATA)
        asyncio.run(run());s=self.admission.ledger.snapshot()
        self.assertEqual(len(self.calls),6);self.assertTrue(all(r['state']=='RESPONDED' for r in s['attempts']))
        with self.assertRaises(BudgetStop):self.admission.ledger.begin('N',self.admission.trial)
        with self.assertRaises(FileExistsError):Ledger.create(self.admission.ledger.path,self.admission.policy)

    def test_19_original_token_budget_before_dispatch(self):
        async def run():
            with self.active() as (cap,meter):
                meter.input_estimate=20001
                with self.assertRaises(BudgetStop):await meter.handle_async_request(httpx.Request('POST',offline_http.ENDPOINT,json=DATA))
        asyncio.run(run());self.assertFalse(self.calls)

    def test_20_live_ledger_redirect_rejected_before_open(self):
        with self.active() as (cap,meter):
            self.admission.ledger.path=self.root/'would-be-formal.sqlite3'
            with self.assertRaises(BudgetStop):cap.check()
            self.assertFalse(self.admission.ledger.path.exists())

    def test_21_client_proxy_redirect_and_fallback_rejected(self):
        async def run():
            with self.active() as (cap,meter):
                for options in ({'trust_env':True},{'trust_env':False,'follow_redirects':True}):
                    async with httpx.AsyncClient(transport=meter,**options) as client:
                        with self.assertRaises(BudgetStop):cap.check_client(client)
                async with httpx.AsyncClient(transport=httpx.MockTransport(self.fake),trust_env=False) as client:
                    with self.assertRaises(BudgetStop):cap.check_client(client)
        asyncio.run(run())

    def test_22_real_sdk_serializes_bytes_through_original_meter(self):
        try:from openai import AsyncOpenAI
        except ImportError:self.skipTest('Real SDK is validated in pinned Linux Harbor environment')
        async def run():
            with self.active() as (cap,meter):
                async with httpx.AsyncClient(transport=meter,trust_env=False,follow_redirects=False) as client:
                    cap.check_client(client)
                    sdk=AsyncOpenAI(api_key=ov.FAKE_KEY,base_url=offline_http.BASE_URL,max_retries=0,http_client=client)
                    result=await sdk.chat.completions.create(**DATA)
                    self.assertEqual(result.id,'offline-'+self.admission.trial+'-1')
                    self.admission.ledger.response(meter.last_number,USAGE)
        asyncio.run(run());self.assertEqual(json.loads(self.calls[0]),DATA)
        self.assertEqual(self.admission.ledger.snapshot()['attempts'][0]['state'],'RESPONDED')

    def test_23_no_oracle_callback_admitted(self):
        with self.assertRaises(BudgetStop):execute(self.root,self.out,run_kind=ov.KIND,run_trial=lambda _:None,
            provider_factory=lambda _:None,grade=lambda _:None)

    def test_24_capability_expires(self):
        with self.active() as (cap,meter):cap.check()
        with self.assertRaises(BudgetStop):cap.check()


    def test_25_sdk_client_cannot_impersonate_meter_with_attribute(self):
        class Impostor(httpx.AsyncBaseTransport):
            pass
        async def run():
            with self.active() as (cap,meter):
                impostor=Impostor();impostor.offline=cap
                async with httpx.AsyncClient(transport=impostor,trust_env=False,follow_redirects=False) as client:
                    with self.assertRaises(BudgetStop):cap.check_client(client)
        asyncio.run(run())

    def test_26_meter_cannot_fallback_when_inner_is_absent(self):
        with self.active() as (cap,meter):
            a=self.admission
            with self.assertRaises(BudgetStop):MeteredTransport(a.ledger,a.label,a.trial,meter.lease,offline=cap)


if __name__=='__main__':unittest.main()
