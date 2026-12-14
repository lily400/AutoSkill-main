"""Shared hooks; testable without importing, instantiating, or running Terminus-2."""
from downstream_eval.integration.skill_install import remote_hashes
from .guard import SKILL_ID, READ_COMMAND


class ExposureHooks:
    async def _capture_controller_reads(self):
        actor = self._p1_actor
        self._p1_actor = 'controller_integrity_check'
        try:
            return await self._capture_reads()
        finally:
            self._p1_actor = actor

    async def _execute_commands(self, commands, session):
        pairs = [(c.keystrokes, c.duration_sec) for c in commands]
        reading = self._exposure.before_tools(pairs)
        if not reading:
            return await super()._execute_commands(commands, session)
        self._event('tool-actions', stage='submitted', actor='model_tool',
                    commands=[{'keystrokes':k,'duration_sec':d} for k,d in pairs])
        # The model requested exactly one cat. Use the same container terminal API
        # without tmux soft wrapping/scrollback. No host file is substituted.
        before = await remote_hashes(self._p1_environment, '/harbor/skills')
        await self._capture_controller_reads()
        if before != self._p1_manifest['files']:
            self._exposure.stop('INSTALLED_BANK_HASH_MISMATCH')
        result = await self._p1_environment.exec(READ_COMMAND.rstrip('\n'), timeout_sec=10)
        reads = await self._capture_reads()
        after = await remote_hashes(self._p1_environment, '/harbor/skills')
        await self._capture_controller_reads()
        if after != before or result.stderr:
            self._exposure.stop('READ_CHANGED_BANK_OR_STDERR')
        observation = self._exposure.observe_read(
            result.stdout, result.return_code, after.get(SKILL_ID+'/SKILL.md'))
        self._p1_tool_events.append({'full_body_visible_ignoring_terminal_whitespace':{SKILL_ID:True}})
        self._event('tool-actions', stage='observed', actor='model_tool',
                    observation=observation, read_events=reads, truncated=False,
                    full_body_visible_ignoring_terminal_whitespace={SKILL_ID:True})
        return False, observation
