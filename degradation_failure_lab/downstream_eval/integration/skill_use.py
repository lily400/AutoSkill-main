"""skill-use-v1: controller-owned read barrier and metered wire verification.

No Agent/framework initialization. Application is UNKNOWN until separately reviewed.
"""
import base64
import json
import math
from pathlib import PurePosixPath
import secrets
from xml.etree import ElementTree

import httpx

from .request_budget import BudgetStop, MeteredTransport
from ..sgb.corrected_skill.guard import digest, normalize
from ..sgb.corrected_skill.hooks import ExposureHooks
from .skill_install import remote_hashes

PROTOCOL = 'skill-use-v1'
SELECT = 'skill-use-v1 '
STATUSES = frozenset(('NOT_AVAILABLE', 'INDEX_EXPOSED', 'DISCOVERED', 'NOT_DISCOVERED',
    'DISCOVERED_NOT_READ', 'PARTIAL_READ', 'FULL_READ', 'FULL_DELIVERED', 'APPLIED',
    'APPLIED_PARTIAL', 'NOT_APPLIED', 'INCORRECT', 'UNKNOWN', 'SKIPPED_IRRELEVANT',
    'BLOCKED_CONTEXT_BUDGET', 'UNSCORED'))
CHUNK_BYTES = 4096


def strict_json(text):
    def pairs(items):
        result = {}
        for k, v in items:
            if k in result:
                raise ValueError('Duplicate JSON key')
            result[k] = v
        return result
    def constant(value):
        raise ValueError('Non-finite JSON number: ' + value)
    return json.loads(text, object_pairs_hook=pairs, parse_constant=constant)


def safe_relative(path):
    p = PurePosixPath(path)
    if (not isinstance(path, str) or p.is_absolute() or str(p) != path or
            len(p.parts) < 2 or any(s in ('', '.', '..') for s in p.parts) or
            '\\' in path or '\x00' in path):
        raise ValueError('Unsafe package path')
    return p


def join_chunks(chunks, path, size):
    """Chunks are actual container responses, in order; never fill gaps from disk."""
    data = bytearray()
    if not chunks or (size == 0 and len(chunks) != 1):
        raise ValueError("Missing or duplicated empty-file chunk")
    for chunk in chunks:
        if (set(chunk) != {'path', 'offset', 'total', 'data', 'sha256'} or
                chunk['path'] != path or type(chunk['offset']) is not int or
                type(chunk['total']) is not int or chunk['offset'] != len(data) or
                chunk['total'] != size):
            raise ValueError('Missing, reordered, duplicated or foreign chunk')
        part = base64.b64decode(chunk['data'], validate=True)
        if (not part and size != 0) or digest(part) != chunk['sha256'] or len(data) + len(part) > size:
            raise ValueError('Invalid chunk contents')
        data.extend(part)
    if len(data) != size:
        raise ValueError('Incomplete chunk stream')
    return bytes(data)


