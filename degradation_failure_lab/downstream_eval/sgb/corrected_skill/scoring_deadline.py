"""One wall-clock deadline around the unchanged isolated Oracle worker."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import uuid


def terminate_worker(process):
    if process.poll() is None:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    process.wait(timeout=5)


def cleanup_worker_containers(token):
    """Only this worker's unguessable label; cleanup never extends scoring eligibility."""
    label = 'correctedskill.scoring=' + token
    record = {'status':'UNKNOWN','label':label}
    try:
        listed = subprocess.run(['docker','ps','-aq','--filter','label='+label],
                                capture_output=True,text=True,timeout=3,check=True)
        ids = listed.stdout.split()
        if any(len(cid) not in (12,64) or any(c not in '0123456789abcdef' for c in cid) for cid in ids):
            raise ValueError('Unexpected cleanup container identity')
        if ids:
            subprocess.run(['docker','rm','-f',*ids],capture_output=True,text=True,timeout=5,check=True)
        remaining = subprocess.run(['docker','ps','-aq','--filter','label='+label],
                                   capture_output=True,text=True,timeout=3,check=True).stdout.strip()
        record.update(status='PASS' if not remaining else 'FAILED', removed=ids, remaining=remaining)
    except (OSError,ValueError,subprocess.SubprocessError) as error:
        record.update(error_type=type(error).__name__, error=str(error))
    return record


def grade_export(root, task_id, trial, output, *, total_seconds=60):
    if total_seconds != 60:
        raise ValueError('CorrectedSkill requires exactly 60 seconds for total verification')
    started = time.monotonic()
    deadline = started + total_seconds
    output = Path(output)
    output.mkdir(parents=True,exist_ok=False)
    token = uuid.uuid4().hex
    candidate, candidate_hash = trial._scrapy041_export
    result = {'status':'UNSCORED','infra_ok':False,'task_success':None,
              'failure_category':'submission_origin_unknown','task_result':None}
    process = None
    decision_time = started
    timed_out = False
    cleanup = {'status':'NOT_NEEDED'}
    try:
        if candidate is None:
            return result
        command = [sys.executable,'-B','-m','downstream_eval.sgb.corrected_skill.scoring_worker',
                   '--root',str(Path(root).resolve()),'--task',task_id,'--candidate',str(candidate),
                   '--sha256',candidate_hash,'--output',str(output),'--token',token]
        with (output/'worker.stdout.txt').open('xb') as stdout, (output/'worker.stderr.txt').open('xb') as stderr:
            process = subprocess.Popen(command,stdout=stdout,stderr=stderr,start_new_session=True)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise subprocess.TimeoutExpired(command, total_seconds)
            process.wait(timeout=remaining)
        if time.monotonic() >= deadline:
            raise subprocess.TimeoutExpired(command,total_seconds)
        if process.returncode != 0:
            raise RuntimeError('Isolated Oracle worker failed')
        value = json.loads((output/'worker_result.json').read_text(encoding='utf-8'))
        if time.monotonic() >= deadline:
            raise subprocess.TimeoutExpired(command,total_seconds)
        if value.get('infra_ok') is True:
            result = dict(value,status='SCORED')
        else:
            result = dict(value,status='UNSCORED',task_success=None)
    except subprocess.TimeoutExpired:
        timed_out = True
        result.update(status='UNSCORED',infra_ok=False,task_success=None,task_result=None,
                      failure_category='verifier_total_timeout')
    except (OSError,ValueError,RuntimeError) as error:
        result.update(failure_category='verifier_worker_error',error_type=type(error).__name__,error=str(error))
    finally:
        decision_time = time.monotonic()
        if process is not None:
            try:
                terminate_worker(process)
            except (OSError,subprocess.SubprocessError) as error:
                result.update(status='UNSCORED',infra_ok=False,task_success=None,
                              failure_category='verifier_termination_unknown',termination_error=str(error))
            cleanup = cleanup_worker_containers(token)
            if cleanup['status'] != 'PASS':
                result.update(status='UNSCORED',infra_ok=False,task_success=None)
                if not timed_out:
                    result['failure_category']='verifier_cleanup_unknown'
            if time.monotonic() >= deadline:
                timed_out = True
                result.update(status='UNSCORED',infra_ok=False,task_success=None,task_result=None,
                              failure_category='verifier_total_timeout')
        timing = {'total_limit_sec':total_seconds,'scoring_elapsed_sec':decision_time-started,
                  'timed_out':timed_out,'worker_token':token,'cleanup':cleanup,
                  'cleanup_elapsed_sec':time.monotonic()-decision_time,
                  'deadline_scope':'worker startup, container preparation, observations, Oracle, result receipt'}
        result['verification_deadline'] = timing
        (output/'deadline_result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return result
