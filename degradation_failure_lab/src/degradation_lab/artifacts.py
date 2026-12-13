"""Read-only inspection and trace exports for current case/condition/run layouts."""
from pathlib import Path
import re
from .io import inside, read, resolve_upstream, sha256, upstream_inventory, write


def run_refs(root):
    root = Path(root)
    refs = []
    paths = [p for pattern in ('case*/*/*/invocation.json', 'gen/sgb/*/*/*/invocation.json')
             for p in (root/'runs').glob(pattern)]
    for p in sorted(paths):
        p = inside(root, p.relative_to(root))
        invocation = read(p)
        refs.append({k:invocation[k] for k in ('case_id', 'condition_id', 'run_id')})
        refs[-1]['path'] = p.parent.relative_to(root).as_posix()
    keys = [(r['case_id'], r['condition_id'], r['run_id']) for r in refs]
    if len(keys) != len(set(keys)): raise ValueError('Duplicate run identity')
    if len({r['run_id'] for r in refs}) != len(refs):
        raise ValueError('Globally unique run IDs required across layouts')
    return refs


def resolve_run(root, run_id):
    found = [r for r in run_refs(root) if r['run_id'] == run_id]
    if len(found) != 1: raise ValueError('Run id missing or ambiguous; globally unique run IDs required')
    return found[0], inside(root, found[0]['path'])


def load_run(root, run_id):
    identity, run = resolve_run(root, run_id)
    result = read(run/'official_result.json') if (run/'official_result.json').is_file() else {}
    mid = result.get('intermediate', {}).get('run_dir')
    stages = {}
    if mid:
        # Read from this run only. Do not follow arbitrary stored absolute paths.
        mid = inside(run, 'SkillBank/.runtime/intermediate_runs/' + Path(mid.replace('\\', '/')).name)
        for name in ('ingest', 'extract', 'compile', 'register'):
            path = mid/name/'result.json'
            stages[name] = read(path) if path.is_file() else {}
    return identity, run, result, stages


