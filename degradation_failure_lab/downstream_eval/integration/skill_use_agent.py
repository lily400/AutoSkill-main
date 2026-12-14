"""Opt-in native adapter; construction requires exact admission, never grants it."""
from pathlib import Path
from typing import Literal
from .terminus_compat import CompatibleTerminus2Options
from .offline_http import current
from unittest.mock import patch

from ..sgb.task_adapters.audited.agent import AuditedTerminus2
from . import p1_observer
from .skill_use import SkillUseGuard, SkillUseHooks, SkillUseTransport
from ..sgb.skill_use import SkillUseAdmission, require

ROOT = Path(__file__).resolve().parents[2]


class SkillUseOptions(CompatibleTerminus2Options):
    p1_mode: Literal['probe', 'paid', 'offline_validation'] | None = None


class SkillUseTerminus2(SkillUseHooks, AuditedTerminus2):
    options_model = SkillUseOptions
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        if self.options.p1_mode == 'offline_validation':
            self._offline_http = current()
            self._skill_admission = self._offline_http.admission
            require(self._skill_admission.root == ROOT, 'offline project root binding')
            self._skill_admission.bind_agent(self)
        else:
            require(current(required=False) is None, 'offline capability cannot enter paid execution')
            require(self.options.p1_mode=='paid','native execution requires exact admission')
            self._skill_admission=SkillUseAdmission(ROOT,self.options.p1_profile,self.options.p1_manifest,
                                                   self.logs_dir.parent.name)
        require(self.skills_dir=='/harbor/skills','fixed readonly Skill root')
        manifest=self._p1_manifest
        stage=Path(manifest['staged_root'])
        self._skill_use=SkillUseGuard(
            {'experiment_id':self._p1['experiment_id'],'trial_id':self.logs_dir.parent.name,
             'snapshot_id':manifest['snapshot_id']},
            {p:(stage/p).read_bytes() for p in manifest['files']},manifest['metadata'],manifest['files'],
            dependencies=manifest.get('dependencies',{}),event=self._event,authorize=self._skill_admission)
        bounded=self._llm.call
        async def guarded(*a,**kw):
            try:
                response=await bounded(*a,**kw)
                self._skill_use.check_native_response(response.content)
                return response
            except BaseException as error:
                if self._skill_use.state!='HALTED':
                    reason='BLOCKED_CONTEXT_BUDGET' if str(error)=='P1 request/input token budget exhausted' else 'NATIVE_REQUEST_FAILED'
                    self._skill_use.stop(reason)
                raise
        self._llm.call=guarded

    def _readonly_skill_mount(self):
        self._skill_admission()
        return self._p1_manifest['staged_root']

    def _budget_ledger(self):
        return self._skill_admission()

    async def run(self,instruction,environment,context):
        from litellm import token_counter
        def transport(ledger,arm,trial,lease):
            offline = self._offline_http if self.options.p1_mode == 'offline_validation' else None
            return SkillUseTransport(ledger,arm,trial,lease,guard=self._skill_use,
                count_tokens=lambda messages:token_counter(model=self.model_name,messages=messages),
                inner=offline.transport if offline is not None else None, offline=offline)
        # The existing serial coordinator and persistent lease remain mandatory.
        with patch.object(p1_observer,'MeteredTransport',transport):
            try:
                return await super().run(instruction+'\n'+self._skill_use.instruction(),environment,context)
            finally:
                self._skill_use.outcome()  # UNSCORED until the independent scorer binds a candidate.
