"""Explicit B1 direct-transport grants; no model or network calls."""
import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

LAB = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(LAB), str(LAB/'src'), str(LAB/'tests')]
import test_b1_generation_grants as grant_fixture
from degradation_lab.io import read, write, sha256


class TransportGrants(unittest.TestCase):
    def setUp(self):
        self.f = grant_fixture.GenerationGrants('test_b1_without_budget_override_remains_compatible')
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        config = copy.deepcopy(self.f.config)
        config['llm']['proxy_mode'] = 'direct'
        write(self.f.root/self.f.cfgrel, config)

    def authorize(self, *, approve=True, fresh_budget=False):
        args = ['--proxy-mode', 'direct', '--approval-evidence', self.f.evidence]
        if fresh_budget:
            config = read(self.f.root/self.f.cfgrel)
            config.update(self.f.limits)
            write(self.f.root/self.f.cfgrel, config)
            args += ['--max-http-calls', str(self.f.limits['max_http_calls']),
                     '--max-observed-total-tokens', str(self.f.limits['max_observed_total_tokens'])]
        return self.f.call(args, approve=approve)

    def test_direct_change_without_explicit_flag_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'non-Family'):
            self.f.call(['--approval-evidence', self.f.evidence])

    def test_direct_flag_requires_current_evidence(self):
        with self.assertRaisesRegex(SystemExit, 'current approval evidence'):
            self.f.call(['--proxy-mode', 'direct'])
        with self.assertRaisesRegex(SystemExit, 'Missing current user authorization evidence'):
            self.f.call(['--proxy-mode', 'direct', '--approval-evidence', 'data/missing.md'])
        self.assertFalse((self.f.root/self.f.output).exists())

    def test_transport_flag_requires_independent_b1_configuration(self):
        with self.assertRaisesRegex(SystemExit, 'B1 configuration'):
            self.f.call(['--proxy-mode', 'direct', '--approval-evidence', self.f.evidence], b1=False)

    def test_only_direct_is_authorized(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            self.f.call(['--proxy-mode', 'system', '--approval-evidence', self.f.evidence])
        self.assertEqual(caught.exception.code, 2)

    def test_flag_must_match_selected_configuration(self):
        write(self.f.root/self.f.cfgrel, self.f.config)
        with self.assertRaisesRegex(ValueError, 'exactly match'):
            self.authorize()

    def test_preview_binds_configuration_sources_base_and_proof_without_writing(self):
        output = self.authorize(approve=False)
        grant, _ = json.JSONDecoder().raw_decode(output)
        transport = grant['transport_authorization']
        self.assertEqual(transport['configuration'],
                         {'path': self.f.cfgrel, 'sha256': sha256(self.f.root/self.f.cfgrel)})
        self.assertEqual(transport['source_admission'], grant['source_admission'])
        self.assertEqual(transport['input_manifest_sha256'], grant['input_manifest_sha256'])
        self.assertEqual(transport['approval_evidence'], grant['requested_generation']['approval_evidence'])
        self.assertEqual(transport['base_configuration'],
                         {'path': 'configs/generation.json',
                          'sha256': sha256(self.f.root/'configs/generation.json')})
        self.assertFalse((self.f.root/self.f.output).exists())

    def test_real_grant_resolves_direct_and_preserves_admission_and_budget(self):
        before = self.f.gatepath.read_bytes()
        self.authorize()
        bundle, _, _, config = self.f.resolve()
        self.assertEqual(config['llm']['proxy_mode'], 'direct')
        self.assertEqual(bundle['case']['execution_gate'], self.f.output)
        self.assertEqual(config['max_http_calls'], self.f.config['max_http_calls'])
        self.assertEqual(config['max_observed_total_tokens'], self.f.config['max_observed_total_tokens'])
        self.assertEqual(self.f.gatepath.read_bytes(), before)
        grant = read(self.f.root/self.f.output)
        self.assertEqual(grant['requested_generation']['proxy_mode'], 'direct')
        self.assertEqual(grant['transport_authorization']['authorization_status'], 'AUTHORIZED')

    def test_transport_and_explicit_fresh_budget_grants_work_together(self):
        self.authorize(fresh_budget=True)
        config = self.f.resolve()[3]
        self.assertEqual(config['llm']['proxy_mode'], 'direct')
        for key, value in self.f.limits.items():
            self.assertEqual(config[key], value)

    def test_model_endpoint_window_workers_and_retry_changes_remain_rejected(self):
        original = read(self.f.root/self.f.cfgrel)
        mutations = [('llm', 'model', 'invented-other-model'),
                     ('llm', 'base_url', 'https://fixture.invalid/v1'),
                     ('llm', 'timeout_s', 179),
                     ('llm', 'transport_retries', 1),
                     ('pipeline', 'max_chars_per_chunk', original['pipeline']['max_chars_per_chunk'] + 1),
                     ('pipeline', 'extract_workers', original['pipeline']['extract_workers'] + 1)]
        for section, key, value in mutations:
            config = copy.deepcopy(original)
            config[section][key] = value
            write(self.f.root/self.f.cfgrel, config)
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'non-Family'):
                self.authorize()
        write(self.f.root/self.f.cfgrel, original)

    def test_original_config_or_current_approval_byte_drift_is_rejected(self):
        self.authorize()
        for relative in ('configs/generation.json', self.f.evidence):
            path = self.f.root/relative
            before = path.read_bytes()
            path.write_bytes(before + b'\n')
            with self.subTest(path=relative), self.assertRaisesRegex(ValueError, 'Transport authorization'):
                self.f.resolve()
            path.write_bytes(before)

    def test_selected_config_byte_drift_is_rejected(self):
        self.authorize()
        path = self.f.root/self.f.cfgrel
        path.write_bytes(path.read_bytes() + b'\n')
        with self.assertRaisesRegex(ValueError, 'Transport authorization'):
            self.f.resolve()

    def test_transport_mode_source_binding_or_status_tampering_is_rejected(self):
        self.authorize()
        path = self.f.root/self.f.output
        original = read(path)
        for field in ('mode', 'source', 'input', 'status', 'request'):
            grant = copy.deepcopy(original)
            transport = grant['transport_authorization']
            if field == 'mode':
                transport['proxy_mode'] = 'system'
            elif field == 'source':
                transport['source_admission']['sha256'] = '0'*64
            elif field == 'input':
                transport['input_manifest_sha256'] = '0'*64
            elif field == 'status':
                transport['authorization_status'] = 'UNAUTHORIZED'
            else:
                grant['requested_generation']['configuration_sha256'] = '0'*64
            write(path, grant)
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.f.resolve()

    def test_recorded_and_preview_modes_cannot_be_combined(self):
        self.authorize()
        with self.assertRaisesRegex(ValueError, 'cannot be combined'):
            self.f.runner.resolve(self.f.case, 'clean', generation_config=self.f.cfgrel,
                                  authorization=self.f.output, proxy_mode='direct')

    def test_proxy_environment_does_not_silently_authorize_configuration_change(self):
        with patch.dict('os.environ', {'HTTP_PROXY': '', 'HTTPS_PROXY': '', 'NO_PROXY': '*'}):
            with self.assertRaisesRegex(ValueError, 'non-Family'):
                self.f.call(['--approval-evidence', self.f.evidence])


if __name__ == '__main__':
    unittest.main()