def _registration_continuation(root, run):
    """Prove a completed registration-only continuation without preparing or mutating it."""
    from .io import inventory
    from .resume import _registration_checkpoint, guard_request
    from .runner import ExperimentRunner
    from downstream_eval.integration.skill_freeze import verify_generation

    root, run = Path(root).resolve(), Path(run).resolve()
    identity, origin, result, stages, lineage, _, _ = verify_generation(root, run.name)
    resume = read(run/'resume.json')
    _, parent = resolve_run(root, resume['parent_run_id'])
    parent_manifest = read(parent/'artifact_manifest.json')
    parent_result = read(parent/'official_result.json')
    checkpoint_id = parent_result['intermediate']['run_id']
    checkpoint = inside(parent, 'SkillBank/.runtime/intermediate_runs/' + checkpoint_id)
    state = read(checkpoint/'status.json')
    child_state = read(inside(run, 'SkillBank/.runtime/intermediate_runs/' + checkpoint_id)/'status.json')
    invocation, execution = read(run/'invocation.json'), read(run/'execution.json')
    if (origin != run or len(lineage) < 2 or lineage[1]['run_id'] != parent.name
            or resume['parent_manifest_sha256'] != sha256(parent/'artifact_manifest.json')
            or not parent_manifest or read(parent/'status.json').get('state') != 'FAILED'
            or state.get('status') not in ('failed','partial')
            or state.get('completed_stages') != ['ingest','extract','compile']
            or resume['checkpoint_id'] != checkpoint_id or resume['resume_key'] != state['metadata']['resume_key']
            or result.get('intermediate',{}).get('run_id') != checkpoint_id
            or result.get('intermediate',{}).get('resumed') is not True
            or child_state.get('metadata',{}).get('resume_key') != resume['resume_key']
            or child_state.get('metadata',{}).get('resumed_from_run_id') != checkpoint_id
            or invocation.get('resume_from') != parent.name
            or read(run/'status.json').get('state') != 'COMPLETED' or execution.get('exit_code') != 0):
        raise ValueError('Registration continuation lineage/checkpoint identity differs')
    inherited_calls = []
    for proof in lineage:
        _, path = resolve_run(root, proof['run_id'])
        if not (path/'resume.json').exists():
            initial = read(path/'invocation.json')
            initial_result = read(path/'official_result.json')
            if (initial.get('initial_store_entries') != [] or initial_result.get('skipped_documents') != 0
                    or initial_result.get('reused_nodes')):
                raise ValueError('Continuation root was not an independent empty SkillBank')
        if path != run:
            inherited_calls.extend((path.name, c) for c in read(path/'model_calls.json'))
    if (resume.get('excluded_checkpoint_artifacts') != {} or resume.get('budget_replayed_call_numbers') != []
            or resume.get('seed_skillbank') != inventory(parent/'SkillBank')
            or invocation.get('initial_store_entries') != sorted(resume['seed_skillbank'])):
        raise ValueError('Registration continuation seed differs from intact parent SkillBank')
    for name in ('input_manifest.json','sources.json','condition.json','conditions.json','rules.json'):
        if sha256(run/name) != sha256(parent/name):
            raise ValueError('Registration continuation frozen source/condition exposure differs')
    ingest = read(checkpoint/'ingest/result.json')
    expected = _registration_checkpoint(parent, checkpoint, ingest)
    if any(resume.get(k) != v for k,v in expected.items()):
        raise ValueError('Registration continuation cached decisions/completed documents differ')
    windows = ingest['windows']
    from .resume import window_key
    keys = [window_key({'excerpt':w['text'],'section':{'span':w['span']}}) for w in windows]
    if (resume.get('completed_window_ids') != [w['window_id'] for w in windows]
            or resume.get('completed_window_keys') != keys or resume.get('pending_window_ids') != []):
        raise ValueError('Registration continuation completed extraction window exposure differs')
    parent_execution, parent_config = read(parent/'execution.json'), read(parent/'config.json')
    config, saved_case = read(run/'config.json'), read(run/'case.json')
    bundle, _, _, effective = ExperimentRunner(root).resolve(identity['case_id'], identity['condition_id'],
        generation_config=saved_case['generation_config'], authorization=saved_case['execution_gate'])
    def normalized(value):
        value = dict(value, pipeline=dict(value['pipeline']))
        taxonomy = value['pipeline'].get('skill_taxonomy_path')
        if taxonomy:
            from .family import FamilyRegistry
            value['pipeline']['skill_taxonomy_path'] = sha256(FamilyRegistry(root).path(taxonomy))
        return value
    grant = read(inside(root,saved_case['execution_gate']))
    request = grant.get('requested_generation',{})
    if (bundle['case'] != saved_case or normalized(effective) != normalized(config)
            or not grant.get('continuation_authorization') or request.get('run_id') != run.name
            or request.get('resume_from') != parent.name
            or request.get('parent_manifest_sha256') != resume['parent_manifest_sha256']):
        raise ValueError('Registration continuation exact authorization/configuration differs')
    prior_calls = parent_execution.get('cumulative_http_attempts',parent_execution['http_attempts'])
    prior_usage = parent_execution.get('cumulative_usage_totals',parent_execution['usage_totals'])
    limits = ('max_http_calls','max_observed_total_tokens')
    if (resume.get('prior_http_attempts') != prior_calls or resume.get('prior_usage_totals') != prior_usage
            or resume.get('budget_before') != {k:parent_config[k] for k in limits}
            or resume.get('budget_after') != {k:config[k] for k in limits}):
        raise ValueError('Registration continuation inherited usage or authorized limits differ')
    calls = read(run/'model_calls.json')
    totals = {k:0 for k in ('prompt_tokens','completion_tokens','total_tokens')}
    for number, call in enumerate(calls,1):
        if (call.get('number') != number or prior_calls + number - 1 >= config['max_http_calls']
                or prior_usage.get('total_tokens',0) + totals['total_tokens'] >= config['max_observed_total_tokens']):
            raise ValueError('Registration continuation request numbering or cumulative budget differs')
        payload = read(run/'http'/f'{number:03d}'/'request.json')
        guard_request(resume,payload,call.get('stack',[]))
        if (not call.get('success') or not call.get('response_id') or not call.get('returned_body_unchanged')
                or sha256(run/'http'/f'{number:03d}'/'response.json') != call.get('response_sha256')):
            raise ValueError('Registration continuation request/response is not verified successful work')
        for k in totals:totals[k] += call.get('usage',{}).get(k,0)
    if (not calls or execution.get('http_attempts') != len(calls)
            or execution.get('http_successes') != len(calls) or execution.get('usage_totals') != totals
            or execution.get('cumulative_http_attempts') != prior_calls + len(calls)
            or execution.get('cumulative_usage_totals') != {k:prior_usage.get(k,0)+v for k,v in totals.items()}):
        raise ValueError('Registration continuation cumulative execution totals differ')
    return {'kind':'registration_continuation','independent_generation':False,
            'parent_run_id':parent.name,'checkpoint_id':checkpoint_id,'lineage':lineage,
            'cached_registration_decisions':len(expected['cached_registration_decision_ids']),
            'completed_registration_doc_ids':expected['completed_registration_doc_ids'],
            'initial_store':'verified_exact_parent_checkpoint','prior_http_attempts':prior_calls,
            'prior_usage_totals':prior_usage,'cumulative_limits':{k:config[k] for k in limits}}, inherited_calls


