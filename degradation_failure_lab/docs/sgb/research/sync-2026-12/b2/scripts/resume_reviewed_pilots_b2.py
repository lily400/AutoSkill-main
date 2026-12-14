from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import runpy

w = Path('D:/ASdoc/2026-12-13_B2二十任务扩展')
ctx = runpy.run_path(str(w / 'scripts/complete_ready_b2.py'))
jobs = (('ethics_gate_triage_003', 'D2', 'b209-d2'),
        ('final_reviewer_decision_console_009', 'D1', 'b217-d1'))
receipt = w / 'logs/unattended-b2/pilot-continuation.json'
coverage = ctx['read'](w / 'evidence/semantic_audit.json')['coverage']
for tid, version, scope in jobs:
    assert coverage[tid][version] == 'REVIEWED' and (w/'verification'/f'{tid}.json').is_file()
ctx['put'](receipt, {'status': 'RUNNING', 'scopes': [j[2] for j in jobs]})

def run(job):
    tid, version, scope = job
    try:
        print(f'{tid} {version} launch', flush=True)
        ctx['run_native'](w, 'launch', '--task', tid)
        root = w / 'downstream_runs' / tid / scope
        if (root / 'completion_receipt.json').is_file():
            return scope, 'COMPLETE'
        return scope, 'INCOMPLETE_SEE_EXISTING_CONTRACT_AND_LEDGER'
    except (OSError, ValueError, RuntimeError) as e:
        return scope, f'{type(e).__name__}: {e}'

with ThreadPoolExecutor(max_workers=2) as executor:
    outcomes = dict(executor.map(run,jobs))
checkpoint = ctx['reports'](w)
ctx['errors'].update({scope: state for scope,state in outcomes.items() if state != 'COMPLETE'})
path = ctx['formal_report'](checkpoint, [])
ctx['put'](receipt, {'status': 'RESULTS_WITH_PENDING', 'outcomes': outcomes, 'report': str(path),
                      'scored_trials': checkpoint['summary']['scored_trials']})
