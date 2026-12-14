"""A lab-only supply mode using the same native Agent, Gate and verified wire transport."""
from pathlib import Path
from unittest.mock import patch

from degradation_lab.io import inside, read, sha256
from downstream_eval.integration.skill_use import SkillUseGuard, SkillUseHooks, digest, normalize
from .skill_use import require

MODE = 'controlled-skill-provision-v1'


class ProvisionGuard(SkillUseGuard):
    def emit(self, stage, **extra):
        super().emit(stage, supply_mode=MODE, **extra)

    def instruction(self):
        if self.state != 'INITIAL' or not self.files:
            self.stop('INVALID_CONTROLLED_PROVISION')
        # The file buffers are from the exact admitted stage. Native P1 still validates
        # the real read-only mount and container file hashes before the first request.
        self.context = 'The complete Skill documents below have been supplied for this task.'
        self.index = ''
        self.selected = sorted(self.metadata)
        self.state = 'READING'
        self.emit('controller_provision', files=sorted(self.files))
        for rel, data in sorted(self.files.items()):
            actual = digest(data)
            self.observe(rel, data, actual, actual)
            body = normalize(data.decode('utf-8'))
            # Keep binding and observation IDs in private evidence only.
            self.observations[rel]['frame'] = (
                f'<provided-skill path="{rel}">\n{body}\n</provided-skill>')
        return self.context + '\n\n' + self.finish_read()


async def validate_installation_without_index(agent, environment):
    await super(SkillUseHooks, agent)._build_skills_section(environment)
    agent._skill_use.emit('installation_checked_without_index_exposure')
    return None


def provision_trial(root, output, run_trial):
    """Return a per-Trial hook for a separately signed, frozen supply contract."""
    from downstream_eval.integration import skill_use_agent

    output = Path(output).resolve()
    plan = read(output / 'skill_use_contract.json')
    profile = read(output / 'profile.json')
    module = Path(__file__).resolve()
    require(plan.get('supply_mode') == profile.get('supply_mode') == MODE and
            plan['experiment_id'] == profile['experiment_id'] == output.name and
            plan['inputs'].get(module.relative_to(Path(root).resolve()).as_posix()) == sha256(module),
            'explicit frozen controlled provision contract required')
    for row in plan['trials'].values():
        manifest = read(inside(root, row['manifest_path']))
        require(sorted(manifest['metadata']) == plan['provided_skill_ids'] and
                not manifest.get('dependencies'), 'controlled package set differs')

    async def run(config):
        with patch.object(skill_use_agent, 'SkillUseGuard', ProvisionGuard), \
             patch.object(skill_use_agent.SkillUseTerminus2, '_build_skills_section',
                          validate_installation_without_index):
            return await run_trial(config)

    return run

