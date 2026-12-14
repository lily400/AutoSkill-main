"""Isolated one-call Expand comparison on frozen source-only windows."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import re
import time
from types import SimpleNamespace

from . import rule_ir

METHODS = ('A', 'B', 'C')
CONDITIONS = ('Clean', 'Degraded')
SCHEMA = 'rule-retention-expand-v1'
URL = 'https://api.deepseek.com/v1/chat/completions'
FAKE_URL = 'http://127.0.0.1:9/rule-retention/v1/chat/completions'
MODEL = 'deepseek-flash'
INPUT_LIMIT = 32768
COMPLETION_LIMIT = 4096
TIMEOUT_SECONDS = 180
BOUNDARY = """
Retention requirement (supersedes de-identification for source-defined business identifiers):
Within the SAME planned asset, retain each visible actionable fact as one relationship:
its source entity, attribute, exact value/status/units, polarity, applicable condition,
exception and scope. Keep co-dependent fields together. Preserve supported constants,
enum values, and entity labels verbatim. Do not extend the applicability or infer an alias.
Keep the ordinary workflow, and preserve required concrete rules within that scope.
Use only the supplied source excerpt as evidence. Indicate uncertainty or abstain where
evidence is insufficient, including an unresolved condition. Never invent a value.
"""
NATURAL = """
Use the original skill JSON schema. Express the retained rules in the natural-language
skill prompt, workflow and constraints. Attach short source phrase citations where useful.
"""
STRUCTURED = """
Return {"skill": <same skill object or null>, "rules": [<record>, ...]}.
Keep the ordinary workflow in skill. Put concrete case rules in rules.
Each record has {"fields": {<field>: <slot>, ...}, "quotes": [<exact source passage>, ...]}.
Fields: entity, attribute, value, polarity, condition, exception, scope.
A stated slot is {"state":"STATED","value":<exact source phrase or list of exact phrases>,
"cite":[<one-based indices into quotes>]}.
Polarity uses AFFIRMED or NEGATED. The four core fields share at least one supporting quote.
Use unique passages within the excerpt, with enough context for the relationship.
For optional fields omit a field if unaddressed, use {"state":"UNKNOWN"} if unresolved,
or {"state":"NOT_APPLICABLE"} if inapplicable. Neither state carries an asserted value.
If the core relationship lacks support, abstain and do not emit it as a stated rule.
"""


def strict_json(text):
    def pairs(items):
        obj = dict(items)
        if len(obj) != len(items):
            raise ValueError('duplicate JSON member')
        return obj
    def invalid(constant):
        raise ValueError(f'invalid JSON number {constant}')
    return json.loads(text, object_pairs_hook=pairs, parse_constant=invalid)


def read(path):
    return strict_json(Path(path).read_text(encoding='utf-8'))


def save(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    return sha(Path(path).read_bytes())


def request_bytes(window, method):
    additions = {'A': '', 'B': BOUNDARY + NATURAL, 'C': BOUNDARY + STRUCTURED}
    if set(window) != {'original_system', 'unit', 'source_sha256'}:
        raise ValueError('generation Window schema')
    unit = window['unit']
    if set(unit) != {'document', 'section', 'excerpt', 'max_candidates', 'taxonomy', 'candidate'}:
        raise ValueError('generation input requires the official Expand unit')
    payload = {'model': MODEL,
               'messages': [{'role': 'system', 'content': window['original_system'] + additions[method]},
                            {'role': 'user', 'content': json.dumps(unit, ensure_ascii=False)}],
               'temperature': 0.0, 'stream': False, 'max_tokens': COMPLETION_LIMIT,
               'thinking': {'type': 'disabled'}}
    return json.dumps(payload, ensure_ascii=False, allow_nan=False).encode('utf-8')


def _build_draft(unit, skill):
    from AutoSkill4Doc.models import DocumentRecord, TextSpan
    from AutoSkill4Doc.stages.extractor import LLMDocumentSkillExtractor
    from AutoSkill4Doc.taxonomy import SkillTaxonomy

    excerpt = unit['excerpt']
    document = DocumentRecord.from_dict(dict(
        unit['document'], raw_text=excerpt, content_hash=sha(excerpt.encode('utf-8'))))
    section = unit['section']
    extractor = LLMDocumentSkillExtractor(taxonomy=SkillTaxonomy(**unit['taxonomy']),
                                          llm_rate_limit_requests=0, extract_retries=0)
    merged = dict(unit['candidate'], **skill)
    return extractor._build_support_and_draft(
        record=document, section_heading=section['heading'], span=TextSpan.from_dict(section['span']),
        unit_text=unit['excerpt'], unit_type=section['unit_type'], item=merged, unit_metadata=section)


def build_artifact(window, method, reply):
    """Use official Draft construction and deterministic Markdown output for every arm."""
    from AutoSkill4Doc.stages.compiler import _build_structured_prompt
    from autoskill.management.formats.agent_skill import render_skill_md
    from autoskill.models import Skill

    try:
        choice, = reply['choices']
        if choice['finish_reason'] != 'stop':
            return {'status': 'INCOMPLETE_MODEL_OUTPUT', 'finish_reason': choice['finish_reason']}
        parsed = strict_json(choice['message']['content'])
        expected = {'skill', 'rules'} if method == 'C' else {'skill'}
        if not isinstance(parsed, dict) or set(parsed) != expected:
            raise ValueError('invalid Expand response envelope')
        skill = parsed['skill']
        if skill is None:
            return {'status': 'MODEL_ABSTAINED'}
        if not isinstance(skill, dict):
            raise ValueError('invalid skill object')
        support, draft = _build_draft(window['unit'], skill)
        if draft is None:
            return {'status': 'DRAFT_REJECTED'}
        rules, checks = ([], None)
        if method == 'C':
            rules, checks = rule_ir.check_rules(parsed['rules'], window['unit']['excerpt'])
            draft.metadata['rule_records'] = rules
        prompt = _build_structured_prompt(
            prompt=draft.metadata['prompt'], objective=draft.objective, applicable_signals=draft.applicable_signals,
            contraindications=draft.contraindications, intervention_moves=draft.intervention_moves,
            workflow_steps=draft.workflow_steps, constraints=draft.constraints, cautions=draft.cautions,
            output_contract=draft.output_contract, examples=draft.examples)
        final = render_skill_md(Skill(id=draft.draft_id, user_id='rule-retention', name=draft.name,
                                      description=draft.description, instructions=prompt,
                                      tags=draft.metadata['tags'], triggers=draft.triggers))
        if method == 'C':
            kept = draft.metadata['rule_records']
            rule_ir.require_coverage(rules, kept)
            section = rule_ir.render_rules(kept)
            if section:
                final = final.rstrip() + '\n\n' + section + '\n'
            rule_ir.verify_rendered(final, rules)
        return {'status': 'DRAFT_RENDERED', 'support': support.to_dict(), 'draft': draft.to_dict(),
                'rule_checks': checks, 'markdown': final}
    except (ValueError, TypeError, KeyError) as error:
        return {'status': 'INVALID_MODEL_OUTPUT', 'reason': str(error)}


def trial_matrix(bundle, windows, repeats, seed):
    rng = random.Random(seed)
    groups = [(window, condition, rep) for window in windows
              for condition in CONDITIONS for rep in range(1, repeats + 1)]
    rng.shuffle(groups)
    rows = []
    for window, condition, rep in groups:
        if not re.fullmatch(r'[a-z0-9-]+', window):
            raise ValueError('unsafe Window identity')
        methods = rng.sample(METHODS, len(METHODS))
        path = bundle / 'windows' / window / (condition + '.json')
        packet = read(path)
        for method in methods:
            content = request_bytes(packet, method)
            estimate = len(content) + 256
            if estimate > INPUT_LIMIT:
                raise ValueError('request exceeds the common conservative input estimate limit')
            rows.append(dict(trial_id=f'{window}-{condition.lower()}-{rep}-{method}',
                window=window, condition=condition, repeat=rep, method=method,
                input_sha256=file_sha(path), request_sha256=sha(content), input_estimate=estimate))
    return rows


def budget(rows):
    return {'max_http': len(rows), 'per_artifact_http': 1, 'max_input_tokens_per_request': INPUT_LIMIT,
            'max_reserved_input_estimate': sum(r['input_estimate'] for r in rows),
            'max_completion_tokens_per_request': COMPLETION_LIMIT,
            'max_completion_tokens_total': len(rows) * COMPLETION_LIMIT,
            'timeout_seconds': TIMEOUT_SECONDS, 'retries': 0}


def load_plan(path):
    path = Path(path).resolve()
    plan = read(path)
    if plan['schema'] != SCHEMA or not re.fullmatch(r'rr-[a-z0-9-]+', plan['id']):
        raise ValueError('unexpected upstream protocol or identity')
    if plan['phase'] == 'smoke':
        size, reps = 1, 1
    elif plan['phase'] == 'pilot':
        size, reps = 2, 3
    else:
        raise ValueError('unknown phase')
    if len(set(plan['windows'])) != size or len(plan['windows']) != size or plan['repeats'] != reps:
        raise ValueError('incorrect matrix size')
    if any(file_sha(name) != digest for name, digest in plan['frozen'].items()):
        raise ValueError('frozen execution dependency changed')
    if any(str(p.resolve()) not in plan['frozen'] for p in (Path(__file__), Path(rule_ir.__file__))):
        raise ValueError('unfrozen rule-retention implementation')
    rows = trial_matrix(path.parent, plan['windows'], reps, plan['order_seed'])
    if rows != plan['rows'] or budget(rows) != plan['budget']:
        raise ValueError('frozen request matrix or budget changed')
    return plan


def approval_request(path, plan):
    return {'schema': SCHEMA + '-approval', 'status': 'NOT_AUTHORIZED',
            'id': plan['id'], 'phase': plan['phase'], 'plan_sha256': file_sha(path),
            'budget': plan['budget'], 'trials': [r['trial_id'] for r in plan['rows']]}


def verify_approval(path, plan, approval):
    expected = dict(approval_request(path, plan), status='HUMAN_APPROVED')
    if approval is None or read(approval) != expected:
        raise ValueError('a matching separate human approval receipt is required')
    if plan['source_admission'] != 'VERIFIED':
        raise ValueError('real source admission incomplete')
    if plan['phase'] == 'pilot':
        results = Path(plan['smoke_results'])
        receipt = read(plan['smoke_review'])
        observed = read(results)
        if (receipt != {'status':'SMOKE_REVIEWED_PASS', 'smoke_plan_sha256':plan['smoke_plan_sha256'],
                        'smoke_results_sha256':file_sha(results)}
                or observed['mode'] != 'authorized_upstream'
                or observed['plan_sha256'] != plan['smoke_plan_sha256']
                or len(observed['results']) != 6
                or any(r['status'] != 'DRAFT_RENDERED' for r in observed['results'])
                or observed['ledger']['global_reserved_attempts'] != 6
                or observed['ledger']['halt']):
            raise ValueError('reviewed successful paid smoke required before full pilot')


def _usage(reply, row):
    usage = reply['usage']
    i, o, total = (usage[k] for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'))
    cached = (usage.get('prompt_tokens_details') or {}).get('cached_tokens', 0)
    if any(type(x) is not int or x < 0 for x in (i, o, total, cached)):
        raise ValueError('invalid provider usage')
    if total != i + o or cached > i or i > row['input_estimate'] or o > COMPLETION_LIMIT:
        raise ValueError('usage exceeds frozen request envelope')
    return SimpleNamespace(prompt_tokens=i, completion_tokens=o, cache_tokens=cached)


def execute(path, destination, *, mock_replies=None, approval=None):
    import httpx
    from downstream_eval.integration.request_budget import Ledger

    path = Path(path).resolve()
    plan_hash = file_sha(path)
    plan = load_plan(path)
    if file_sha(path) != plan_hash:
        raise ValueError('plan changed during validation')
    output = Path(destination).resolve()
    if output.parent != path.parent / 'runs':
        raise ValueError('output must be a new direct child of the study runs directory')
    if mock_replies is None:
        grant_sha = file_sha(approval) if approval is not None else None
        verify_approval(path, plan, approval)
        if file_sha(approval) != grant_sha or file_sha(path) != plan_hash:
            raise ValueError('approval or plan changed during verification')
        key = os.environ['DEEPSEEK_API_KEY']
        transport, url, mode = httpx.HTTPTransport(retries=0, trust_env=False), URL, 'authorized_upstream'
    else:
        responses = read(mock_replies)
        if set(responses) != {r['trial_id'] for r in plan['rows']}:
            raise ValueError('each mock reply must bind one exact trial')
        def reply(request):
            expected = ledger.snapshot()['attempts'][-1]
            if request.url != httpx.URL(FAKE_URL) or expected['state'] != 'RESERVED':
                raise AssertionError('mock request outside exact endpoint and reservation')
            return httpx.Response(200, json=responses[expected['arm']])
        key, transport, url, mode = 'LOCAL_MOCK', httpx.MockTransport(reply), FAKE_URL, 'offline_mock'
    if mock_replies is None and output.name != plan['id']:
        raise ValueError('the authorized plan has exactly one fixed output directory')
    output.mkdir(parents=True, exist_ok=False)
    if mock_replies is None:
        save(output / 'authorization_reference.json', {
            'path': str(Path(approval).resolve()), 'sha256': grant_sha, 'plan_sha256': plan_hash})
    ids = [r['trial_id'] for r in plan['rows']]
    inputs = dict(plan['frozen'], **{str(path): plan_hash})
    for row in plan['rows']:
        window = path.parent / 'windows' / row['window'] / (row['condition'] + '.json')
        inputs[str(window.resolve())] = row['input_sha256']
    if mock_replies is None:
        inputs[str(Path(approval).resolve())] = grant_sha
        if plan['phase'] == 'pilot':
            for name in ('smoke_results','smoke_review'):
                inputs[plan[name]] = file_sha(plan[name])
    policy = {'scope': mode + '/' + plan['id'], 'order': ids, 'trials': dict(zip(ids, ids)),
              'global_limit': len(ids), 'per_trial_limit': 1, 'files': inputs,
              'budget': {'max_input_tokens_per_request': INPUT_LIMIT, 'max_input_tokens_total': INPUT_LIMIT}}
    ledger = Ledger.create(output / ('fake_budget.sqlite3' if mock_replies else 'upstream_budget.sqlite3'), policy)
    results = []
    with httpx.Client(transport=transport, trust_env=False, follow_redirects=False, timeout=TIMEOUT_SECONDS) as client:
        for row in plan['rows']:
            tid = row['trial_id']
            lease = ledger.begin(tid, tid)
            ledger.attach(tid, tid, lease)
            trial = output / tid
            trial.mkdir()
            window = read(path.parent / 'windows' / row['window'] / (row['condition'] + '.json'))
            request = request_bytes(window, row['method'])
            if sha(request) != row['request_sha256']:
                raise ValueError('actual request changed before reservation')
            (trial / 'request.json').write_bytes(request)
            start = time.monotonic()
            n = ledger.reserve(tid, tid, lease, row['input_estimate'])
            try:
                response = client.post(url, content=request, headers={
                    'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
                ledger.headers(n, response.status_code)
                response_bytes = response.content
                if mock_replies is None and key.encode() in response_bytes:
                    (trial / 'response.json').write_bytes(response_bytes.replace(key.encode(), b'[REDACTED]'))
                    raise ValueError('credential present in server response')
                (trial / 'response.json').write_bytes(response_bytes)
                response.raise_for_status()
                payload = strict_json(response.text)
                usage = _usage(payload, row)
                ledger.response(n, usage)
            except Exception as error:
                ledger.fail(n, type(error).__name__)
                ledger.finish(tid, tid, lease, {'infra_ok': False})
                save(trial / 'failure.json', {'type': type(error).__name__, 'attempt': n})
                raise RuntimeError('upstream HTTP/usage failure; reservation kept') from None
            model_s = time.monotonic() - start
            start = time.monotonic()
            artifact = build_artifact(window, row['method'], payload)
            markdown = artifact.pop('markdown', '')
            if markdown:
                (trial / 'SKILL.md').write_text(markdown, encoding='utf-8', newline='\n')
            event = dict(row, status=artifact['status'], request_sha256=sha(request),
                         response_sha256=sha(response.content), response_id=payload.get('id'),
                         returned_model=payload.get('model'), attempt=n, usage=vars(usage),
                         generate_seconds=model_s, check_seconds=time.monotonic()-start,
                         skill_utf8_bytes=len(markdown.encode('utf-8')), skill_sha256=sha(markdown.encode('utf-8')))
            save(trial / 'artifact.json', artifact)
            save(trial / 'event.json', event)
            results.append(event)
            ledger.finish(tid, tid, lease, {'infra_ok': True})
    result = {'mode': mode, 'plan_sha256': plan_hash, 'results': results, 'ledger': ledger.snapshot()}
    save(output / 'results.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('inspect', 'mock', 'run-approved'))
    parser.add_argument('--plan', required=True, type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--method', choices=METHODS)
    parser.add_argument('--mock-replies', type=Path)
    parser.add_argument('--approval', type=Path)
    args = parser.parse_args()
    if args.action == 'inspect':
        plan = load_plan(args.plan)
        result = dict(approval_request(args.plan, plan),
                      rows=[r for r in plan['rows'] if args.method is None or r['method'] == args.method])
    else:
        if args.output is None or args.method:
            parser.error('an output and the full frozen order are required')
        if args.action == 'mock' and args.mock_replies is None:
            parser.error('mock requires explicit fixture replies')
        if args.action == 'run-approved' and (args.approval is None or args.mock_replies is not None):
            parser.error('run-approved requires a matching human approval')
        result = execute(args.plan, args.output, mock_replies=args.mock_replies, approval=args.approval)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
