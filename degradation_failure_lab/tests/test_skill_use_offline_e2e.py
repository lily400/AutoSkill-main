"""Explicit real Docker/Harbor/SkillUseTerminus2 offline acceptance runner.

Run only with --output under D:/ASdoc (the pinned Linux host mount). No Oracle.
"""
import argparse
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import traceback
from unittest.mock import patch

LAB=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(LAB),str(LAB/'src')]
os.environ['LITELLM_LOCAL_MODEL_COST_MAP']='True'
import httpx
from harbor.trial.trial import Trial
from harbor.models.agent.context import AgentContext
from downstream_eval.sgb.offline_validation import prepare
from downstream_eval.sgb.skill_use import execute
from downstream_eval.integration.skill_use import SELECT,digest
from downstream_eval.integration.network_isolation import verify_environment_network
from degradation_lab.io import read,write,sha256

HISTORY=read(LAB/'tests/fixtures/skill_use_history.json')
MARKER='/workspace/offline-validation.ok'
ACTION={'analysis':'Offline deterministic validation only.','plan':'Write harmless marker.',
 'commands':[{'keystrokes':"printf 'OFFLINE_OK\\n' > "+MARKER+'\n','duration':0.2}],'task_complete':True}
DONE={'analysis':'Offline validation complete.','plan':'Finish.','commands':[],'task_complete':True}
WAIT={'analysis':'Full body received in offline validation.','plan':'Continue without actions.','commands':[],'task_complete':False}


def origin_for(task):
    case=HISTORY[task]
    path=next((LAB/'runs/eval/sgb').glob('*/'+case['experiment_id']+'/profile.json'))
    p=read(path)
    return p['task_id'],{'binding_id':p['bank_binding_id'],'snapshot_id':p['snapshot_id'],'generator_run_id':p['generator_run_id']},[x['skill_id'] for x in case['skills']]


