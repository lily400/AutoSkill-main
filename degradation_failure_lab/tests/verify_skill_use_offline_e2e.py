"""Independent assertions over real native A-F evidence; no execution or scoring."""
import argparse
import hashlib
import json
from pathlib import Path

ENDPOINT='http://127.0.0.1:9/skill-use-v1/v1/chat/completions'
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def lines(path):return [json.loads(s) for s in path.read_text(encoding='utf-8-sig').splitlines()] if path.exists() else []
def sha(data):return hashlib.sha256(data).hexdigest()

def verify(output):
    output=Path(output);scenario=read(output/'fake_responses.json')['scenario']
    document=read(output/'offline_manifest.json');results=read(output/'offline_results.json')['results']
    assert len(results)==len(document['trials']), 'Not every planned trial completed'
    rows=[]
    for result in results:
        label=result['label'];tid=result['trial_id'];trial=output/'trials'/tid
        native=trial/'offline-native';observer=trial/'p1-observer'
        init=read(native/'initialization.json');container=read(native/'container.json')
        assert init['class']=='downstream_eval.integration.skill_use_agent.SkillUseTerminus2'
        assert 'harbor.agents.terminus_2.terminus_2.Terminus2' in init['mro']
        assert init['admission_class']=='OfflineValidationAdmission'
        assert init['mode']=='offline_validation'
        assert container['HostConfig']['NetworkMode']=='none'
        assert set(container['NetworkSettings']['Networks'])=={'none'}
        mount=[m for m in container['Mounts'] if m['Destination']=='/harbor/skills']
        assert len(mount)==1 and mount[0]['RW'] is False
        readonly=lines(observer/'p1-readonly-skills.jsonl')[-1]
        assert readonly['status']=='PASS' and readonly['readonly_filesystem'] and readonly['content_mutations']==0
        assert all(e==30 for e in readonly['write_open_errno'].values())
        assert read(native/'cleanup.json')['removed']
        before=read(native/'workspace-before.json');after=read(native/'workspace-after.json')
        events=lines(observer/'p1-skill-use.jsonl');tools=lines(observer/'p1-tool-actions.jsonl')
        wire=[r for r in events if r['stage']=='wire_received']
        dispatched=read(output/'evidence'/label/'dispatch.json') if (output/'evidence'/label/'dispatch.json').exists() else []
        ledger=result['ledger'];attempts=[r for r in ledger['attempts'] if r['arm']==label]
        assert len(attempts)==len(dispatched)<=6
        assert all(r['url']==ENDPOINT and r['reserve_precedes_dispatch'] for r in dispatched)
        for row in dispatched:
            data=(output/'evidence'/label/('request-'+str(row['number'])+'.json')).read_bytes()
            assert sha(data)==row['sha256']
            assert any(r['wire_sha256']==row['sha256'] and r['raw_request']==data.decode() for r in wire)
            reply=read(output/'evidence'/label/('response-'+str(row['number'])+'.json'))
            assert reply['id']=='offline-'+tid+'-'+str(row['number'])
            assert reply['usage']['total_tokens']>0
        positive=scenario in ('A','B','C','FAIR')
        blocked=[r['reason'] for r in events if r['stage']=='blocked']
        reads=[r for r in events if r['stage']=='file_read']
        selected=[r for r in events if r['stage']=='selection']
        outcome=lines(observer/'p1-skill-use-outcome.jsonl')[-1]
        implementations=[r for r in events if r['stage']=='tools_admitted' and r['operation']=='implement' and r['commands']]
        if positive:
            assert result['status']=='PASS' and not blocked
            assert after.get('/workspace/offline-validation.ok')==sha(b'OFFLINE_OK\n')
            assert all(after[p]==h for p,h in before.items())
            assert len(set(after)-set(before))==1
            assert all(r['state']=='RESPONDED' for r in attempts)
            assert implementations
            if scenario!='A' and label!='N':
                assert selected and reads
                for r in reads:
                    assert r['before_sha256']==r['after_sha256']==r['stdout_sha256']
                    text=r['full_stdout']
                    assert any(text in m['content'] for m in json.loads(wire[1]['raw_request'])['messages'])
                chosen=selected[0]['selected_with_dependencies']
                assert set(chosen)=={r['skill_id'] for r in outcome['skills'] if r['reading_status']=='FULL_READ'}
                assert all(r['delivery_status']=='FULL_DELIVERED' for r in outcome['skills'] if r['skill_id'] in chosen)
            else:assert not reads and not selected
            if scenario=='C':
                skipped=[r['skill_id'] for r in outcome['skills'] if r['discovery_status']=='SKIPPED_IRRELEVANT']
                assert len(chosen)>=2 and skipped
                assert not any(r['observation']['skill_id'] in skipped for r in reads)
        else:
            assert result['status']=='BLOCKED' and blocked
            assert before==after and not implementations
            if scenario.startswith('E_'):
                assert len(dispatched)==1 and blocked[-1]=='SELECTION_MUST_BE_READ_ONLY'
                assert not [r for r in tools if r.get('stage')=='submitted']
            elif scenario=='F':
                assert len(dispatched)==2 and len(wire)==3 and reads
                assert blocked[-1]=='FULL_BODY_ABSENT_FROM_WIRE_CONTEXT'
                assert all(r['full_stdout'] in wire[1]['raw_request'].replace('\\n','\n') or
                           any(r['full_stdout'] in m['content'] for m in json.loads(wire[1]['raw_request'])['messages']) for r in reads)
                assert (output/'evidence'/label/'fault.json').exists()
            elif scenario=='D_budget':assert blocked[-1]=='BLOCKED_CONTEXT_BUDGET'
            else:
                assert (output/'evidence'/label/'fault.json').exists()
                if scenario=='D_changed':
                    assert any(r['stage']=='read_chunk' for r in events)
                    assert blocked[-1] in ('READ_CHANGED_BANK','AUTHORIZATION_OR_TRIAL_REJECTED')
                else:assert blocked[-1]=='AUTHORIZATION_OR_TRIAL_REJECTED'
        assert result['oracle_status']=='UNSCORED' and result['provider_http_requests']==0
        rows.append({'label':label,'trial_id':tid,'status':'PASS','native_outcome':result['status'],
            'fake_requests':len(dispatched),'wire_requests':len(wire),'selected_skills':len(selected[0]['selected_with_dependencies']) if selected else 0,
            'verified_files':len(reads),'blocked_reasons':blocked,'readonly':True,'network_none':True,
            'implementation_actions':len(implementations),'provider_requests':0,'oracle_runs':0})
    return {'scenario':scenario,'status':'PASS','trials':rows}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('output');args=parser.parse_args()
    result=verify(args.output);print(json.dumps(result,ensure_ascii=False,indent=2))