def _registration_history(run, result, documents, registration, supports):
    """Resolve final specs from sealed document events, independently of the live registry."""
    original = list(registration.get('skill_specs', []))
    mid = result.get('intermediate', {}).get('run_dir')
    if not mid:
        return original, {'kind':'aggregate_snapshot'}
    checkpoint = inside(run, 'SkillBank/.runtime/intermediate_runs/' + Path(mid.replace('\\', '/')).name)
    paths = list((checkpoint/'register/documents').glob('*.json'))
    if not paths:
        return original, {'kind':'aggregate_snapshot'}
    manifest = read(run/'artifact_manifest.json')
    def sealed(path):
        key = path.relative_to(run).as_posix()
        if key not in manifest or not path.is_file() or sha256(path) != manifest[key]:
            raise ValueError('Registration history is not sealed: ' + key)
        return read(path)
    payloads = [sealed(path) for path in paths]
    if (len(payloads) != len(documents) or
            any(type(p.get('processed_documents')) is not int for p in payloads)):
        raise ValueError('Registration history has incomplete or invalid document positions')
    payloads.sort(key=lambda p:p['processed_documents'])
    if ([p['processed_documents'] for p in payloads] != list(range(1,len(documents)+1)) or
            [p.get('doc_id') for p in payloads] != list(documents) or
            any(p.get('total_documents') != len(documents) or p.get('skipped') or p.get('errors') for p in payloads)):
        raise ValueError('Registration history document order or completion differs')
    chains, final = {}, {}
    for payload in payloads:
        rows = list(payload.get('skill_specs', []))
        if len({s['skill_id'] for s in rows}) != len(rows):
            raise ValueError('Duplicate skill within registration document')
        for spec in rows:
            sid = spec['skill_id']
            chains.setdefault(sid, []).append((payload,spec))
            final[sid] = spec
    if (len({s['skill_id'] for s in original}) != len(original) or
            {s['skill_id'] for s in original} != set(final) or
            any(not any(spec == s for _,spec in chains[s['skill_id']]) for s in original)):
        raise ValueError('Aggregate registration spec is not a recorded document version')
    changed = {sid:chain for sid,chain in chains.items()
               if any(spec != chain[0][1] for _,spec in chain[1:])}
    decisions = [sealed(p) for p in (checkpoint/'register/decisions').glob('*.json')] if changed else []
    transitions = []
    for sid,chain in changed.items():
        previous = None
        for payload,spec in chain:
            action = spec.get('metadata',{}).get('change_action')
            events = [e for e in payload.get('change_logs',[]) if e.get('entity_id') == sid
                      and e.get('to_version') == spec.get('version') and e.get('action') == action]
            if len(events) != 1 or action not in ('create','merge','strengthen','revise'):
                raise ValueError('Registration version change event missing or ambiguous: ' + sid)
            event = events[0]
            if (event.get('to_state') != spec.get('status') or
                    (previous is None and (action != 'create' or event.get('from_version') not in ('',None))) or
                    (previous is not None and (action == 'create' or event.get('from_version') != previous['version']
                     or event.get('from_state') != previous['status']))):
                raise ValueError('Registration version ancestry differs: ' + sid)
            if previous is not None:
                version = previous['version']
                if not re.fullmatch(r'\d+\.\d+\.\d+',version):
                    raise ValueError('Registration version syntax differs: ' + sid)
                major,minor,patch = map(int,version.split('.'))
                if spec['version'] != f'{major}.{minor}.{patch+1}':
                    raise ValueError('Registration version does not advance: ' + sid)
            if not any(e.get('entity_id') == sid and e.get('version') == spec.get('version')
                       and e.get('action') == action and e.get('status') == spec.get('status')
                       for e in payload.get('version_history',[])):
                raise ValueError('Registration version history missing: ' + sid)
            if not any(e.get('skill_id') == sid and e.get('reason') == action
                       and e.get('to_state') == spec.get('status') for e in payload.get('lifecycles',[])):
                raise ValueError('Registration lifecycle missing: ' + sid)
            if not any(all(u.get(k) == spec.get(v) for k,v in
                       [('id','skill_id'),('name','name'),('description','description'),('version','version'),('status','status')])
                       for u in payload.get('upserted_store_skills',[])):
                raise ValueError('Registration final store upsert missing: ' + sid)
            provenance = event.get('provenance',{})
            added = set(provenance.get('support_added',[]))
            support_ids = set(spec.get('support_ids',[]))
            if (provenance not in payload.get('provenance_links',[]) or not added or
                    provenance.get('entity_id') != sid or not support_ids.issubset(supports) or
                    support_ids != set(previous.get('support_ids',[]) if previous else []) | added or
                    set(provenance.get('doc_ids',[])) != {supports[s]['doc_id'] for s in support_ids} or
                    any(supports[s]['doc_id'] != payload['doc_id'] for s in added)):
                raise ValueError('Registration support provenance differs: ' + sid)
            matched = [d for d in decisions if d.get('action') == action
                       and (d.get('skill_id') == sid if action == 'create' else sid in d.get('matched_skill_ids',[]))
                       and set(d.get('skill',{}).get('support_ids',[])) == added
                       and d.get('reason') == event.get('summary')]
            if (len(matched) != 1 or matched[0].get('skill',{}).get('skill_body') != spec.get('skill_body')
                    or matched[0].get('skill',{}).get('description') != spec.get('description')):
                raise ValueError('Registration cached decision content differs: ' + sid)
            transitions.append({'skill_id':sid,'doc_id':payload['doc_id'],'action':action,
                                'from_version':event.get('from_version'),'to_version':spec['version'],
                                'decision_skill_id':matched[0]['skill_id']})
            previous = spec
    return list(final.values()), {'kind':'sealed_document_registration_history',
            'processed_doc_ids':[p['doc_id'] for p in payloads], 'updated_skill_ids':sorted(changed),
            'verified_transitions':transitions}


