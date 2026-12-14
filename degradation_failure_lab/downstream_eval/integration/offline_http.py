"""A scoped, process-local Fake HTTP capability. Never a paid authorization."""
from contextlib import contextmanager
from contextvars import ContextVar
import json
import os
from pathlib import Path
import subprocess
import sys

import httpx
from .request_budget import BudgetStop

BASE_URL = 'http://127.0.0.1:9/skill-use-v1/v1'
ENDPOINT = BASE_URL + '/chat/completions'
_ACTIVE = ContextVar('skill_use_offline_validation', default=None)


def require(value, reason):
    if not value:
        raise BudgetStop('offline_validation: ' + reason)


def controller_network():
    """Inspect the actual process namespace and its actual Docker container."""
    require(sys.platform == 'linux', 'pinned Linux controller required')
    interfaces = set(Path('/sys/class/net').iterdir())
    require({p.name for p in interfaces} == {'lo'}, 'controller has external interface')
    proc = subprocess.run(['docker', 'inspect', os.environ.get('HOSTNAME', '')],
                          capture_output=True, text=True, check=True, timeout=10)
    inspected = json.loads(proc.stdout)[0]
    require(inspected['HostConfig']['NetworkMode'] == 'none' and
            set(inspected['NetworkSettings']['Networks']) == {'none'}, 'controller network is not none')
    require(not any(os.environ.get(k) for k in ('ZHIZENGZENG_API_KEY', 'OPENAI_API_KEY', 'ANTHROPIC_API_KEY')),
            'real provider credential present in offline controller')
    return {'container_id':inspected['Id'], 'network_mode':'none', 'interfaces':['lo']}


class OfflineHTTP:
    """The original meter accepts this only inside its owning validation session."""
    def __init__(self, admission, transport, provider_id):
        from ..sgb.offline_validation import OfflineValidationAdmission
        require(type(admission) is OfflineValidationAdmission, 'offline admission required')
        require(type(transport) is httpx.MockTransport, 'explicit exact MockTransport required')
        require(provider_id == admission.document['provider']['id'], 'Fake Provider identity mismatch')
        self.admission, self.transport = admission, transport
        self.provider_id, self.handler = provider_id, transport.handler
        self.base_url = BASE_URL
        self.network = controller_network()

    def check(self, ledger=None, arm=None, trial=None, lease=None, inner=None):
        require(_ACTIVE.get() is self, 'offline capability is not active')
        require(type(self.transport) is httpx.MockTransport and self.transport.handler is self.handler,
                'Fake Transport replaced')
        require(self.base_url == BASE_URL and self.provider_id == self.admission.document['provider']['id'],
                'Fake endpoint or identity changed')
        actual = self.admission()
        if ledger is not None:
            require(ledger is actual and arm == self.admission.label and trial == self.admission.trial and
                    lease == os.environ.get('P1_BUDGET_LEASE') and inner is self.transport,
                    'transport/ledger/Trial/lease binding mismatch')
        return actual

    def check_client(self, client):
        from .request_budget import MeteredTransport
        from .skill_use import SkillUseTransport
        meter = getattr(client, '_transport', None)
        require(client is not None and not client.trust_env and not client.follow_redirects and
                not client._mounts and type(meter) in (MeteredTransport, SkillUseTransport) and
                meter.offline is self,
                'SDK client must use the admitted meter without proxy/redirect/fallback')
        self.check(meter.ledger, meter.arm, meter.trial, meter.lease, meter.inner)


def current(required=True):
    value = _ACTIVE.get()
    if required:
        require(type(value) is OfflineHTTP, 'missing offline_validation manifest/session')
        value.check()
    return value


@contextmanager
def session(admission, transport, provider_id):
    require(_ACTIVE.get() is None, 'nested offline validation forbidden')
    permit = OfflineHTTP(admission, transport, provider_id)
    token = _ACTIVE.set(permit)
    try:
        permit.check()
        yield permit
    finally:
        _ACTIVE.reset(token)