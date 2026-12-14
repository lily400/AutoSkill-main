"""Zero-model checks for exact B1 generation grants; invented fixtures stay in ASdoc."""
import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

LAB = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(LAB), str(LAB/'src'), str(LAB/'tests')]
import test_b1_skillbank as fixtures
from degradation_lab.io import read, write, sha256
from degradation_lab.runner import ExperimentRunner
from degradation_lab.sgb import CONFIG, REGISTRY, REVISION


class GenerationGrants(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.Plans('test_plan_creates_no_run_or_model_call')
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.root = self.f.root
        self.case = self.f.case
        self.casepath = self.root/'cases/sgb'/self.case/'case.json'
        case = read(self.casepath)
        case['execution_gate'] = 'data/admission.json'
        write(self.casepath, case)
        self.gatepath = self.root/case['execution_gate']
        write(self.gatepath, {'status': 'PASS', 'case_id': self.case, 'task_id': 'fixture-task'})
        self.cfgrel = 'configs/runtime/generation_config.json'
        cfg = read(self.root/case['generation_config'])
        resolution = self.f.bank.families.resolve(self.f.task['sources'])
        self.f.bank.families.runtime(cfg, resolution, self.root/'configs/runtime')
        self.config = read(self.root/self.cfgrel)
        self.limits = {'max_http_calls': self.config['max_http_calls'] + 17,
                       'max_observed_total_tokens': self.config['max_observed_total_tokens'] + 12000}
        self.evidence = 'data/current-user-approval.md'
        (self.root/self.evidence).write_text('Invented explicit approval for a zero-model test.', encoding='utf-8')
        self.output = 'data/b1-generation-grant.json'
        spec = importlib.util.spec_from_file_location('test_exact_b1_generation_cli',
                                                      LAB/'scripts/sgb/authorize_generation.py')
        self.cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.cli)
        self.runner = ExperimentRunner(self.root)

    def call(self, extra=(), *, b1=True, approve=True):
        args = ['authorize-generation', '--case', self.case, '--run-id', 'fresh-b1-fixture']
        if b1:
            args += ['--generation-config', self.cfgrel, '--authorization-output', self.output]
        if approve:
            args += ['--approve']
        with patch.object(self.cli, 'ROOT', self.root), patch.object(sys, 'argv', args + list(extra)), \
                contextlib.redirect_stdout(io.StringIO()) as stream:
            self.cli.main()
        return stream.getvalue()

    def fresh(self):
        cfg = copy.deepcopy(self.config)
        cfg.update(self.limits)
        write(self.root/self.cfgrel, cfg)
        self.call(['--max-http-calls', str(self.limits['max_http_calls']),
                   '--max-observed-total-tokens', str(self.limits['max_observed_total_tokens']),
                   '--approval-evidence', self.evidence])
        return read(self.root/self.output)

    def resolve(self):
        return self.runner.resolve(self.case, 'clean', generation_config=self.cfgrel,
                                   authorization=self.output)

    def registry(self, sources=None, *, ambiguous=False):
        rows = [{'task_key': 'fixture-registered-task', 'generation_case_id': self.case,
                 'original_task_id': 'fixture-task',
                 'sources': sources if sources is not None else self.f.task['sources']}]
        rows += [{'task_key': 'fixture-padding-' + str(i)} for i in range(186)]
        if ambiguous:
            rows[-1].update(generation_case_id=self.case, original_task_id='fixture-other',
                            sources=self.f.task['sources'])
        registry = self.root/REGISTRY
        registry.parent.mkdir(parents=True, exist_ok=True)
        registry.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')
        write(self.root/CONFIG, {'revision': REVISION, 'registry': REGISTRY,
                                'registry_sha256': sha256(registry)})
        gate = read(self.gatepath)
        gate.pop('task_id', None)
        write(self.gatepath, gate)

    def test_missing_task_id_derives_from_protected_registry_and_exact_sources(self):
        self.registry(list(reversed(self.f.task['sources'])))
        before = self.gatepath.read_bytes()
        self.call(['--approval-evidence', self.evidence])
        grant = read(self.root/self.output)
        self.assertEqual(grant['task_id'], 'fixture-task')
        self.assertEqual(grant['source_admission'],
                         {'path': 'data/admission.json', 'sha256': sha256(self.gatepath)})
        self.assertEqual(self.gatepath.read_bytes(), before)

    def test_source_subset_superset_and_wrong_hash_cannot_derive_task(self):
        refs = self.f.task['sources']
        invalid = [refs[:1], refs + [dict(refs[0], sha256='0'*64)],
                   [dict(refs[0], sha256='0'*64), refs[1]]]
        for sources in invalid:
            with self.subTest(sources=sources):
                self.registry(sources)
                with self.assertRaisesRegex(SystemExit, 'unambiguous admitted task/source binding'):
                    self.call()
                self.assertFalse((self.root/self.output).exists())

    def test_ambiguous_registry_case_binding_is_blocked(self):
        self.registry(ambiguous=True)
        with self.assertRaisesRegex(SystemExit, 'unambiguous'):
            self.call()

    def test_registry_hash_drift_cannot_supply_task_identity(self):
        self.registry()
        with (self.root/REGISTRY).open('a', encoding='utf-8') as stream:
            stream.write('\n')
        with self.assertRaisesRegex(ValueError, 'Registry changed'):
            self.call()

    def test_repeat_and_approval_evidence_are_recorded_without_touching_admission(self):
        before = self.gatepath.read_bytes()
        self.call(['--approval-evidence', self.evidence])
        request = read(self.root/self.output)['requested_generation']
        self.assertEqual(request['repeat'], 1)
        self.assertEqual(request['approval_evidence'],
                         {'path': self.evidence, 'sha256': sha256(self.root/self.evidence)})
        self.assertEqual(self.gatepath.read_bytes(), before)

    def test_fresh_budget_requires_two_explicit_limits_and_evidence(self):
        variants = [
            ['--max-http-calls', '20'],
            ['--max-observed-total-tokens', '30000'],
            ['--max-http-calls', '20', '--max-observed-total-tokens', '30000'],
            ['--max-http-calls', '20', '--approval-evidence', self.evidence],
            ['--max-observed-total-tokens', '30000', '--approval-evidence', self.evidence],
        ]
        for args in variants:
            with self.subTest(args=args), self.assertRaisesRegex(SystemExit, 'both limits'):
                self.call(args)
        self.assertFalse((self.root/self.output).exists())

    def test_missing_evidence_file_cannot_authorize_fresh_budget(self):
        cfg = copy.deepcopy(self.config)
        cfg.update(self.limits)
        write(self.root/self.cfgrel, cfg)
        with self.assertRaisesRegex(SystemExit, 'Missing current user authorization evidence'):
            self.call(['--max-http-calls', str(self.limits['max_http_calls']),
                       '--max-observed-total-tokens', str(self.limits['max_observed_total_tokens']),
                       '--approval-evidence', 'data/missing-approval.md'])

    def test_new_config_budget_must_match_both_explicit_limits(self):
        cfg = copy.deepcopy(self.config)
        cfg.update(self.limits)
        write(self.root/self.cfgrel, cfg)
        for key in self.limits:
            values = dict(self.limits)
            values[key] += 1
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'exactly match'):
                self.call(['--max-http-calls', str(values['max_http_calls']),
                           '--max-observed-total-tokens', str(values['max_observed_total_tokens']),
                           '--approval-evidence', self.evidence])

    def test_changed_budget_without_explicit_limits_is_blocked(self):
        cfg = copy.deepcopy(self.config)
        cfg.update(self.limits)
        write(self.root/self.cfgrel, cfg)
        with self.assertRaisesRegex(ValueError, 'non-Family'):
            self.call(['--approval-evidence', self.evidence])

    def test_valid_fresh_grant_records_limits_base_and_evidence(self):
        grant = self.fresh()
        fresh = grant['fresh_budget_authorization']
        self.assertEqual(fresh['limits'], self.limits)
        self.assertEqual(fresh['approval_evidence'], grant['requested_generation']['approval_evidence'])
        self.assertEqual(fresh['base_configuration'],
                         {'path': 'configs/generation.json',
                          'sha256': sha256(self.root/'configs/generation.json')})
        self.assertEqual(grant['requested_generation']['configuration_sha256'],
                         sha256(self.root/self.cfgrel))

    def test_runner_resolves_recorded_fresh_budget_and_classified_family(self):
        self.fresh()
        bundle, _, _, config = self.resolve()
        self.assertEqual(bundle['case']['execution_gate'], self.output)
        self.assertEqual(bundle['case']['generation_config'], self.cfgrel)
        for key, value in self.limits.items():
            self.assertEqual(config[key], value)
        self.assertEqual(config['pipeline']['family_name'],
                         self.f.bank.families.families['scrapy-framework']['family_name'])

    def test_fresh_budget_does_not_allow_model_window_or_worker_changes(self):
        self.fresh()
        original = read(self.root/self.cfgrel)
        for field in ('model', 'window', 'workers'):
            cfg = copy.deepcopy(original)
            if field == 'model':
                cfg['llm']['model'] = 'invented-other-model'
            elif field == 'window':
                cfg['pipeline']['max_chars_per_chunk'] += 1
            else:
                cfg['pipeline']['extract_workers'] += 1
            write(self.root/self.cfgrel, cfg)
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'non-Family'):
                self.resolve()
        write(self.root/self.cfgrel, original)

    def test_evidence_file_hash_drift_is_blocked_by_runner(self):
        self.fresh()
        (self.root/self.evidence).write_text('Changed private fixture approval.', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'user evidence changed'):
            self.resolve()

    def test_base_config_byte_drift_is_blocked_even_if_semantically_equal(self):
        self.fresh()
        base = self.root/'configs/generation.json'
        base.write_text(base.read_text(encoding='utf-8') + '\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'user evidence changed'):
            self.resolve()

    def test_mismatched_recorded_approval_or_budget_is_blocked(self):
        original = self.fresh()
        for field in ('evidence', 'request-budget', 'status'):
            grant = copy.deepcopy(original)
            if field == 'evidence':
                grant['requested_generation']['approval_evidence']['sha256'] = '0'*64
            elif field == 'request-budget':
                grant['requested_generation']['max_http_calls'] += 1
            else:
                grant['fresh_budget_authorization']['authorization_status'] = 'UNAUTHORIZED'
            write(self.root/self.output, grant)
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'user evidence changed'):
                self.resolve()

    def test_recorded_and_preview_limits_cannot_be_combined(self):
        self.fresh()
        with self.assertRaisesRegex(ValueError, 'cannot be combined'):
            self.runner.resolve(self.case, 'clean', generation_config=self.cfgrel,
                                authorization=self.output, budget_limits=self.limits)

    def test_b1_without_budget_override_remains_compatible(self):
        before = self.gatepath.read_bytes()
        self.call()
        grant = read(self.root/self.output)
        self.assertNotIn('fresh_budget_authorization', grant)
        self.assertNotIn('approval_evidence', grant['requested_generation'])
        self.assertEqual(grant['requested_generation']['repeat'], 1)
        self.resolve()
        self.assertEqual(self.gatepath.read_bytes(), before)

    def test_legacy_cli_preview_and_approval_remain_compatible(self):
        gate = read(self.gatepath)
        gate.update(status='BLOCKED', authorization_contract='exact-generation-v1',
                    requested_generation={})
        write(self.gatepath, gate)
        before = self.gatepath.read_bytes()
        self.assertIn('PREVIEW_ONLY', self.call(b1=False, approve=False))
        self.assertEqual(self.gatepath.read_bytes(), before)
        self.assertIn('AUTHORIZED_GENERATION', self.call(b1=False))
        saved = read(self.gatepath)
        self.assertEqual(saved['status'], 'PASS')
        self.assertEqual(saved['requested_generation']['configuration'], 'configs/generation.json')
        self.assertEqual(saved['requested_generation']['max_http_calls'], self.config['max_http_calls'])
        backups = list(self.gatepath.parent.glob(self.gatepath.name + '.bak.*'))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), before)


if __name__ == '__main__':
    unittest.main()

