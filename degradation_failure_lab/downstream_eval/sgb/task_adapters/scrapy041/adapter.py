"""Task-041 binding to existing SGB runner, budgets, observer and Harbor export."""
import asyncio
import os
from pathlib import Path

from degradation_lab.io import read, sha256, write
from downstream_eval.sgb import runner
from .scoring import TASK, LAB, score, verify_assets


def execution_config(output, generator_run_id, conditions):
    output = Path(output)
    return runner.ExecutionConfig(
        task_id='scrapy-task-041', task_path=TASK, experiment_id=output.name,
        generator_run_id=generator_run_id,
        budget_scope='/'.join(('scrapy-task-041',generator_run_id,output.name)),
        agent_import_path='downstream_eval.sgb.task_adapters.scrapy041.agent:Scrapy041Terminus2',
        trial_prefix='s41-', conditions=conditions,
        skill_conditions=tuple(v for v in ('CleanSkill',) if v in conditions.values()),
        unscorable_categories=('environment_error','submission_missing','submission_ambiguous',
                              'submission_origin_unknown','candidate_timeout','scorer_timeout',
                              'candidate_protocol_error','scorer_protocol_error','scorer_integrity_error',
                              'submission_hash_mismatch','invalid_submission'))


def trial_config(output, label, mode, config):
    raw = runner.trial_config(output, label, mode, config)
    raw['extra_instruction_paths'] = [str(TASK / 'runtime-note.md')]
    from downstream_eval.sgb.protocol import apply
    return apply(LAB, Path(output), raw)


def configure(output, label, mode, config):
    from harbor.models.trial.config import TrialConfig
    return TrialConfig.model_validate(trial_config(output,label,mode,config))


class SubmissionFailure(ValueError):
    pass


async def export_submission(environment, destination):
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    path = destination / 'agent_output.py'
    check = await environment.exec(
        "python -B -c \"from pathlib import Path; import hashlib; "
        "p=Path('/workspace/agent_output.py'); "
        "import sys; sys.exit(3) if not p.exists() else None; "
        "sys.exit(4) if not p.is_file() or p.is_symlink() else None; "
        "print(hashlib.sha256(p.read_bytes()).hexdigest())\"",
        timeout_sec=10)
    if check.return_code in (3, 4):
        raise SubmissionFailure('submission_missing' if check.return_code == 3 else 'invalid_submission')
    if check.return_code:
        raise RuntimeError('Submission export command failed')
    observed = check.stdout.strip()
    await environment.download_file(source_path='/workspace/agent_output.py', target_path=path)
    found, failure = runner.collect_submission(destination, 'agent_output.py')
    if failure or found != path or path.is_symlink() or sha256(path) != observed:
        raise ValueError('Export hash or identity mismatch')
    write(destination / 'receipt.json', {'method':'Harbor Environment.download_file',
          'source':'/workspace/agent_output.py', 'destination':str(path), 'sha256':observed,
          'scope':'controller-observed export; no candidate-supplied score'})
    return path, observed


async def native_trial(config, fixture=None, probe_hook=None):
    # Harbor stops its environment before returning Trial.run(). Export while it is live.
    from contextlib import ExitStack
    from unittest.mock import patch
    from harbor.trial.trial import Trial
    from downstream_eval.sgb.scrapy024 import native_trial as run_native
    original = Trial._run_agent_phase
    async def phase(self, *args, **kwargs):
        # Agent failure can skip the trusted export below.
        self._scrapy041_export = (None, 'submission_origin_unknown')
        armed = bool(fixture and probe_hook)
        if armed:
            async def inside_probe():
                await probe_hook(self)
            self.agent._p1_probe_hook = inside_probe
        try:
            result = await original(self, *args, **kwargs)
        finally:
            if armed:
                del self.agent._p1_probe_hook
        if fixture:
            await self.agent_environment.upload_file(source_path=fixture, target_path='/workspace/agent_output.py')
        try:
            self._scrapy041_export = await export_submission(
                self.agent_environment, self.paths.trial_dir / 'submission-export')
        except SubmissionFailure as error:
            self._scrapy041_export = (None, str(error))
        return result
    with ExitStack() as stack:
        stack.enter_context(patch.object(Trial, '_run_agent_phase', phase))
        if fixture:
            for name in ('litellm.acompletion', 'litellm.aresponses'):
                stack.enter_context(patch(name, side_effect=AssertionError('Zero-model probe forbids requests')))
        return await run_native(config)


def grade_export(trial, output):
    path, digest = trial._scrapy041_export
    if path is None:
        return {'task_success':False, 'infra_ok':True, 'failure_category':digest,
                'task_result':{'tests':0, 'passed':0, 'failed':0, 'errors':0, 'skipped':0}}
    if sha256(path) != digest:
        raise ValueError('Export changed after container stop')
    return score(path, Path(output) / 'score', expected_sha256=digest)


def paid_batch(output):
    # This entry is not used by zero-model acceptance.
    if os.environ.get('SCRAPY041_ALLOW_PAID') != '1':
        raise RuntimeError('Scrapy041 paid execution is not enabled')
    verify_assets()
    output = Path(output); profile = read(output / 'profile.json')
    if read(output / 'readiness.json')['status'] != 'PASS':
        raise RuntimeError('This frozen experiment has not passed preparation')
    config = execution_config(output, profile['generator_run_id'], profile['conditions'])
    from downstream_eval.sgb.scrapy024 import body_exposure
    return runner.execute_batch(LAB, output, config, run_trial=native_trial, grade=grade_export,
        exposure=body_exposure, task_success=lambda result:result['task_success'],
        configure_trial=configure)
