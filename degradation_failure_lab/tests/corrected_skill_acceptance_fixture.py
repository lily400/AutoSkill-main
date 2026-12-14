"""Offline fixture for current acceptance checks, independent of historical grants."""

import json
from pathlib import Path
import re
import shutil
from unittest.mock import patch

from degradation_lab.io import read, sha256
from downstream_eval.integration.request_budget import BudgetStop


def check_historical_plan(test, contract, lab, experiment):
    output = contract.output_path(lab, experiment)
    plan = read(output / 'plan.json')
    changed = 'downstream_eval/integration/model_connectivity.py'
    test.assertNotEqual(plan['frozen'][changed], sha256(lab / changed))
    receipt = output / 'offline_acceptance.json'
    before = receipt.read_bytes() if receipt.exists() else None
    with test.assertRaisesRegex(BudgetStop, 'frozen input changed: ' + re.escape(changed)):
        contract.validate_plan(lab, output)
    test.assertEqual(receipt.read_bytes() if receipt.exists() else None, before)


def check_invalid_acceptance(test, contract, lab, source, module_name):
    root = test.directory / 'current-unapproved'
    original = 'runs/gen/sgb/case101_monitor/clean/_snapshots/' + contract.GENERATOR + '/skills'
    shutil.copytree(lab / original, root / original)
    # Real prepare/validate_plan build and check the isolated plan and the exact pair.
    # The source lookup is the only stub; the historical test exercises it unmodified.
    task = dict(task_path='fixture-task', runtime_lock='fixture-task/runtime.lock.json',
                profile_template='fixture-task/profile.json')
    copy = [contract.CONFIG, contract.NOTE, 'configs/sgb/clean_pair_protocol.json',
            Path(contract.__file__).relative_to(lab)]
    for name in copy:
        destination = root / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(lab / name, destination)
    for name in [task['runtime_lock'], task['profile_template'],
                 'tests/' + module_name + '.py', 'tests/test_corrected_skill_runtime.py',
                 'tests/test_corrected_skill_live_admission.py', 'configs/datasets/sgb.json',
                 'data/manifests/sgb/tasks.jsonl', 'configs/tasks/sgb/' + contract.TASK + '.json',
                 'downstream_eval/configs/runner.lock.json', 'downstream_eval/p1.py',
                 'downstream_eval/scoring/results.py', 'configs/downstream_runtime.json',
                 'scripts/Invoke-ProjectCredential.ps1']:
        destination = root / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text('{}\n', encoding='utf-8')
    # The legacy R03 contract fixes this literal; the temporary root supplies isolation.
    experiment = 'csm01e06' if module_name == 'test_corrected_skill_r03' else 'csm01fixture-stale-acceptance'
    output = contract.output_path(root, experiment)
    names = [module_name + '.CorrectedSkillTests.test_%02d_fixture' % n for n in range(1, 11)]
    names += ['test_corrected_skill_live_admission.LiveAdmissionTests.' + name for name in (
        'test_full_gate_once_live_checks_every_time', 'test_frozen_change_is_rejected',
        'test_approval_change_is_rejected', 'test_halt_and_bad_lease_are_rejected',
        'test_policy_or_owner_change_is_rejected')]
    names += ['test_corrected_skill_runtime.' + name for name in (
        'ReadonlyTests.test_readonly_mount_source_permissions_and_submounts',
        'ReadonlyTests.test_probe_requires_EROFS_not_permissions_only',
        'ReadonlyTests.test_native_upload_is_empty_and_discovery_preserved',
        'DeadlineTests.test_preparation_observation_and_oracle_share_one_deadline',
        'DeadlineTests.test_late_success_is_unscored',
        'DeadlineTests.test_cleanup_failure_stays_unscored')]
    with patch.object(contract, 'verify_origin', return_value=(task, {})):
        contract.prepare(root, source, experiment)
        plan = contract.validate_plan(root, output)
        good = dict(acceptance_contract='corrected-skill-zero-model-v3',
                    experiment_id=experiment, plan_file_sha256=sha256(output / 'plan.json'),
                    tested_files=plan['frozen'], status='PASS', failures=[], errors=[], skipped=[],
                    tests_run=len(names), passed=names, real_model_calls=0,
                    native_terminus_runs=0, harbor_scoring_runs=0)
        contract.validate_acceptance(output, plan, good)
        for index, (changes, reason) in enumerate((
                ({'experiment_id': 'b1m01e01'}, 'stale or unbound'),
                ({'tested_files': {}}, 'stale or unbound'),
                ({'plan_file_sha256': 'wrong'}, 'stale or unbound'),
                ({'status': 'FAIL'}, 'required zero-model acceptance'),
                ({'real_model_calls': 1}, 'required zero-model acceptance'),
                ({'passed': []}, 'live admission regression evidence absent'),
                ({'native_terminus_runs': 1}, 'required zero-model acceptance'))):
            with test.subTest(changes=changes):
                evidence = test.directory / f'invalid-acceptance-{index}.json'
                evidence.write_text(json.dumps(dict(good, **changes)), encoding='utf-8')
                with test.assertRaisesRegex(BudgetStop, reason):
                    contract.record_acceptance(root, output, evidence)
    for name in ('offline_acceptance.json', 'authorization.json', 'budget.sqlite3'):
        test.assertFalse((output / name).exists())
