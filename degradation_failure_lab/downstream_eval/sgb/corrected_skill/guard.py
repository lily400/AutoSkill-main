"""Verify the actual tool observation and serialized HTTP messages before dispatch."""
import hashlib
import json

from downstream_eval.integration.request_budget import BudgetStop, MeteredTransport

SKILL_ID = 'e06899c5-8a22-534b-824e-521cbd791fd0'
RUNTIME_PATH = '/harbor/skills/' + SKILL_ID + '/SKILL.md'
READ_COMMAND = 'cat ' + RUNTIME_PATH + '\n'
BEGIN, END = '<required-skill-file>\n', '</required-skill-file>'
READ_RESPONSE = {'analysis':'', 'plan':'',
                 'commands':[{'keystrokes':READ_COMMAND, 'duration':0.2}],
                 'task_complete':False}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def normalize(text):
    # Do NOT discard spaces, ANSI, wrapping, or arbitrary terminal content.
    return text.replace('\r\n', '\n').replace('\r', '\n')


class ExposureGuard:
    def __init__(self, body, expected_sha256, *, event, authorize):
        self.event, self.authorize = event, authorize
        self.state, self.requests, self.permit = 'INITIAL', 0, None
        self.body = body
        if digest(body) != expected_sha256:
            self.stop('SKILL_HASH_MISMATCH')
        self.sha256 = expected_sha256
        try:
            self.text = normalize(body.decode('utf-8'))
        except UnicodeDecodeError:
            self.stop('INVALID_SKILL_ENCODING')
        if not self.text.startswith('---\n') or '\n---\n' not in self.text:
            self.stop('INCOMPLETE_FRONTMATTER')
        self.normalized_sha256 = digest(self.text.encode())
        self.frame = BEGIN + self.text + END
        self.wire_content = None

    def stop(self, reason):
        self.state, self.permit = 'HALTED', None
        self.event('exposure-stop', reason=reason)
        raise BudgetStop('CorrectedSkill: ' + reason)

    def before_wire(self, payload):
        if self.state not in ('INITIAL', 'OBSERVED', 'NEXT'):
            self.stop('INVALID_REQUEST_SEQUENCE')
        try:
            self.authorize()
        except BaseException:
            self.stop('AUTHORIZATION_REJECTED')
        messages = payload.get('messages')
        if (not isinstance(messages, list) or not messages or
                any(not isinstance(m, dict) or not isinstance(m.get('content'), str)
                    or m.get('role') not in ('system','user','assistant') for m in messages) or
                payload.get('stream', False) is not False or payload.get('tools')):
            self.stop('UNSUPPORTED_WIRE_FORMAT')
        if self.state != 'INITIAL':
            # Only a previously verified tool result in a user observation counts.
            found = sum(normalize(m['content']).count(self.frame) for m in messages if m['role']=='user')
            if found != 1:
                self.stop('FULL_BODY_ABSENT_FROM_WIRE_CONTEXT')
        else:
            if any(BEGIN in m['content'] for m in messages):
                self.stop('UNVERIFIED_INITIAL_EXPOSURE')
        self.state = 'IN_FLIGHT'
        self.permit = None
        self.event('exposure-request', request_number=self.requests+1,
                   messages=messages, request_sha256=digest(json.dumps(payload,sort_keys=True).encode()),
                   file_sha256=self.sha256, normalized_body_sha256=self.normalized_sha256)

    def after_wire(self, status, payload):
        if self.state != 'IN_FLIGHT' or not 200 <= status < 300:
            self.stop('HTTP_NOT_SUCCESSFUL')
        try:
            choices = payload['choices']
            if len(choices) != 1 or choices[0]['finish_reason'] != 'stop':
                self.stop('INVALID_RESPONSE_CONTRACT')
            message = choices[0]['message']
            if message.get('role') != 'assistant' or message.get('tool_calls'):
                self.stop('INVALID_RESPONSE_CONTRACT')
            content = message['content']
            parsed = json.loads(content)
            if (not isinstance(parsed, dict) or set(parsed) != set(READ_RESPONSE) or
                    not isinstance(parsed['analysis'], str) or not isinstance(parsed['plan'], str) or
                    type(parsed['task_complete']) is not bool or not isinstance(parsed['commands'], list)):
                self.stop('INVALID_RESPONSE_CONTRACT')
            commands = parsed['commands']
            for c in commands:
                if (not isinstance(c, dict) or set(c) != {'keystrokes','duration'} or
                        not isinstance(c['keystrokes'],str) or type(c['duration']) not in (int,float) or
                        not 0 < c['duration'] <= 60):
                    self.stop('INVALID_RESPONSE_CONTRACT')
        except (KeyError, IndexError, TypeError, ValueError):
            self.stop('INVALID_RESPONSE_CONTRACT')
        if self.requests == 0 and parsed != READ_RESPONSE:
            self.stop('FIRST_RESPONSE_NOT_READ_ONLY')
        self.requests += 1
        self.wire_content = content
        self.permit = [(c['keystrokes'], c['duration']) for c in commands]
        self.state = 'READ_READY' if self.requests == 1 else 'ACTION_READY'
        self.event('exposure-response', request_number=self.requests, http_status=status,
                   response=payload, complete_context=self.requests > 1)

    def check_native_response(self, content):
        if content != self.wire_content or self.state not in ('READ_READY','ACTION_READY'):
            self.stop('NATIVE_RESPONSE_DIFFERS_FROM_WIRE')

    def before_tools(self, commands):
        try:
            self.authorize()
        except BaseException:
            self.stop('AUTHORIZATION_REJECTED')
        if self.state not in ('READ_READY','ACTION_READY') or commands != self.permit:
            self.stop('TOOLS_WITHOUT_SUCCESSFUL_EXPOSED_RESPONSE')
        reading = self.state == 'READ_READY'
        self.permit = None
        self.state = 'READING' if reading else 'NEXT'
        self.event('exposure-tools', reading=reading, commands=commands)
        return reading

    def observe_read(self, stdout, return_code, installed_sha256):
        if (self.state != 'READING' or not isinstance(stdout,str) or return_code != 0 or installed_sha256 != self.sha256 or
                normalize(stdout) != self.text or
                digest(normalize(stdout).encode()) != self.normalized_sha256):
            self.stop('TOOL_BODY_INCOMPLETE_OR_CHANGED')
        observation = BEGIN + normalize(stdout) + END
        self.state = 'OBSERVED'
        self.event('exposure-observation', runtime_path=RUNTIME_PATH, observation=observation,
                   file_sha256=self.sha256, normalized_body_sha256=self.normalized_sha256,
                   model_delivery='PENDING_SUCCESSFUL_REQUEST')
        return observation


class GuardedTransport(MeteredTransport):
    """The unchanged meter still reserves before the only allowed HTTP transport."""
    def __init__(self, ledger, arm, trial, lease, *, guard, count_tokens, inner=None):
        super().__init__(ledger, arm, trial, lease, inner=inner)
        self.guard, self.count_tokens = guard, count_tokens

    async def handle_async_request(self, request):
        self.last_number = None
        try:
            payload = json.loads(await request.aread())
            self.guard.before_wire(payload)
            # Recount the WIRE messages, not just the pre-SDK prompt.
            self.input_estimate = self.count_tokens(payload['messages']) + 256
            if type(self.input_estimate) is not int or self.input_estimate < 256:
                self.guard.stop('INVALID_TOKEN_ESTIMATE')
            response = await super().handle_async_request(request)
            if not 200 <= response.status_code < 300:
                self.guard.stop('HTTP_NOT_SUCCESSFUL')
            raw = await response.aread()
            self.guard.after_wire(response.status_code, json.loads(raw))
            return response
        except BaseException as error:
            self.ledger.fail(self.last_number, type(error).__name__)
            if self.guard.state != 'HALTED':
                self.guard.stop('TRANSPORT_OR_BUDGET_REJECTED')
            raise
