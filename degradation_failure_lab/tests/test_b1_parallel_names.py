"""Zero-model B1 trial namespaces; no model, Docker or Agent execution."""
from dataclasses import asdict
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
from types import ModuleType
import unittest
from unittest.mock import Mock, patch

LAB = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(LAB), str(LAB / 'src')]
from degradation_lab.io import inventory, read, write
from downstream_eval.sgb import runner
from downstream_eval.p1 import fairness_identity

# The native adapter imports Linux resource helpers; naming tests never execute it.
native = ModuleType('downstream_eval.sgb.task_adapters.scrapy041.adapter')
native.native_trial = Mock(side_effect=AssertionError('No native trial in naming tests'))
spec = importlib.util.spec_from_file_location(
    '_b1_parallel_common_test', LAB / 'downstream_eval/sgb/task_adapters/audited/common.py')
common = importlib.util.module_from_spec(spec)
with patch.dict(sys.modules, {native.__name__: native}):
    spec.loader.exec_module(common)

TEMP = (Path(r'D:\ASdoc\2026-10-28_B1领域Family与SkillBank架构审计') if os.name == 'nt'
        else Path('/run/desktop/mnt/host/d/ASdoc/2026-10-28_B1领域Family与SkillBank架构审计'))
CONDITIONS = {'NoSkill1': 'NoSkill', 'CleanSkill1': 'CleanSkill'}


class ParallelNames(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='b1-names-', dir=TEMP)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for target in ('socket.socket.connect', 'socket.socket.connect_ex',
                       'socket.create_connection', 'subprocess.Popen'):
            guard = patch(target, side_effect=AssertionError('Zero-model test forbids external execution'))
            guard.start()
            self.addCleanup(guard.stop)

    def config(self, task='fixture-task-901', experiment='b1e01', *, binding=True, parent='first'):
        output = self.root / parent / experiment
        output.mkdir(parents=True, exist_ok=True)
        if binding:
            write(output / 'skillbank_reference.json', {'fixture_only': True})
        build, _, _, _ = common.bind(task, Mock(), Mock())
        return output, build(output, 'fixture-gen-01', dict(CONDITIONS))

    def test_different_tasks_and_experiments_get_different_namespaces(self):
        _, one = self.config()
        _, task = self.config(task='fixture-task-902')
        _, experiment = self.config(experiment='b1e02')
        self.assertEqual(len({one.trial_prefix, task.trial_prefix, experiment.trial_prefix}), 3)
        self.assertRegex(one.trial_prefix, r'^audit-b1-[0-9a-f]{12}-$')
        self.assertLessEqual(len(one.trial_prefix + 'cleanskill1__env'), 40)

    def test_same_task_experiment_is_stable_across_output_roots(self):
        _, one = self.config(parent='first')
        _, two = self.config(parent='second')
        self.assertEqual(one.trial_prefix, two.trial_prefix)
        self.assertNotEqual(one.trial_prefix + 'noskill1', one.trial_prefix + 'cleanskill1')

    def test_legacy_without_binding_keeps_original_names(self):
        _, config = self.config(binding=False)
        self.assertEqual(config.trial_prefix, 'audit-')
        self.assertEqual(config.trial_prefix + 'noskill1', 'audit-noskill1')
        self.assertEqual(config.trial_prefix + 'cleanskill1', 'audit-cleanskill1')

    def test_namespace_changes_no_execution_policy_and_preserves_pair_fairness(self):
        output, b1 = self.config()
        _, legacy = self.config(binding=False, parent='legacy')
        actual, expected = asdict(b1), asdict(legacy)
        actual.pop('trial_prefix'); expected.pop('trial_prefix')
        self.assertEqual(actual, expected)
        protocol = read(LAB / 'configs/sgb/clean_pair_protocol.json')
        profile = {'model': protocol['model'], 'budget': protocol['budget']}
        for label, condition in CONDITIONS.items():
            stage = output / 'staged' / condition
            stage.mkdir(parents=True)
            metadata = {}
            if condition == 'CleanSkill':
                (stage / 'fixture-skill').mkdir()
                (stage / 'fixture-skill/SKILL.md').write_text('Invented naming fixture only.\n', encoding='utf-8')
                metadata = {'fixture-skill': {'name': 'fixture', 'description': 'No generated content'}}
            write(output / 'manifests' / (label + '.json'), {
                'arm': label, 'generator_run_id': b1.generator_run_id, 'staged_root': str(stage),
                'files': inventory(stage), 'metadata': metadata})
        with patch.object(runner, 'execution_profile', return_value=profile):
            no_skill = runner.trial_config(output, 'NoSkill1', 'paid', b1)
            clean = runner.trial_config(output, 'CleanSkill1', 'paid', b1)
        self.assertEqual(fairness_identity(no_skill), fairness_identity(clean))
        self.assertEqual(no_skill['agent']['kwargs']['max_turns'], 6)
        self.assertEqual(no_skill['agent']['kwargs']['llm_call_kwargs']['num_retries'], 0)
        self.assertEqual(no_skill['agent']['skills'], [])
        self.assertEqual(clean['agent']['skills'], [str(output / 'staged/CleanSkill')])
        self.assertEqual(no_skill['environment'], clean['environment'])
        self.assertEqual(no_skill['verifier'], {'disable': True})

    def test_binding_marker_does_not_bypass_existing_consumption_verification(self):
        output, config = self.config()
        protocol = read(LAB / 'configs/sgb/clean_pair_protocol.json')
        write(output / 'task_config.json', {'task_key': 'fixture-task-key'})
        write(output / 'profile.json', {
            'task_id': config.task_id, 'experiment_id': config.experiment_id,
            'trial_order': list(CONDITIONS), 'arms': list(CONDITIONS.values()),
            'hard_http_budget': {'order': list(CONDITIONS), 'database': str(output / 'budget.sqlite3')},
            'bank_binding_id': 'fixture-invalid-binding', 'snapshot_id': 'fixture-invalid-snapshot',
            'model': protocol['model'], 'budget': protocol['budget']})
        with patch('degradation_lab.skillbank.verify_consumption',
                   side_effect=ValueError('Invalid fixture provenance')) as verify:
            with self.assertRaisesRegex(ValueError, 'provenance'):
                runner.execution_profile(output, config)
        verify.assert_called_once()


if __name__ == '__main__':
    unittest.main()