class SkillUseGuard:
    def __init__(self, identity, files, metadata, hashes, *, event, authorize, dependencies=None):
        if set(identity) != {'experiment_id', 'trial_id', 'snapshot_id'} or not all(
                isinstance(v, str) and v for v in identity.values()):
            raise BudgetStop('skill-use-v1: invalid identity')
        self.identity, self.event, self.authorize = dict(identity), event, authorize
        self.state, self.request_number, self.permit = 'INITIAL', 0, None
        self.files, self.metadata, self.hashes = dict(files), dict(metadata), dict(hashes)
        self.dependencies = dependencies or {}
        self.observations, self.selected, self.records = {}, [], {}
        self._verified_observation = None
        self.index = None
        self.request_id = self.payload_hash = self.response_id = self.wire_content = None
        self.context = '<skill-use-v1-trial>' + json.dumps(
            dict(protocol_id=PROTOCOL, **self.identity), sort_keys=True) + '</skill-use-v1-trial>'
        if set(files) != set(hashes):
            self.stop('PACKAGE_FILE_SET_MISMATCH')
        try:
            for path, data in files.items():
                p = safe_relative(path)
                if p.parts[0] not in metadata or digest(data) != hashes[path]:
                    self.stop('SKILL_HASH_OR_ID_MISMATCH')
                text = normalize(data.decode('utf-8'))
                if p.name == 'SKILL.md' and (not text.startswith('---\n') or '\n---\n' not in text):
                    self.stop('INCOMPLETE_FRONTMATTER')
            if {str(PurePosixPath(k).parent) for k in files if k.endswith('/SKILL.md')} != set(metadata):
                self.stop('SKILL_METADATA_ID_MISMATCH')
            for sid, refs in self.dependencies.items():
                if sid not in metadata or not isinstance(refs, list) or any(x not in metadata for x in refs):
                    self.stop('UNKNOWN_REFERENCE_DEPENDENCY')
        except (UnicodeError, ValueError, TypeError):
            self.stop('UNSUPPORTED_PACKAGE_OR_ENCODING')
        for sid in metadata:
            self.records[sid] = {'skill_id':sid, 'skill_sha256':hashes[sid+'/SKILL.md'],
                'discovery_status':'UNKNOWN', 'reading_status':'UNKNOWN', 'delivery_status':'UNKNOWN',
                'observation_id':None, 'application_status':'UNKNOWN'}
        self.emit('created')

    def emit(self, stage, **extra):
        self.event('skill-use', protocol_id=PROTOCOL, **self.identity, stage=stage,
            request_id=self.request_id, payload_hash=self.payload_hash, response_id=self.response_id,
            implementation_status='ALLOWED' if self.state == 'ACTION_READY' else 'BLOCKED',
            skills=[dict(r) for r in self.records.values()], code_sha256=None,
            junit_result='UNSCORED', bank_status='NOT_AVAILABLE' if not self.metadata else 'AVAILABLE', **extra)

    def stop(self, reason):
        self.state, self.permit = 'HALTED', None
        if reason == 'BLOCKED_CONTEXT_BUDGET':
            for row in self.records.values():row['delivery_status'] = reason
        self.emit('blocked', reason=reason)
        raise BudgetStop(PROTOCOL + ': ' + reason)

    def admitted(self):
        try:
            self.authorize()
        except BaseException:
            self.stop('AUTHORIZATION_OR_TRIAL_REJECTED')

    def instruction(self):
        if not self.metadata:
            return self.context + '''
There are no available Skills for this trial. Do not attempt to select or read
any Skills. Solve the task directly using the task instructions.
Use the normal JSON response fields analysis, plan, commands, task_complete.
'''
        example = SELECT + json.dumps({
            'trial_id': self.identity['trial_id'],
            'select': {min(self.metadata): 'task relevance reason'},
            'skip_remaining': None,
        })
        return self.context + f'''
Skill-use-v1 is enforced by the controller. Use the normal JSON response fields
analysis, plan, commands, task_complete. When skills exist your FIRST response
must contain exactly ONE command, duration 0.2, task_complete false.
Every key in select must be the exact canonical UUID from the <skill_id> field
of its <skill> entry. Use the display name and description to judge relevance.
Choose only relevant UUIDs and give a task-specific reason for each.
This example illustrates the command format using one entry from this index:
{example}
End the command with a newline. Use skip_remaining with a nonempty reason to
explicitly reject ALL remaining skills, or null to leave their relevance UNKNOWN.
An empty selection requires a nonempty skip_remaining reason. No shell commands,
code or other actions may accompany this selection/read request. The controller
reads the selected packages and their frozen dependencies in the container.
WAIT for the next request containing the verified complete observations before
implementing. Do not replace observations with summaries or issue additional
Skill reads through terminal commands. The selected knowledge set is fixed for
this trial. An empty SkillBank permits normal NoSkill solving immediately.
'''

    def set_index(self, xml):
        if self.state != 'INITIAL' or self.index is not None:
            self.stop('INDEX_SEQUENCE')
        try:
            root = ElementTree.fromstring(xml) if xml else None
            observed = {}
            for entry in root if root is not None else ():
                path = PurePosixPath(entry.findtext('location', ''))
                sid = path.parent.name
                if str(path) != '/harbor/skills/'+sid+'/SKILL.md' or sid in observed:
                    raise ValueError('Index path/duplicates')
                if entry.find('skill_id') is not None:
                    raise ValueError('Unexpected Skill ID field in native index')
                observed[sid] = {k:entry.findtext(k) for k in ('name','description')}
                skill_id = ElementTree.Element('skill_id')
                skill_id.text = sid
                entry.insert(0, skill_id)
            if observed != self.metadata:
                raise ValueError('Index metadata differs')
        except (ValueError, ElementTree.ParseError):
            self.stop('INDEX_MISMATCH')
        if root is not None:
            ElementTree.indent(root, space='  ')
            xml = ElementTree.tostring(root, encoding='unicode')
        self.index = xml
        self.emit('index_built')  # not INDEX_EXPOSED until a successful wire response
        return self.index

    def format_request(self, payload):
        return payload

    def adapt_response(self, status, raw):
        return raw

    def before_wire(self, payload, raw):
        self.admitted()
        if self.state not in ('INITIAL', 'OBSERVED', 'NEXT') or self.index is None:
            self.stop('INVALID_REQUEST_SEQUENCE')
        messages = payload.get('messages')
        if (not isinstance(messages, list) or not messages or
                any(not isinstance(m, dict) or not isinstance(m.get('content'), str) or
                    m.get('role') not in ('system','user','assistant','tool') for m in messages) or
                payload.get('stream', False) is not False or payload.get('tools')):
            self.stop('UNSUPPORTED_WIRE_FORMAT')
        received = [normalize(m['content']) for m in messages if m['role'] in ('user','tool')]
        if sum(s.count(self.context) for s in received) != 1:
            self.stop('TRIAL_CONTEXT_MISMATCH')
        if self.state == 'INITIAL':
            if self.index and sum(s.count(normalize(self.index)) for s in received) != 1:
                self.stop('INDEX_NOT_DELIVERED')
            if any('<skill-use-v1-observation ' in s for s in received):
                self.stop('UNVERIFIED_OBSERVATION')
        else:
            for rel, observation in self.observations.items():
                if sum(s.count(observation['frame']) for s in received) != 1:
                    self.records[PurePosixPath(rel).parts[0]]['delivery_status'] = 'UNKNOWN'
                    self.stop('FULL_BODY_ABSENT_FROM_WIRE_CONTEXT')
            required = {p for p in self.files if PurePosixPath(p).parts[0] in self.selected}
            if set(self.observations) != required:
                self.stop('MISSING_PACKAGE_OBSERVATION')
        self.pending_phase = self.state
        self.request_number += 1
        self.request_id = self.identity['trial_id'] + '/request/' + str(self.request_number)
        self.payload_hash, self.response_id = digest(raw), None
        self.state, self.permit = 'IN_FLIGHT', None
        self.emit('wire_checked', messages=messages, delivery_pending=True)

    def _selection(self, commands, complete):
        if len(commands) != 1 or complete or commands[0]['duration'] != 0.2:
            self.stop('SELECTION_MUST_BE_READ_ONLY')
        command = commands[0]['keystrokes']
        if not command.startswith(SELECT) or not command.endswith('\n'):
            self.stop('SELECTION_MUST_BE_READ_ONLY')
        try:
            decision = strict_json(command[len(SELECT):-1])
            if (set(decision) != {'trial_id','select','skip_remaining'} or
                    decision['trial_id'] != self.identity['trial_id'] or not isinstance(decision['select'], dict)):
                raise ValueError('Selection identity/schema')
            chosen, skipped = decision['select'], decision['skip_remaining']
            if any(k not in self.metadata or not isinstance(v,str) or not v.strip() for k,v in chosen.items()):
                raise ValueError('Unknown Skill/reason')
            if skipped is not None and (not isinstance(skipped,str) or not skipped.strip()):
                raise ValueError('Skip reason')
            if not chosen and not skipped:
                raise ValueError('No explicit relevance decision')
        except (ValueError, TypeError, KeyError):
            self.stop('INVALID_SELECTION_OR_SKILL_ID')
        selected = set(chosen)
        todo = list(chosen)
        while todo:
            for ref in self.dependencies.get(todo.pop(), []):
                if ref not in selected:
                    selected.add(ref); todo.append(ref)
        self.selected = sorted(selected)
        for sid,r in self.records.items():
            if sid in selected:
                r.update(discovery_status='DISCOVERED', reading_status='DISCOVERED_NOT_READ',
                    selection_reason=chosen.get(sid,'Frozen dependency of selected Skill'))
            elif skipped:
                r.update(discovery_status='SKIPPED_IRRELEVANT', selection_reason=skipped)
        self.emit('selection', selection=decision, selected_with_dependencies=self.selected)

    def after_wire(self, status, raw):
        if self.state != 'IN_FLIGHT' or not 200 <= status < 300:
            self.stop('HTTP_NOT_SUCCESSFUL')
        try:
            payload = strict_json(raw)
            choices = payload['choices']
            if len(choices) == 1 and choices[0].get('finish_reason') == 'length':
                self.stop('RESPONSE_LENGTH_TRUNCATED')
            if len(choices) != 1 or choices[0]['finish_reason'] != 'stop':
                raise ValueError('Incomplete response')
            message = choices[0]['message']
            if message.get('role') != 'assistant' or message.get('tool_calls'):
                raise ValueError('Unexpected response type')
            content = message['content']; parsed = strict_json(content)
            if (not ({'analysis','plan','commands'} <= set(parsed) <= {'analysis','plan','commands','task_complete'}) or
                    any(not isinstance(parsed[k], str) for k in ('analysis','plan')) or
                    type(parsed.get('task_complete', False)) is not bool or not isinstance(parsed['commands'],list)):
                raise ValueError('Response schema')
            commands = parsed['commands']
            for cmd in commands:
                if (set(cmd) != {'keystrokes','duration'} or not isinstance(cmd['keystrokes'], str) or
                        type(cmd['duration']) not in (int,float) or not math.isfinite(cmd['duration']) or
                        not 0 < cmd['duration'] <= 60):
                    raise ValueError('Command schema')
        except (ValueError, KeyError, TypeError, IndexError):
            self.stop('INVALID_RESPONSE_CONTRACT')
        self.response_id = self.request_id + '/response/' + digest(raw)[:16]
        if self.pending_phase == 'INITIAL':
            for row in self.records.values():row['discovery_status'] = 'INDEX_EXPOSED'
            self.emit('index_exposed', http_status=status)
        if self.pending_phase == 'INITIAL' and self.metadata:
            self._selection(commands, parsed.get('task_complete', False))
            self.state = 'READ_READY' if self.selected else 'SKIP_READY'
        else:
            if any(cmd['keystrokes'].startswith(SELECT) for cmd in commands):
                self.stop('KNOWLEDGE_SET_ALREADY_FROZEN')
            self.state = 'ACTION_READY'
            for sid in self.selected:self.records[sid]['delivery_status'] = 'FULL_DELIVERED'
        self.permit = [(cmd['keystrokes'],cmd['duration']) for cmd in commands]
        self.wire_content = content
        self.emit('response_accepted', http_status=status, response=payload)

    def check_native_response(self, content):
        if content != self.wire_content or self.state not in ('READ_READY','SKIP_READY','ACTION_READY'):
            self.stop('NATIVE_RESPONSE_DIFFERS_FROM_WIRE')

    def before_tools(self, commands):
        self.admitted()
        if self.state not in ('READ_READY','SKIP_READY','ACTION_READY') or commands != self.permit:
            self.stop('TOOLS_WITHOUT_SUCCESSFUL_EXPOSED_RESPONSE')
        operation = {'READ_READY':'read','SKIP_READY':'skip','ACTION_READY':'implement'}[self.state]
        self.permit = None
        self.state = 'READING' if operation == 'read' else 'NEXT'
        self.emit('tools_admitted', operation=operation, commands=commands)
        return operation

    def observe(self, rel, data, before_hash, after_hash):
        self.admitted()
        if (self.state != 'READING' or rel not in self.files or rel in self.observations or
                PurePosixPath(rel).parts[0] not in self.selected):
            self.stop('UNEXPECTED_OR_DUPLICATE_READ')
        sid = PurePosixPath(rel).parts[0]
        self.records[sid]['reading_status'] = 'PARTIAL_READ'
        try:
            text, expected = normalize(data.decode('utf-8')), normalize(self.files[rel].decode('utf-8'))
        except (UnicodeError, AttributeError):
            self.stop('INVALID_READ_ENCODING')
        if before_hash != self.hashes[rel] or after_hash != before_hash or text != expected:
            self.stop('TOOL_BODY_INCOMPLETE_OR_CHANGED')
        oid = secrets.token_hex(16)
        binding = dict(self.identity, protocol_id=PROTOCOL, observation_id=oid, skill_id=sid,
            path='/harbor/skills/'+rel, byte_sha256=self.hashes[rel],
            normalized_body_sha256=digest(text.encode('utf-8')))
        frame = '<skill-use-v1-observation '+oid+'>\n'+json.dumps(binding,sort_keys=True)+'\n'+text+'\n</skill-use-v1-observation '+oid+'>'
        self.observations[rel] = dict(binding, frame=frame)
        if rel == sid+'/SKILL.md':self.records[sid]['observation_id'] = oid
        self.emit('file_read', observation=binding, before_sha256=before_hash, after_sha256=after_hash,
                  stdout_sha256=digest(data), full_stdout=text)
        return frame

    def finish_read(self):
        required = {p for p in self.files if PurePosixPath(p).parts[0] in self.selected}
        if self.state != 'READING' or set(self.observations) != required:
            self.stop('INCOMPLETE_SELECTED_PACKAGES')
        for sid in self.selected:self.records[sid]['reading_status'] = 'FULL_READ'
        self.state = 'OBSERVED'
        self.emit('read_complete', observation_ids=[x['observation_id'] for x in self.observations.values()])
        self._verified_observation = '\n'.join(self.observations[p]['frame'] for p in sorted(required))
        return self._verified_observation

    def outcome(self, code_bytes=None, junit_result=None, annotations=()):
        """Controller-side audit export; scoring alone never upgrades application."""
        code_hash = digest(code_bytes) if code_bytes is not None else None
        records = {k:dict(v) for k,v in self.records.items()}
        reviews = []
        for review in annotations:
            if (review.get('skill_id') not in self.records or review.get('status') not in
                    ('APPLIED','APPLIED_PARTIAL','NOT_APPLIED','INCORRECT','UNKNOWN') or
                    not review.get('reviewer') or not review.get('source_evidence') or
                    not review.get('code_location') or code_hash is None or review.get('code_sha256') != code_hash):
                raise ValueError('Unbound human application review')
            reviews.append(dict(review))
            records[review['skill_id']]['application_status'] = review['status']
        result = dict(protocol_id=PROTOCOL, **self.identity, skills=list(records.values()),
            code_sha256=code_hash, junit_result=junit_result if junit_result is not None else 'UNSCORED',
            application_status='UNKNOWN', application_annotations=reviews,
            bank_status='NOT_AVAILABLE' if not self.metadata else 'AVAILABLE')
        self.event('skill-use-outcome', **result)
        return result