def inspect_run(root, run_id):
    identity, run, result, stages = load_run(root, run_id)
    cfg = read(run/'config.json')
    invocation = read(run/'invocation.json')
    execution = read(run/'execution.json') if (run/'execution.json').is_file() else {}
    calls = read(run/'model_calls.json') if (run/'model_calls.json').is_file() else []
    sources = read(run/'sources.json')
    inputs = read(run/'input_manifest.json')['inputs']
    source_map = {s['source_id']:s for s in sources}
    input_map = {str(Path(i['execution_path']).resolve()).lower():i for i in inputs}
    ing, ext, comp, reg = [stages.get(k, {}) for k in ('ingest', 'extract', 'compile', 'register')]
    docs = {x['doc_id']:x for x in ing.get('documents', [])}
    windows = {x['window_id']:x for x in ing.get('windows', [])}
    supports = {x['support_id']:x for x in comp.get('support_records', ext.get('support_records', []))}
    drafts = {x['draft_id']:x for x in ext.get('skill_drafts', [])}
    specs = {x['skill_id']:x for x in comp.get('skill_specs', [])}
    final_ids = {x['id'] for x in reg.get('upserted_store_skills', [])}
    registration_history, registration_history_error = None, None
    try:
        final_rows, registration_history = _registration_history(run,result,docs,reg,supports)
    except (ValueError,KeyError,TypeError,OSError) as error:
        final_rows, registration_history_error = [], str(error)
    registered_rows = [x for x in final_rows if x.get('status') == 'active']
    registered_specs = {x['skill_id']:x for x in registered_rows}
    active_rows = [x for p in (run/'SkillBank/.runtime/document_registry/skills').glob('*.json')
                   if (x := read(p)).get('status') == 'active']
    active_specs = {x['skill_id']:x for x in active_rows}
    canonical = {}
    for p in (run/'SkillBank/Users').rglob('SKILL.md'):
        match = re.search(r'^id: "([^"\n]+)"', p.read_text(encoding='utf-8'), re.M)
        if match:
            if match[1] in canonical: raise ValueError('Duplicate canonical skill ID')
            canonical[match[1]] = p
    evidence = {}
    for p in (run/'SkillBank').rglob('evidence_manifest.json'):
        ev = read(p)
        evidence[ev['skill_id']] = (p, ev)
    def input_for_source_path(path):
        return input_map.get(str(Path(path).resolve()).lower())
    chains = []
    trace_specs = dict(specs)
    trace_specs.update(registered_specs)
    for sid, spec in trace_specs.items():
        sids = spec.get('support_ids', [])
        linked = [supports[x] for x in sids if x in supports]
        origin = [input_for_source_path(s.get('source_file', '')) for s in linked]
        chains.append({'skill_id':sid, 'name':spec['name'], 'registered':sid in final_ids,
            'spec_stage':'register' if sid in registered_specs else 'compile',
            'canonical_file':str(canonical[sid]) if sid in canonical else None,
            'source_draft_ids':spec.get('metadata', {}).get('source_draft_ids', []),
            'support_ids':sids, 'window_ids':sorted({s.get('metadata', {}).get('window_id', '') for s in linked}),
            'doc_ids':sorted({s['doc_id'] for s in linked}),
            'sources':[{'source_id':i['source_id'], 'input_sha256':i['sha256'],
                        'source_sha256':source_map[i['source_id']]['sha256']} for i in origin if i],
            'workflow_steps':spec.get('workflow_steps', [])})
    alignments = []
    for wid, w in windows.items():
        doc = docs.get(w.get('doc_id'), {})
        path = doc.get('metadata', {}).get('source_file', '')
        item = input_for_source_path(path)
        if not item:
            item = next((input_for_source_path(s.get('source_file', '')) for s in supports.values()
                         if s.get('metadata', {}).get('window_id') == wid), None)
        if not item and len(inputs) == 1: item = inputs[0]
        matches, unmatched, cursor = [], [], 0
        actual_input = inside(run, item['path']) if item else None
        lines = actual_input.read_text(encoding='utf-8').splitlines() if actual_input else []
        for line in w.get('text', '').splitlines():
            if not line.strip(): continue
            found = next((i for i in range(cursor, len(lines)) if lines[i].strip() == line.strip()), None)
            if found is None: unmatched.append(line)
            else: matches.append({'input_line':found+1, 'text':line}); cursor = found+1
        alignments.append({'window_id':wid, 'source_id':item['source_id'] if item else None,
            'input_sha256':item['sha256'] if item else None, 'official_span':w.get('span'),
            'exact_line_matches':matches, 'unmatched_normalized_lines':unmatched,
            'coordinate_note':'Input-file line matches; upstream spans address normalized text. Degraded positions are not original-source positions.'})
    before = read(run/'upstream_before.json')
    after = read(run/'upstream_after.json') if (run/'upstream_after.json').is_file() else None
    fixture = invocation.get('execution_kind') == 'fixture'
    trace = read(run/'official_call_trace.json') if (run/'official_call_trace.json').is_file() else {}
    saved = read(run/'artifact_manifest.json') if (run/'artifact_manifest.json').is_file() else {}
    checks = {
        'original_source_hashes':all(sha256(inside(root,s['local_path']))==s['sha256'] for s in sources),
        'input_hashes':bool(inputs) and all(sha256(inside(run,i['path']))==i['sha256'] for i in inputs),
        'real_model_calls':not fixture and invocation.get('real_generation') is True and bool(calls)
            and any(c.get('success') and c.get('response_id') for c in calls),
        'configured_model_observed':bool(calls) and all(c['model_requested'] == cfg['llm']['model'] for c in calls),
        'no_mock':cfg['llm']['provider'] == 'openai' and not any(k in cfg['llm'] for k in ('response','allow_mock')),
        'upstream_unchanged':before == after == upstream_inventory(resolve_upstream(root)),
        'saved_artifact_hashes':bool(saved) and all(inside(run,p).is_file() and
            sha256(inside(run,p))==h for p,h in saved.items()),
        'completed_without_errors':execution.get('exit_code') == 0 and result.get('status') == 'completed' and not result.get('errors'),
        'all_inputs_parsed':len(docs) == len(inputs) == len(ing.get('text_units',[])) and bool(docs)
            and all(x.get('text','').strip() for x in ing.get('text_units', [])),
        'fresh_skillbank':invocation.get('initial_store_entries') == [] and result.get('skipped_documents') == 0 and not result.get('reused_nodes'),
        'public_api_traced':any(k.endswith(':extract_from_doc') for k in trace),
        'canonical_program_skills':bool(final_ids) and set(canonical) == final_ids and final_ids.issubset(evidence),
        'registration_history':registration_history_error is None,
        'registered_spec_consistency':bool(final_ids) and set(registered_specs) == final_ids
            and len(registered_specs) == len(registered_rows) and len(active_specs) == len(active_rows)
            and registered_specs == active_specs,
        'final_bodies_preserved':bool(final_ids) and all(sid in registered_specs and sid in canonical and
            registered_specs[sid]['skill_body'] in canonical[sid].read_text(encoding='utf-8') for sid in final_ids),
        'support_links':bool(supports) and all(s['doc_id'] in docs and s.get('metadata', {}).get('window_id') in windows
            and input_for_source_path(s.get('source_file', '')) is not None for s in supports.values()),
        'draft_links':bool(drafts) and all(d['doc_id'] in docs and d['support_ids'] and set(d['support_ids']).issubset(supports) for d in drafts.values()),
        'spec_links':bool(specs) and all(s.get('metadata', {}).get('source_draft_ids') and
            set(s['metadata']['source_draft_ids']).issubset(drafts) and set(s['support_ids']).issubset(supports) for s in specs.values()),
        'registered_spec_links':bool(final_ids) and all(sid in registered_specs and
            registered_specs[sid].get('metadata', {}).get('source_draft_ids') and
            set(registered_specs[sid]['metadata']['source_draft_ids']).issubset(drafts) and
            registered_specs[sid].get('support_ids') and set(registered_specs[sid]['support_ids']).issubset(supports)
            for sid in final_ids),
        'final_provenance':bool(final_ids) and all(sid in registered_specs and any(p['entity_id']==sid and p.get('support_added') and
            set(p['doc_ids']).issubset(docs) and set(p['support_added']).issubset(registered_specs[sid]['support_ids'])
            for p in reg.get('provenance_links', [])) for sid in final_ids),
        'evidence_quotes':bool(final_ids) and all(sid in evidence and sid in registered_specs and
            (set(evidence[sid][1]['support_ids']) if 'support_ids' in evidence[sid][1] else
             set(e['support_id'] for e in evidence[sid][1].get('supports', []))) == set(registered_specs[sid]['support_ids'])
            for sid in final_ids),
        'responses_unchanged':bool(calls) and all(c.get('returned_body_unchanged') and
            sha256(run/'http'/f"{c['number']:03d}"/'response.json') == c['response_sha256'] for c in calls if c.get('success')),
    }
    checks['evidence_excerpts_preserved'] = bool(final_ids) and all(sid in evidence and all(
        e['support_id'] in supports and e['quote'] == supports[e['support_id']]['excerpt']
        for e in evidence[sid][1].get('supports', [])) for sid in final_ids)
    continuation, inherited_calls, continuation_error = None, [], None
    if (run/'resume.json').exists():
        checks['fresh_skillbank'] = False
        try:
            continuation, inherited_calls = _registration_continuation(root,run)
        except (ValueError,KeyError,TypeError,OSError,RuntimeError) as error:
            continuation_error = str(error)
        checks['registration_continuation_verified'] = continuation is not None
    stage_functions = [('extract','_plan_unit_skills'),('compile','_compile_group'),('register','classify_change')]
    if cfg['pipeline'].get('section_outline_mode')=='llm':
        stage_functions.append(('ingest','_outline_matches_from_llm'))
    stage_evidence = {}
    for stage,function in stage_functions:
        current = [{'run_id':run_id,'call_number':c['number']} for c in calls
                   if c.get('success') and any(f['function']==function for f in c.get('stack',[]))]
        inherited = [{'run_id':rid,'call_number':c['number']} for rid,c in inherited_calls
                     if c.get('success') and any(f['function']==function for f in c.get('stack',[]))]
        checks['model_stage_'+stage] = bool(current or inherited)
        stage_evidence[stage] = {'current':current,'inherited':inherited}
    required_checks = [k for k in checks if k != 'fresh_skillbank' or not (run/'resume.json').exists()]
    missing = [k for k in ('ingest','extract','compile','register') if not stages.get(k)]
    counts = {'documents':len(docs), 'windows':len(windows), 'supports':len(supports),
              'drafts':len(drafts), 'compiled_specs':len(specs), 'registered_skills':len(final_ids)}
    report = dict(identity, status='FIXTURE' if fixture else ('PASS' if all(checks[k] for k in required_checks) else 'PARTIAL'),
        recorded_official_status=result.get('status', 'not_executed'), checks=checks, required_checks=required_checks,
        execution_context=continuation or {'kind':'independent' if not (run/'resume.json').exists() else 'unverified_continuation',
                                         'independent_generation':not (run/'resume.json').exists()},
        continuation_error=continuation_error, stage_model_evidence=stage_evidence, counts=counts,
        registration_history=registration_history, registration_history_error=registration_history_error,
        missing_states=missing, input_snapshot='run-local byte snapshot',
        quality_status='SEPARATE_RULE_EVALUATION_REQUIRED', errors=result.get('errors', []),
        execution_kind='fixture' if fixture else 'official', usage_totals=execution.get('usage_totals', {}),
        historical_checkout_differences={})
    all_files = list((run/'SkillBank').rglob('SKILL.md'))
    exports = {'documents':list(docs.values()), 'text_units':ing.get('text_units', []),
        'windows':list(windows.values()), 'support_records':list(supports.values()),
        'skill_drafts':list(drafts.values()), 'skill_specs':list(specs.values()),
        'registered_skill_specs':list(registered_specs.values()), 'registration':reg,
        'traceability':chains, 'window_source_alignment':alignments,
        'skill_files':{'canonical_program_skills':[str(p) for p in canonical.values()],
                       'navigation_skills':[str(p) for p in all_files if p.parent.name=='总技能'],
                       'physical_skill_md_count':len(all_files), 'unique_program_skill_count':len(final_ids)}}
    return report, exports


def export_run(root, run_id, output):
    _, run = resolve_run(root, run_id)
    output = Path(output).resolve()
    if output.is_relative_to(run): raise ValueError('Exports must be outside immutable run directory')
    report, exports = inspect_run(root, run_id)
    write(output/'verification.json', report)
    for name, data in exports.items(): write(output/(name+'.json'), data)
    return report
