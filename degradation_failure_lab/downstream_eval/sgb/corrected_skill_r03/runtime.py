"""Explicit future launch only; importing this module never imports or runs Harbor."""
import asyncio
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess

from degradation_lab.io import read
from ..corrected_skill.scoring_deadline import grade_export
from .contract import (admission, create_json, require, TASK, ORDER, LAUNCH_BLOCKERS)


def check_runtime(root,plan):
    from downstream_eval.integration.harbor_adapter import verify_sources
    verify_sources(Path(root))
    require(os.name!='nt','launch inside the pinned Linux control environment')
    require({k:importlib.metadata.version(k) for k in plan['runtime_versions']}==plan['runtime_versions'],
            'pinned runtime dependency versions')
    for name in ('agent_image_id','scorer_image_id'):
        image=plan['runtime'][name]
        actual=subprocess.run(['docker','image','inspect',image,'--format','{{.Id}}'],
                              capture_output=True,text=True,check=True).stdout.strip()
        require(actual==image,'pinned container image')


def run(root,output):
    require(os.environ.get('CORRECTED_SKILL_ALLOW_PAID')=='1','explicit paid launch flag absent')
    require(not LAUNCH_BLOCKERS,'launch protocol incomplete: '+'; '.join(LAUNCH_BLOCKERS))
    root,output=Path(root).resolve(),Path(output).resolve()
    plan,ledger,configs=admission(root,output)
    check_runtime(root,plan)
    require(os.environ.get(plan['model']['api_key_environment_variable']),'credential loader required')
    # These imports occur only after actual authorization/ledger/runtime admission.
    from harbor.models.trial.config import TrialConfig
    from downstream_eval.sgb.task_adapters.audited.common import native_trial
    from downstream_eval.sgb.task_adapters.audited.json_task import for_task
    adapter=for_task(root,read(root/'configs/tasks/sgb'/(TASK+'.json')))
    adapter.verify_assets()
    native={label:TrialConfig.model_validate(configs[label]) for label in ORDER}
    with (output/'batch.started').open('x') as stream:
        stream.write('Single-use CorrectedSkill batch. No restart or replacement trials.\n')
    for label in ORDER:
        _,ledger,_=admission(root,output,label)
        lease=ledger.begin(label,native[label].trial_name)
        previous=os.environ.get('P1_BUDGET_LEASE')
        os.environ['P1_BUDGET_LEASE']=lease
        evidence={'infra_ok':False,'skill_read':False,'task_success':None,'scoring_status':'NOT_RUN'}
        try:
            create_json(output/'outcomes'/label/'start.json',
                        {'label':label,'trial_id':native[label].trial_name,'condition':plan['conditions'][label],
                         'status':'RUNNING','authorization_id':plan['authorization_id']})
            trial,result=asyncio.run(native_trial(native[label]))
            create_json(output/'outcomes'/label/'native.json',result)
            require(not result.get('exception_info'),'native Trial failed')
            # Never infer delivery from an access log. Read private guard records.
            log=trial.paths.trial_dir/'p1-observer/p1-exposure-response.jsonl'
            events=[json.loads(s) for s in log.read_text(encoding='utf-8').splitlines()]
            require(any(e.get('complete_context') and 200<=e.get('http_status',0)<300 for e in events),
                    'no successful complete-context request')
            evidence['skill_read']=True
            score=grade_export(root,TASK,trial,output/'outcomes'/label/'oracle',
                               total_seconds=plan['budget']['verifier_timeout_sec'])
            create_json(output/'outcomes'/label/'score.json',score)
            evidence.update(scoring_status=score['status'],task_success=score['task_success'])
            require(score.get('infra_ok') is True and score['task_result']['tests']==10,
                    'independent Oracle incomplete')
            evidence={'infra_ok':True,'skill_read':True,'task_success':bool(score['task_success']),'scoring_status':'SCORED'}
        finally:
            proceed=ledger.finish(label,native[label].trial_name,lease,evidence)
            create_json(output/'outcomes'/label/'admission_end.json',
                        {'label':label,'trial_id':native[label].trial_name,'status':'DONE' if proceed else 'STOPPED',
                         'evidence':evidence,'continue':proceed,'budget':ledger.snapshot()})
            if previous is None: os.environ.pop('P1_BUDGET_LEASE',None)
            else: os.environ['P1_BUDGET_LEASE']=previous
        require(proceed,'Trial stop condition; no automatic retries')
    return {'status':'COMPLETED','trials':ORDER}