class Harness:
    def __init__(self, output, scenario):
        self.output=output;self.scenario=scenario;self.agents={};self.threads=[]

    def provider(self, admission):
        path=admission.output/'evidence'/admission.label;path.mkdir(parents=True)
        calls=[]
        def fake(request):
            admission._fake_number=len(calls)+1
            n=admission._fake_number
            snapshot=admission.ledger.snapshot()
            assert snapshot['attempts'][-1]['state']=='RESERVED'
            assert snapshot['counts'][admission.label]==n
            raw=bytes(request.content);payload=json.loads(raw)
            (path/('request-'+str(n)+'.json')).write_bytes(raw)
            calls.append({'number':n,'url':str(request.url),'sha256':digest(raw),'bytes':len(raw),
                'reserved_attempt':snapshot['attempts'][-1]['n'],'reserve_precedes_dispatch':True})
            rows=admission.manifest['metadata'];selected=list(rows)
            if self.scenario=='C' and len(selected)>2:selected=selected[:2]
            if n==1 and rows:
                response={'analysis':'Select frozen packages for offline validation.','plan':'Read separately.',
                    'commands':[{'keystrokes':SELECT+json.dumps({'trial_id':admission.trial,
                        'select':{s:'Selected for the deterministic validation' for s in selected},
                        'skip_remaining':'Unused by this validation action' if len(selected)<len(rows) else None})+'\n',
                        'duration':0.2}],'task_complete':False}
            else:response=ACTION if n==(2 if rows else 1) else DONE
            if self.scenario.startswith('E_'):
                case=HISTORY[self.scenario[2:]];data=(LAB/case['responses']['path']).read_bytes()
                assert digest(data)==case['responses']['sha256']
                response=json.loads(json.loads(data.decode().splitlines()[case['mixed_response_line']-1])['content'])
            if n==1 and self.scenario in ('D_missing','D_middle','D_hash','D_multi','D_utf8'):
                files=sorted(admission.manifest['files']);target=admission.stage/files[-1 if self.scenario=='D_multi' else 0]
                old=target.read_bytes()
                if self.scenario in ('D_missing','D_multi'):target.unlink()
                elif self.scenario=='D_middle':
                    text=old.decode('utf-8');target.write_bytes((text[:100]+text[200:]).encode('utf-8'))
                elif self.scenario=='D_utf8':target.write_bytes(old[:100]+b'\xff'+old[100:])
                else:target.write_bytes(old+b'\nOFFLINE_HASH_FAULT\n')
                write(path/'fault.json',{'kind':self.scenario,'target':str(target),'before':digest(old),
                    'after':sha256(target) if target.exists() else None,'during':'after selection response, before tools'})
            if n==1 and self.scenario=='D_changed':
                events=admission.output/'trials'/admission.trial/'p1-observer/p1-skill-use.jsonl'
                def change_after_read():
                    deadline=time.monotonic()+60
                    while time.monotonic()<deadline:
                        lines=events.read_text().splitlines() if events.exists() else []
                        if any(json.loads(x).get('stage')=='read_chunk' for x in lines):
                            target=admission.stage/next(iter(admission.manifest['files']));old=target.read_bytes()
                            target.write_bytes(old+b'\nOFFLINE_TOCTOU_FAULT\n')
                            write(path/'fault.json',{'kind':'D_changed','before':digest(old),'after':sha256(target),
                                'trigger':'observed real container read_chunk event'})
                            return
                        time.sleep(0.005)
                    write(path/'fault_timeout.json',{'error':'No actual read_chunk observed'})
                worker=threading.Thread(target=change_after_read,daemon=True);worker.start();self.threads.append(worker)
            if self.scenario=='D_budget' and n==1:
                pressure='OFFLINE_CONTEXT_PRESSURE: '+'padding '*21000
                self.agents[admission.trial]._chat.messages.append({'role':'user','content':pressure})
                write(path/'fault.json',{'kind':'D_budget','native_context_utf8_bytes':len(pressure.encode()),
                    'sha256':digest(pressure.encode()),'budget_unchanged':True})
            if self.scenario=='F' and n==2:
                response=WAIT
                agent=self.agents[admission.trial]
                def truncate_after_chat_retains_observation():
                    deadline=time.monotonic()+30
                    while time.monotonic()<deadline:
                        for message in list(agent._chat.messages):
                            content=message.get('content')
                            if message.get('role') in ('user','tool') and isinstance(content,str) and '<skill-use-v1-observation ' in content:
                                message['content']=content[:100]
                                write(path/'fault.json',{'kind':'F','native_chat_messages_altered':1,
                                    'first_full_body_wire_sha256':digest(raw),'after_wire_request_number':n,
                                    'trigger':'Native Chat appended the full observation after successful response'})
                                return
                        time.sleep(0.005)
                    write(path/'fault_timeout.json',{'error':'Native Chat did not retain the observation'})
                worker=threading.Thread(target=truncate_after_chat_retains_observation,daemon=True)
                worker.start();self.threads.append(worker)
            data={'id':'offline-'+admission.trial+'-'+str(n),'object':'chat.completion','created':0,
                'model':'gpt-5.4-mini-2026-03-17','choices':[{'index':0,'finish_reason':'stop',
                    'message':{'role':'assistant','content':json.dumps(response,ensure_ascii=False)}}],
                'usage':{'prompt_tokens':123,'completion_tokens':17,'total_tokens':140,
                    'prompt_tokens_details':{'cached_tokens':0}}}
            reply=httpx.Response(200,json=data,headers={'x-offline-provider-id':admission.document['provider']['id']})
            (path/('response-'+str(n)+'.json')).write_bytes(reply.content)
            write(path/'dispatch.json',calls)
            return reply
        return httpx.MockTransport(fake),admission.document['provider']['id']

    async def run_trial(self, config):
        trial=await Trial.create(config)
        paths=trial.paths;task=Path(config.task.path)
        env=trial.agent_environment;agent=trial.agent
        self.agents[config.trial_name]=agent
        evidence=paths.trial_dir/'offline-native';evidence.mkdir()
        write(evidence/'initialization.json',{'class':type(agent).__module__+'.'+type(agent).__name__,
            'mro':[c.__module__+'.'+c.__name__ for c in type(agent).__mro__],
            'guard_class':type(agent._skill_use).__name__,'admission_class':type(agent._skill_admission).__name__,
            'mode':agent.options.p1_mode,'trial_id':config.trial_name,
            'trial_class':type(trial).__module__+'.'+type(trial).__name__,
            'controller_network':agent._offline_http.network,
            'provider_id':agent._offline_http.provider_id})
        write(evidence/'native-config.json',config.model_dump(mode='json'))
        error=None;cid=None
        try:
            await env.start(force_build=False)
            cid=(await env._run_docker_compose_command(['ps','-q','main'])).stdout.strip()
            inspected=json.loads(subprocess.run(['docker','inspect',cid],capture_output=True,text=True,check=True).stdout)[0]
            write(evidence/'container.json',{k:inspected[k] for k in ('Id','Image','Mounts','HostConfig','NetworkSettings')})
            write(evidence/'network.json',await verify_environment_network(env))
            await agent.setup(env)
            before=await env.exec("python -B -c \"import hashlib,json,pathlib; print(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in pathlib.Path('/workspace').rglob('*') if p.is_file()}))\"",timeout_sec=15)
            write(evidence/'workspace-before.json',json.loads(before.stdout))
            context=AgentContext()
            await asyncio.wait_for(agent.run((task/'instruction.md').read_text(),env,context),timeout=300)
            write(evidence/'context.json',context.model_dump(mode='json'))
        except BaseException as caught:
            error=caught;write(evidence/'exception.json',{'type':type(caught).__name__,'message':str(caught),'traceback':traceback.format_exc()})
        finally:
            for worker in self.threads:worker.join(timeout=0.1)
            if cid:
                check=await env.exec("python -B -c \"import hashlib,json,pathlib; print(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in pathlib.Path('/workspace').rglob('*') if p.is_file()}))\"",timeout_sec=15)
                after=json.loads(check.stdout);write(evidence/'workspace-after.json',after)
                write(evidence/'effects.json',{'marker_exists':MARKER in after,'workspace_files':list(after),
                    'provider_requests':0,'oracle_runs':0})
            await env.stop(delete=True)
            remain=subprocess.run(['docker','ps','-aq','--filter','label=com.docker.compose.project='+env.session_id],capture_output=True,text=True,check=True).stdout.strip()
            write(evidence/'cleanup.json',{'removed':not remain})
        trial._close_logger_handler()
        if error is not None:raise error
        return trial,{'offline_only':True,'oracle_status':'UNSCORED'}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);parser.add_argument('--id',required=True)
    parser.add_argument('--scenario',required=True);args=parser.parse_args()
    out=Path(args.output).resolve();scenario=args.scenario
    task,origin,ids=origin_for(scenario[2:] if scenario.startswith('E_') else 'Monitoring')
    if scenario=='FAIR':
        trials={'N':{'condition':'NoSkill','origin':origin,'skill_ids':[]},
            'O':{'condition':'OriginalSkill','origin':origin,'skill_ids':ids[:1]},
            'I':{'condition':'ImprovedSkill','origin':origin,'skill_ids':ids[:2]}}
    else:
        chosen=[] if scenario=='A' else ids if scenario in ('C','D_budget') else ids[:2] if scenario=='D_multi' else ids[:1]
        trials={'T':{'condition':'NoSkill' if not chosen else 'OriginalSkill','origin':origin,'skill_ids':chosen}}
    print(json.dumps({'phase':'real_source_gate_and_prepare','scenario':scenario,'time':time.time()}),flush=True)
    prepare(LAB,out,args.id,task,trials,'OFFLINE_NATIVE_FIXED',{'scenario':scenario,'harness_sha256':sha256(Path(__file__))})
    print(json.dumps({'phase':'real_admission_and_native_run','scenario':scenario,'time':time.time()}),flush=True)
    harness=Harness(out,scenario)
    with patch.object(httpx.AsyncHTTPTransport,'handle_async_request',side_effect=AssertionError('REAL HTTP FORBIDDEN')), \
         patch.object(httpx.HTTPTransport,'handle_request',side_effect=AssertionError('REAL HTTP FORBIDDEN')):
        results=execute(LAB,out,run_kind='offline_validation',run_trial=harness.run_trial,provider_factory=harness.provider)
    from verify_skill_use_offline_e2e import verify
    acceptance=verify(out)
    write(out/'acceptance.json',acceptance)
    print(json.dumps({'scenario':scenario,'output':str(out),'results':[{k:v for k,v in r.items() if k not in ('skill_use','ledger','native')} for r in results]},ensure_ascii=False))

if __name__=='__main__':main()