class SkillUseTransport(MeteredTransport):
    """Actual HTTP bytes are checked, then the unchanged durable meter dispatches."""
    def __init__(self, ledger, arm, trial, lease, *, guard, count_tokens, inner=None, offline=None):
        super().__init__(ledger,arm,trial,lease,inner=inner,offline=offline)
        self.guard,self.count_tokens = guard,count_tokens

    async def handle_async_request(self, request):
        self.start_request(self.trial+'/request/'+str(self.guard.request_number+1))
        stage = 'wire_precheck'
        try:
            if self.trial != self.guard.identity['trial_id']:
                self.guard.stop('TRIAL_TRANSPORT_MISMATCH')
            raw = await request.aread(); payload = strict_json(raw)
            formatted = self.guard.format_request(payload)
            if formatted is not payload:
                payload = formatted
                raw = json.dumps(payload,ensure_ascii=False,separators=(',',':')).encode('utf-8')
                headers = request.headers.copy()
                headers.pop('content-length',None)
                headers.pop('transfer-encoding',None)
                request = httpx.Request(request.method,request.url,headers=headers,content=raw,
                                        extensions=request.extensions)
            self.guard.emit('wire_received', candidate_request_id=self.request_id,
                wire_sha256=digest(raw), request_url=str(request.url), raw_request=raw.decode('utf-8'))
            self.guard.before_wire(payload,raw)
            budget_messages = payload['messages']
            if 'response_format' in payload:
                budget_messages = [*budget_messages, {'role':'system',
                    'content':json.dumps(payload['response_format'],ensure_ascii=False,separators=(',',':'))}]
            estimate = self.count_tokens(budget_messages)
            if type(estimate) is not int or estimate < 0:
                self.guard.stop('INVALID_TOKEN_ESTIMATE')
            self.input_estimate = estimate + 256
            # Inspect only; the existing reserve() remains the authoritative debit.
            with self.ledger.transaction() as db:
                policy = self.ledger.policy(db)
                used = db.execute('SELECT coalesce(sum(input_estimate),0) FROM attempts WHERE arm=?',(self.arm,)).fetchone()[0]
            budget = policy['budget']
            if (self.input_estimate > budget['max_input_tokens_per_request'] or
                    used+self.input_estimate > budget['max_input_tokens_total']):
                for row in self.guard.records.values():row['delivery_status'] = 'BLOCKED_CONTEXT_BUDGET'
                self.guard.stop('BLOCKED_CONTEXT_BUDGET')
            stage = 'metered_admission'
            response = await super().handle_async_request(request)
            stage = 'response_body'
            response_bytes = await response.aread()
            self.last_successful_io_stage = 'receive_response_body'
            stage = 'response_guard'
            self.guard.emit('wire_response_received', http_status=response.status_code,
                wire_sha256=digest(response_bytes), raw_response=response_bytes.decode('utf-8'))
            native_bytes = self.guard.adapt_response(response.status_code,response_bytes)
            self.guard.after_wire(response.status_code,native_bytes)
            if native_bytes is response_bytes:
                return response
            headers = response.headers.copy()
            for field in ('content-length','content-encoding','transfer-encoding'):
                headers.pop(field,None)
            return httpx.Response(response.status_code,headers=headers,content=native_bytes,
                                  request=request,extensions=response.extensions)
        except BaseException as error:
            self.record_failure(stage, error)
            # An HTTP 200 response that hit max_completion_tokens (finish_reason == 'length')
            # has a known wire outcome: record its real token usage and terminate only the
            # current Trial without halting the batch ledger for subsequent arms.
            if (stage == 'response_guard' and isinstance(error, BudgetStop) and
                    'RESPONSE_LENGTH_TRUNCATED' in str(error) and
                    self.observed_http_status is not None and 200 <= self.observed_http_status < 300):
                usage = None
                try:
                    raw_usage = strict_json(response_bytes).get('usage')
                    if isinstance(raw_usage, dict):
                        from types import SimpleNamespace
                        details = raw_usage.get('prompt_tokens_details') or {}
                        usage = SimpleNamespace(
                            prompt_tokens=raw_usage.get('prompt_tokens'),
                            cache_tokens=details.get('cached_tokens', 0) if isinstance(details, dict) else 0,
                            completion_tokens=raw_usage.get('completion_tokens'),
                        )
                except (ValueError, TypeError, KeyError, AttributeError):
                    usage = None
                if self.last_number is not None:
                    self.ledger.response(self.last_number, usage)
                raise
            # Known pre-send single-Trial context overflow (ZERO HTTP reservation made, ledger is clean):
            # terminate only this Trial as budget_exhausted without halting subsequent independent Trials!
            if (stage == 'wire_precheck' and self.last_number is None and
                    isinstance(error, BudgetStop) and 'BLOCKED_CONTEXT_BUDGET' in str(error)):
                raise
            # Known single-Trial request/token cap hit BEFORE reserving a new attempt (ledger clean):
            # isolate to this Trial so subsequent independent Trials can proceed, while preserving hard cap!
            if (stage == 'metered_admission' and self.last_number is None and isinstance(error, BudgetStop)):
                err_msg = str(error)
                if 'Arm HTTP limit ' in err_msg or 'Persistent input Token budget reached' in err_msg:
                    if self.guard.state != 'HALTED':
                        self.guard.state = 'HALTED'
                        self.guard.emit('stopped', reason='TRIAL_BUDGET_EXHAUSTED', detail=err_msg)
                    raise
                if 'Global HTTP limit ' in err_msg:
                    self.ledger.fail(None, 'GlobalBudgetExhausted')
                    if self.guard.state != 'HALTED':
                        self.guard.state = 'HALTED'
                        self.guard.emit('stopped', reason='GLOBAL_BUDGET_EXHAUSTED', detail=err_msg)
                    raise
            self.ledger.fail(self.last_number,type(error).__name__)
            if self.guard.state != 'HALTED':self.guard.stop('TRANSPORT_OR_BUDGET_REJECTED')
            raise


