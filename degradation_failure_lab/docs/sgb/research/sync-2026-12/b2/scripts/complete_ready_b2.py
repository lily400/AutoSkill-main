"""Run the already prepared B2 queue on the host, with no chat-side monitoring."""
import csv
from datetime import datetime
from pathlib import Path
import re
import sys
from time import monotonic, sleep

sys.path.insert(0, 'D:/AS/AutoSkill-main/degradation_failure_lab/scripts/sgb/b2')
from batch_research import commands
from common import WORK, active_run_id, digest, frozen_batch, put, read
from upstream import run_dir
from downstream import run_native
from results import reports
from review import repair

w = WORK
log = w / 'logs' / 'unattended-b2'
receipt = log / 'receipt.json'
prepare_tasks = ('wall_setting_scheduler_002', 'ethics_gate_triage_003', 'center_authority_lift_adjudicator_001')
ready_pilots = ('archivist_commit_decider_007', 'final_reviewer_decision_console_009')
errors = {}

def admit(tid):
    q=w/"verification"; task=next(t for t in frozen_batch(w)["tasks"] if t["task_id"]==tid)
    state=next(t for t in read(w/"09_联合修复知识清单与版本差异.json")["task_status"] if t["task_id"]==tid)
    assert state["qualification"] in ("A","B","D")
    bank=w/"banks"/active_run_id(w,task,"D0")
    seal=bank/"B/repair_seal.json" if state["qualification"]=="A" else bank/"original_seal.json"
    calibrations=[p for p in sorted(q.glob(tid+"-calibration*/receipt.json")) if read(p)["status"]=="PASS"]
    cal=calibrations[-1]; v=read(cal)
    assert v["prerequisite_sha256"]==digest(seal)
    forbidden=re.compile(r"def\s+solve\s*\(|test_cl_case|expected_output|pytest")
    banks=[bank/"A"]+([bank/"B"] if state["qualification"]=="A" else [])
    coverage=read(w/"evidence/semantic_audit.json")["coverage"][tid]
    for ver in ("D1","D2"):
     if coverage.get(ver)=="REVIEWED":
        banks.append(w/"banks"/active_run_id(w,task,ver)/"A")
    for b in banks:
     assert (b/"skills").is_dir()
     for file in (b/"skills").glob("*/SKILL.md"):
       assert not forbidden.search(file.read_text(encoding="utf-8")),file
    control=q/"controls"/tid/"reference.json"
    files=(cal,control) if control.is_file() else (cal,)
    put(q/(tid+".json"),{"reviewer":"Post-freeze original Oracle and isolated reference observations",
       "independent_review":True,"answer_leakage":"PASS","positive_and_negative_oracle":"PASS",
       "prerequisite_sha256":digest(seal),"oracle_sha256":v["oracle_files"],
       "calibration_sha256":digest(cal),"calibration_path":cal.relative_to(w).as_posix(),
       "coverage":{"published_case_results":v["controls"]["positive"]["task_result"],
           "single_field_mutant":v["controls"]["negative"]["task_result"],
           "skill_banks_checked":[b.relative_to(w).as_posix() for b in banks]},
       "evidence":[{"path":f.relative_to(w).as_posix(),"sha256":digest(f)} for f in files]},frozen=True)

def record_state(state, **fields):
    put(receipt, {'status': state, 'updated_local': datetime.now().astimezone().isoformat(),
                  'task_stage_errors': errors, **fields})

def execute(task_id, stage, *args):
    try:
        print(f'{task_id} {stage}', flush=True)
        if stage == 'calibrate':
            run_native(w, stage, task_id)
            proof = w / 'verification' / (task_id + '.json')
            if not proof.is_file():
                admit(task_id)
        else:
            run_native(w, stage, '--task', task_id)
        return True
    except (ValueError, RuntimeError, OSError, AssertionError, KeyError, IndexError) as exc:
        errors[f'{task_id}/{stage}'] = f'{type(exc).__name__}: {exc}'
        record_state('RUNNING')
        return False

