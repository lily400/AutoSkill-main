"""Opt-in subclass; the official loop, P1 meter, isolation and observers remain active."""
from pathlib import Path
from unittest.mock import patch
from downstream_eval.sgb.task_adapters.audited.agent import AuditedTerminus2
from downstream_eval.integration import p1_observer
from .contract import require, ORDER
from .live_admission import LiveAdmission
from ..corrected_skill.guard import ExposureGuard, GuardedTransport, SKILL_ID
from ..corrected_skill.hooks import ExposureHooks

ROOT = Path(__file__).resolve().parents[3]


class CorrectedSkillTerminus2(ExposureHooks, AuditedTerminus2):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self._cs_output=Path(self.options.p1_profile).parent
        label=self._p1_manifest['arm']
        require(self.options.p1_mode=='paid' and label in ORDER,'independent paid protocol required')
        self._live_admission=LiveAdmission(ROOT,self._cs_output,label)
        configs=self._live_admission.configs
        expected=configs[label]
        require(self.logs_dir.parent.name==expected['trial_name'],'native Trial identity')
        require(self.options.p1_manifest==expected['agent']['kwargs']['p1_manifest'],'native manifest identity')
        path=Path(self._p1_manifest['staged_root'])/SKILL_ID/'SKILL.md'
        self._exposure=ExposureGuard(path.read_bytes(),self._p1_manifest['files'][SKILL_ID+'/SKILL.md'],
            event=self._event,authorize=self._live_admission)
        bounded=self._llm.call
        async def guarded(*a,**kw):
            try:
                response=await bounded(*a,**kw)
                self._exposure.check_native_response(response.content)
                return response
            except BaseException:
                if self._exposure.state!='HALTED': self._exposure.stop('NATIVE_REQUEST_FAILED')
                raise
        self._llm.call=guarded

    def _readonly_skill_mount(self):
        self._live_admission()
        require(self.skills_dir=='/harbor/skills','readonly Skill discovery path')
        return self._p1_manifest['staged_root']

    def _budget_ledger(self):
        return self._live_admission()

    async def run(self,instruction,environment,context):
        from litellm import token_counter
        def transport(ledger,arm,trial,lease):
            return GuardedTransport(ledger,arm,trial,lease,guard=self._exposure,
                count_tokens=lambda messages:token_counter(model=self.model_name,messages=messages))
        # Trial coordinator is serial. Only this run substitutes the stricter
        # transport class; GuardedTransport still calls the original meter.
        with patch.object(p1_observer,'MeteredTransport',transport):
            return await super().run(instruction,environment,context)