class SkillUseHooks(ExposureHooks):
    """Native hook override only; retain the original Agent loop and other hooks."""
    def _limit_output_length(self, output, max_bytes=10000):
        guard = getattr(self, '_skill_use', None)
        # Only the exact observation produced by the verified read may exceed the terminal cap.
        if guard is not None and guard.state == 'OBSERVED' and output is guard._verified_observation:
            max_bytes = len(output.encode('utf-8'))
        return super()._limit_output_length(output, max_bytes)

    async def _build_skills_section(self, environment):
        xml = await super()._build_skills_section(environment)
        index = self._skill_use.set_index(xml or '')
        if xml:
            (self._p1_logs / 'p1-skill-index.xml').write_text(index, encoding='utf-8')
            return index
        return xml

    async def _execute_commands(self, commands, session):
        import shlex
        guard = self._skill_use
        pairs = [(c.keystrokes,c.duration_sec) for c in commands]
        operation = guard.before_tools(pairs)
        if operation == 'implement':
            # Skip the fixed-ID historical ExposureHooks implementation, while
            # retaining the P1/native tool observer directly below this mixin.
            return await super(ExposureHooks,self)._execute_commands(commands,session)
        self._event('tool-actions',actor='model_tool',stage='submitted',
                    commands=[{'keystrokes':k,'duration_sec':d} for k,d in pairs])
        if operation == 'skip':
            observation = 'skill-use-v1: explicit SKIPPED_IRRELEVANT; solve without Skill body claims.'
            self._event('tool-actions',actor='model_tool',stage='observed',observation=observation,read_events=[])
            return False, observation
        try:
            before = await remote_hashes(self._p1_environment,'/harbor/skills')
            await self._capture_controller_reads()
            if before != self._p1_manifest['files']:
                guard.stop('INSTALLED_BANK_HASH_MISMATCH')
            selected = sorted(p for p in guard.files if PurePosixPath(p).parts[0] in guard.selected)
            for rel in selected:
                chunks=[]
                for offset in range(0,max(1,len(guard.files[rel])),CHUNK_BYTES):
                    # The typed selection is NOT executed as shell. This fixed
                    # controller-generated reader is the only read-stage action.
                    script = '''import base64,hashlib,json,pathlib
p=pathlib.Path(%r)
if p.is_symlink(): raise RuntimeError('Skill symlink')
with p.open('rb') as f:
    f.seek(%d)
    b=f.read(%d)
print(json.dumps({'path':%r,'offset':%d,'total':p.stat().st_size,'data':base64.b64encode(b).decode('ascii'),'sha256':hashlib.sha256(b).hexdigest()}))
''' % ('/harbor/skills/'+rel,offset,CHUNK_BYTES,rel,offset)
                    result=await self._p1_environment.exec('python3 -B -c '+shlex.quote(script),timeout_sec=10)
                    guard.emit('read_chunk', path='/harbor/skills/'+rel, offset=offset,
                               stdout=result.stdout, stderr=result.stderr, return_code=result.return_code)
                    if result.return_code or result.stderr:
                        guard.stop('READ_EXIT_OR_STDERR')
                    chunks.append(strict_json(result.stdout))
                actual=join_chunks(chunks,rel,len(guard.files[rel]))
                after=await remote_hashes(self._p1_environment,'/harbor/skills')
                await self._capture_controller_reads()
                if after != before:guard.stop('READ_CHANGED_BANK')
                guard.observe(rel,actual,before.get(rel),after.get(rel))
            reads=await self._capture_reads()
            observation=guard.finish_read()
            self._p1_tool_events.append({'full_body_visible_ignoring_terminal_whitespace':dict.fromkeys(guard.selected,True)})
            self._event('tool-actions',actor='model_tool',stage='observed',observation=observation,
                        read_events=reads,truncated=False,protocol_id=PROTOCOL)
            return False,observation
        except BaseException:
            if guard.state != 'HALTED':guard.stop('READ_FAILED')
            raise

