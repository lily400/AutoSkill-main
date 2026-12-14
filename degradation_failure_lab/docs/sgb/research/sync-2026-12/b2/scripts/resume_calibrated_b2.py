from pathlib import Path
import runpy

work = Path('D:/ASdoc/2026-12-13_B2二十任务扩展')
ctx = runpy.run_path(str(work / 'scripts/complete_ready_b2.py'))
tasks = ('wall_setting_scheduler_002', 'center_authority_lift_adjudicator_001')
status = work / 'logs/unattended-b2/calibration-recovery.json'
errors = {}
ctx['put'](status, {'status': 'RUNNING', 'tasks': tasks})
for task in tasks:
    try:
        if not (work / 'verification' / (task + '.json')).is_file():
            ctx['admit'](task)
        print(f'{task} launch', flush=True)
        ctx['run_native'](work, 'launch', '--task', task)
    except (OSError, ValueError, RuntimeError, AssertionError, KeyError, IndexError) as exc:
        errors[task] = f'{type(exc).__name__}: {exc}'
        print(task, errors[task], flush=True)
try:
    ctx['reports'](work)
except (OSError, ValueError, KeyError) as exc:
    errors['report'] = f'{type(exc).__name__}: {exc}'
ctx['put'](status, {'status': 'RESULTS_WITH_PENDING' if errors else 'COMPLETE', 'tasks': tasks, 'errors': errors})