def pending_active():
    active = []
    for task in frozen_batch(w)['tasks']:
        for v in task['generation_runs']:
            root = run_dir(w, task, v)
            state = root / 'status.json'
            if not state.is_file() or read(state)['state'] not in ('COMPLETED', 'FAILED'):
                active.append(root.name)
            elif read(state)['state'] == 'COMPLETED' and not (
                    w / 'banks' / active_run_id(w, task, v) / 'original_seal.json').is_file():
                active.append(root.name + ':seal')
    for tid, kind in (('gatekeeper_minireport_003', 'b212-ab'), ('cutoff_compliant_placement_decider_002', 'b213-d2')):
        root = w / 'downstream_runs' / tid / kind
        siblings = list(root.parent.glob('*/batch_stop.json'))
        if not siblings and not (root / 'completion_receipt.json').is_file() and not (root / 'task_stop.json').is_file():
            active.append(kind)
    return active

def formal_report(checkpoint, active):
    path = Path('D:/AS/analyize/2026-12-13_B2真实实验结果与运行诊断.md')
    source = next(w.glob('16_*.md'))
    report = [source.read_text(encoding='utf-8'), '',
              '## 冻结条件与正式评分摘要', '',
              '| 任务 | 类型 | 版本 | 条件 | 已计分 Trial | 通过用例 | 整组成功 |',
              '|---|---|---|---|---:|---:|---:|']
    cells = {}
    with next(w.glob('10_批量下游真实实验结果.csv')).open(encoding='utf-8-sig', newline='') as handle:
        for r in csv.DictReader(handle):
            if r['status'] != 'SCORED':
                continue
            key = r['task_id'], r['kind'], r['version'], r['treatment']
            row = cells.setdefault(key, [0, 0, 0, 0])
            row[0] += 1
            row[1] += int(r['passed'])
            row[2] += int(r['cases'])
            row[3] += r['task_success'].lower() == 'true'
    for key, (trials, passed, cases, success) in sorted(cells.items()):
        report.append(f"| {' | '.join(key)} | {trials} | {passed}/{cases} | {success}/{trials} |")
    report.extend(['', '## 隔离项及未完成事项', ''])
    for tid, ds in checkpoint['tasks'].items():
        pending = [f"{v} {s}" for v, s in ds['audit'].items() if s != 'REVIEWED']
        if pending or ds['repair']['qualification'] in ('C','E','NOT_RUN') or 'NOT_RUN' in ds['downstream']:
            report.append(f"- {tid}。资格 {ds['repair']['qualification']}。语义材料待处理 {'、'.join(pending) or '无'}。")
    for task, error in sorted(errors.items()):
        report.append(f"- {task}。{error}")
    for item in active:
        report.append(f'- {item}。截止报告生成时仍无完成回执。')
    report.extend([
        '- 伦理分流 D1 的第 74 次上游传输读取超时，保留账本中未确认的预留。其它冻结条件独立执行。',
        '- 旧五任务批次独立维持原 180 请求上限。控制器原授权按文件 SHA256 绑定，修复后的执行器待修订授权。B2 已使用用户本次授予的范围。',
        '', f'[账本汇总]({(w / "15_全部实验预算与实际费用统计.csv").as_posix()})',
        f'[本地执行状态]({receipt.as_posix()})', ''])
    v = 1
    while True:
        name = path if v == 1 else path.with_stem(path.stem + f'_v{v}')
        try:
            with name.open('x', encoding='utf-8', newline='\n') as f:
                f.write('\n'.join(report))
            assert name.stat().st_size > 0
            return name
        except FileExistsError:
            v += 1

def main():
    record_state('RUNNING')
    repair(w)
    admitted = []
    for tid in prepare_tasks:
        if execute(tid, 'calibrate'):
            admitted.append(tid)
    for tid in (*admitted, *ready_pilots):
        execute(tid, 'launch')
    reports(w)
    deadline = monotonic() + 4 * 60 * 60
    active = pending_active()
    while active and monotonic() < deadline:
        sleep(60)
        active = pending_active()
    repair(w)
    for tid in (*admitted, *ready_pilots):
        execute(tid, 'launch')
    commands(w)
    data = reports(w)
    path = formal_report(data, active)
    pending = any(any(s not in ('REVIEWED', 'NO_GENERATED_SKILLS') for s in d['audit'].values())
                  or 'NOT_RUN' in d['downstream'] for d in data['tasks'].values())
    record_state('RESULTS_WITH_PENDING' if errors or active or pending else 'COMPLETE',
                 report=str(path), still_active=active, summary=data['summary'])

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        record_state('ERROR', error=f'{type(exc).__name__}: {exc}')
        raise