def bind_score(guard, candidate, score_directory, score, annotations=()):
    """Attach existing Oracle artifacts after the Agent stops; never run a scorer."""
    from pathlib import Path
    # Parse artifacts only; importing the Linux scorer would initialize platform dependencies.
    data=Path(candidate).read_bytes() if candidate is not None else None
    result='UNSCORED'
    if score.get('infra_ok') is True and score.get('status')!='UNSCORED':
        paths=list(Path(score_directory).rglob('junit.xml'))
        if data is None or score.get('candidate_sha256')!=digest(data) or len(paths)!=1:
            raise ValueError('Unbound candidate or ambiguous/missing JUnit')
        parsed=dict(tests=0,passed=0,failed=0,errors=0,skipped=0)
        for case in ElementTree.parse(paths[0]).iter('testcase'):
            parsed['tests']+=1
            kind=next((k for k in ('failure','error','skipped') if case.find(k) is not None),None)
            parsed[{'failure':'failed','error':'errors','skipped':'skipped'}.get(kind,'passed')]+=1
        if parsed!=score.get('task_result') or not parsed['tests']:
            raise ValueError('JUnit differs from original Oracle result')
        result={'status':'SCORED','task_result':parsed,'path':str(paths[0]),
                'sha256':digest(paths[0].read_bytes()),'candidate_sha256':digest(data)}
    return guard.outcome(data,result,annotations)
