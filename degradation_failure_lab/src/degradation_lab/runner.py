import os
import re
import shutil
import uuid
from pathlib import Path
from .catalog import CaseManager
from .layout import case_path, generation_path
from .io import check_windows_run_path, inside, inventory, read, resolve_upstream, sha256, upstream_inventory, utc, write


def validate_config(cfg):
    # Observation supports the unchanged official OpenAI-compatible transport.
    # No service or model name is special-cased.
    llm = cfg.get('llm', {})
    if llm.get('provider') != 'openai': raise ValueError('Official OpenAI-compatible provider required; mock forbidden')
    allowed = {'provider', 'base_url', 'model', 'timeout_s', 'max_tokens', 'max_input_chars',
               'connector_factory', 'thinking_mode', 'proxy_mode', 'transport_retries', 'transport_retry_backoff_s', 'extra_headers', 'extra_body'}
    if set(llm) - allowed: raise ValueError('Unsupported or credential-bearing LLM config field')
    if llm.get('connector_factory') not in (None, 'degradation_lab.provider_adapter:build'):
        raise ValueError('Only the audited optional thinking adapter is allowed')
    if 'extra_headers' in llm or 'extra_body' in llm:
        raise ValueError('Request overrides are not supported by this audited baseline')
    if 'thinking_mode' in llm and llm.get('connector_factory') is None:
        raise ValueError('thinking_mode requires the audited connector')
    if any(k in llm for k in ('proxy_mode','transport_retries','transport_retry_backoff_s')) and llm.get('connector_factory') is None:
        raise ValueError('Transport settings require the audited connector')
    if llm.get('proxy_mode','system') not in ('system','direct'):
        raise ValueError('proxy_mode must be direct or system')
    retries=llm.get('transport_retries',0)
    if type(retries) is not int or not 0 <= retries <= 2:
        raise ValueError('transport_retries must be integer 0..2')
    delay=llm.get('transport_retry_backoff_s',1.0)
    if type(delay) not in (float,int) or not 0 <= delay <= 10:
        raise ValueError('transport_retry_backoff_s must be number 0..10')
    def credentials(value):
        if isinstance(value, dict):
            for k,v in value.items():
                if k.lower() in ('api_key', 'authorization', 'response', 'allow_mock', 'allow_mock_provider'):
                    raise ValueError('Credentials/mock overrides forbidden in persisted configuration')
                credentials(v)
        elif isinstance(value, list):
            for v in value: credentials(v)
    credentials(cfg)
    if cfg.get('embeddings', {}).get('provider') != 'hashing':
        raise ValueError('Current audited baseline uses official local hashing embeddings')
    for key in ('max_http_calls', 'max_observed_total_tokens'):
        if type(cfg.get(key)) is not int or cfg[key] < 1: raise ValueError('Positive budget required: ' + key)
    if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', cfg.get('credential_env', '')):
        raise ValueError('Invalid credential environment variable name')
    if not llm.get('model') or not llm.get('base_url'): raise ValueError('Explicit model and endpoint required')
    if not isinstance(cfg.get('pipeline'), dict): raise ValueError('Pipeline settings required')


def continuation_budget_record(root, parent, case_id, run_id, evidence, limits):
    import hashlib
    import json
    proof_path = inside(root, evidence['path'])
    if sha256(proof_path) != evidence.get('sha256'):
        raise ValueError('Continuation budget approval evidence changed')
    proof, config, execution = read(proof_path), read(parent/'config.json'), read(parent/'execution.json')
    prior = {k:config[k] for k in ('max_http_calls','max_observed_total_tokens')}
    attempts = execution.get('cumulative_http_attempts', execution['http_attempts'])
    usage = execution.get('cumulative_usage_totals', execution['usage_totals'])
    if (set(limits) != set(prior) or any(type(v) is not int or v < prior[k] for k,v in limits.items())
            or proof.get('authority') != 'explicit_human_current_answer' or not proof.get('answer')
            or proof.get('case_id') != case_id or proof.get('condition_id') != 'clean'
            or proof.get('parent_run_id') != parent.name or proof.get('run_id') != run_id
            or proof.get('cumulative_limits') != limits
            or proof.get('required_inherited_consumption') != {
                'http_attempts':attempts,'total_tokens':usage.get('total_tokens',0)}):
        raise ValueError('Exact current approval for nondecreasing cumulative limits and inherited consumption required')
    effective = dict(config, **limits)
    fingerprint = hashlib.sha256(json.dumps(effective, sort_keys=True, ensure_ascii=False,
                                            separators=(',',':')).encode('utf-8')).hexdigest()
    return {'limits':limits,'parent_limits':prior,'prior_http_attempts':attempts,
            'prior_usage_totals':usage,'effective_configuration_sha256':fingerprint}


class ExperimentRunner:
    def __init__(self, root, cases=None):
        self.root = Path(root).resolve()
        self.cases = cases or CaseManager(root)

    def resolve(self, case_id, condition_id, generation_config=None, authorization=None, *, budget_limits=None, proxy_mode=None):
        bundle = self.cases.load(case_id)
        condition, manifest = self.cases.condition(bundle, condition_id)
        config = read(inside(self.root, bundle['case']['generation_config']))
        validate_config(config)
        config['pipeline'] = dict(config['pipeline'], **bundle['case']['pipeline_overrides'])
        # This is the official file-count limit, not a change to extraction.
        config['pipeline']['max_documents'] = len(manifest['inputs'])
        recorded = read(inside(self.root, authorization)) if authorization is not None else {}
        budget_grant = recorded.get('fresh_budget_authorization')
        transport_grant = recorded.get('transport_authorization')
        if transport_grant is not None:
            if proxy_mode is not None:
                raise ValueError('Recorded and preview proxy modes cannot be combined')
            proxy_mode = transport_grant.get('proxy_mode')
        if proxy_mode is not None and (proxy_mode != 'direct' or generation_config is None):
            raise ValueError('Explicit transport authorization requires a direct B1 configuration')
        if budget_grant is not None:
            if budget_limits is not None:
                raise ValueError('Recorded and preview budget limits cannot be combined')
            budget_limits = budget_grant.get('limits')
        if generation_config is not None:
            selected = inside(self.root, generation_config)
            override = read(selected)
            validate_config(override)
            override['pipeline'] = dict(override['pipeline'], **bundle['case']['pipeline_overrides'])
            override['pipeline']['max_documents'] = len(manifest['inputs'])
            if proxy_mode is not None and override['llm'].get('proxy_mode') != proxy_mode:
                raise ValueError('Explicit proxy mode must exactly match the new configuration')
            if budget_limits is not None:
                if (not isinstance(budget_limits, dict)
                        or set(budget_limits) != {'max_http_calls','max_observed_total_tokens'}
                        or any(type(v) is not int or v < 1 or override[k] != v for k,v in budget_limits.items())):
                    raise ValueError('Explicit fresh budget must exactly match the new configuration')
            import copy
            def nonfamily(value):
                value = copy.deepcopy(value)
                for key in ('family_name', 'profile_id', 'skill_taxonomy_path'):
                    value['pipeline'].pop(key, None)
                if budget_limits is not None:
                    for key in budget_limits:
                        value.pop(key, None)
                if proxy_mode is not None:
                    value['llm'].pop('proxy_mode', None)
                return value
            if nonfamily(config) != nonfamily(override):
                raise ValueError('B1 override must preserve all non-Family generation settings')
            from .family import FamilyRegistry, READY
            families = FamilyRegistry(self.root)
            refs = []
            for item in manifest['inputs']:
                row = families.by_id[item['source_id']]
                refs.append({'source_id':item['source_id'], 'sha256':item['source_sha256'],
                             'manifest':row['source_manifest'], 'manifest_sha256':row['source_manifest_sha256']})
            resolution = families.resolve(refs)
            if resolution['routing_status'] not in READY:
                raise ValueError('B1 Family routing unresolved')
            base = families.upstream()(domain_type=config['pipeline'].get('domain_type',''),
                                       taxonomy_path=config['pipeline'].get('skill_taxonomy_path',''))
            families.check_runtime(override, resolution, base=base)
            config = override
            bundle['case'] = dict(bundle['case'], generation_config=selected.relative_to(self.root).as_posix())
        if authorization is not None:
            gate_path = inside(self.root, authorization)
            gate = read(gate_path)
            admission = bundle['case'].get('execution_gate')
            admitted = read(inside(self.root, admission)) if admission else {}
            input_path = inside(self.root, condition['input_manifest'])
            if transport_grant is not None:
                proof = transport_grant.get('approval_evidence', {})
                request = gate.get('requested_generation', {})
                base = transport_grant.get('base_configuration', {})
                selected = {'path':bundle['case']['generation_config'],
                            'sha256':sha256(inside(self.root, bundle['case']['generation_config']))}
                if (transport_grant.get('authorization_status') != 'AUTHORIZED'
                        or proof != request.get('approval_evidence')
                        or not proof.get('path') or sha256(inside(self.root, proof['path'])) != proof.get('sha256')
                        or base.get('path') != self.cases.load(case_id)['case']['generation_config']
                        or sha256(inside(self.root, base['path'])) != base.get('sha256')
                        or transport_grant.get('configuration') != selected
                        or request.get('configuration') != selected['path']
                        or request.get('configuration_sha256') != selected['sha256']
                        or request.get('proxy_mode') != proxy_mode
                        or transport_grant.get('source_admission') != gate.get('source_admission')
                        or transport_grant.get('input_manifest_sha256') != gate.get('input_manifest_sha256')):
                    raise ValueError('Transport authorization or its user evidence changed')
            if budget_grant is not None:
                proof = budget_grant.get('approval_evidence', {})
                request = gate.get('requested_generation', {})
                base = budget_grant.get('base_configuration', {})
                if (budget_grant.get('authorization_status') != 'AUTHORIZED'
                        or proof != request.get('approval_evidence')
                        or not proof.get('path') or sha256(inside(self.root, proof['path'])) != proof.get('sha256')
                        or base.get('path') != self.cases.load(case_id)['case']['generation_config']
                        or sha256(inside(self.root, base['path'])) != base.get('sha256')
                        or any(request.get(k) != recorded.get('continuation_authorization', {}).get(
                            'budget_extension', {}).get('limits', budget_limits)[k] or config[k] != v
                               for k,v in budget_limits.items())):
                    raise ValueError('Fresh budget authorization or its user evidence changed')
            continuation = gate.get('continuation_authorization')
            if continuation is not None:
                request = gate.get('requested_generation', {})
                proof = continuation.get('approval_evidence', {})
                _, parent, prior, prior_config = self.resume_context(request.get('resume_from'))
                parent_gate = prior['case']['execution_gate']
                limits = {k:prior_config[k] for k in ('max_http_calls','max_observed_total_tokens')}
                extension = continuation.get('budget_extension')
                if extension is not None:
                    limits = {k:request.get(k) for k in limits}
                    expected = continuation_budget_record(self.root, parent, case_id,
                        request.get('run_id'), proof, limits)
                    if extension != expected:
                        raise ValueError('Continuation cumulative budget record differs from current approval')
                if (continuation.get('authorization_status') != 'AUTHORIZED'
                        or not proof.get('path') or proof != request.get('approval_evidence')
                        or sha256(inside(self.root, proof['path'])) != proof.get('sha256')
                        or continuation.get('parent_authorization') != {
                            'path':parent_gate, 'sha256':sha256(inside(self.root, parent_gate))}
                        or continuation.get('parent_configuration_sha256') != sha256(parent/'config.json')
                        or continuation.get('parent_input_manifest_sha256') != sha256(parent/'input_manifest.json')
                        or request.get('parent_manifest_sha256') != sha256(parent/'artifact_manifest.json')
                        or request.get('repeat') != 1
                        or request.get('case_id') != case_id or request.get('condition_id') != condition_id
                        or request.get('configuration') != prior['case']['generation_config']
                        or bundle['case']['generation_config'] != prior['case']['generation_config']
                        or request.get('configuration_sha256') != sha256(inside(self.root, prior['case']['generation_config']))
                        or any(request.get(k) != limits[k] or config[k] != prior_config[k] for k in limits)
                        or gate.get('task_id') != read(inside(self.root, parent_gate)).get('task_id')):
                    raise ValueError('B1 continuation must preserve its exact parent, sources, proof and cumulative limits')
                config.update(limits)
            if (gate.get('authorization_contract') != 'exact-generation-v1'
                    or gate.get('scope') != 'b1-clean-generation'
                    or gate.get('source_admission') != {'path':admission, 'sha256':sha256(inside(self.root, admission))}
                    or admitted.get('status') != 'PASS'
                    or gate.get('input_manifest_sha256') != sha256(input_path)
                    or gate.get('case_id') != case_id or condition.get('kind') != 'clean'):
                raise ValueError('B1 authorization must preserve the admitted case and exact Clean sources')
            bundle['case'] = dict(bundle['case'], execution_gate=gate_path.relative_to(self.root).as_posix())
        return bundle, condition, manifest, config

    def resume_context(self, run_id):
        from .artifacts import resolve_run
        from .family import FamilyRegistry
        identity, parent = resolve_run(self.root, run_id)
        invocation, saved = read(parent/'invocation.json'), read(parent/'case.json')
        artifacts = read(parent/'artifact_manifest.json')
        if (invocation.get('execution_kind') != 'official'
                or read(parent/'status.json').get('state') != 'FAILED'
                or not (parent/'bank_build.json').is_file()
                or not artifacts or any(sha256(inside(parent, p)) != h for p,h in artifacts.items())):
            raise ValueError('Intact failed official B1 parent required')
        gate = read(inside(self.root, saved['execution_gate']))
        request = gate.get('requested_generation', {})
        if (gate.get('status') != 'PASS' or gate.get('authorization_contract') != 'exact-generation-v1'
                or request.get('authorization_status') != 'AUTHORIZED'
                or request.get('run_id') != run_id or request.get('case_id') != identity['case_id']
                or request.get('condition_id') != identity['condition_id'] or request.get('repeat') != 1
                or request.get('configuration') != saved['generation_config']
                or request.get('configuration_sha256') != sha256(inside(self.root, saved['generation_config']))
                or any(request.get(k) != read(parent/'config.json')[k]
                       for k in ('max_http_calls','max_observed_total_tokens'))):
            raise ValueError('B1 parent exact generation authorization changed')
        bundle, _, manifest, config = self.resolve(identity['case_id'], identity['condition_id'],
            generation_config=saved['generation_config'], authorization=saved['execution_gate'])
        if bundle['case'] != saved:
            raise ValueError('B1 parent case differs from its admitted configuration')
        families = FamilyRegistry(self.root)
        normalized = []
        for value in (config, read(parent/'config.json')):
            value = dict(value, pipeline=dict(value['pipeline']))
            taxonomy = value['pipeline'].get('skill_taxonomy_path')
            if taxonomy:
                value['pipeline']['skill_taxonomy_path'] = sha256(families.path(taxonomy))
            normalized.append(value)
        def sources(value):
            return [(i['input_id'],i['source_id'],i['source_sha256'],i['sha256']) for i in value['inputs']]
        if normalized[0] != normalized[1] or sources(manifest) != sources(read(parent/'input_manifest.json')):
            raise ValueError('B1 parent generation settings or ordered sources changed')
        if (read(parent/'upstream_before.json') != read(parent/'upstream_after.json')
                or upstream_inventory(resolve_upstream(self.root)) != read(parent/'upstream_after.json')):
            raise ValueError('Upstream source changed; cannot resume')
        return identity, parent, bundle, read(parent/'config.json')

    def plan(self, case_id, condition_id, repeat=1):
        if type(repeat) is not int or repeat < 1: raise ValueError('repeat must be a positive integer')
        _, _, manifest, config = self.resolve(case_id, condition_id)
        upstream = resolve_upstream(self.root)
        width = 10 if case_path(self.root,case_id).parent == self.root/'cases/sgb' else 12
        target = generation_path(self.root, case_id, condition_id, 'r' + '0'*width)
        check_windows_run_path(target)
        return {'case_id':case_id, 'condition_id':condition_id, 'repeat':repeat,
                'input_count':len(manifest['inputs']), 'model':config['llm']['model'],
                'upstream_path':str(upstream),
                'output_pattern':target.parent.relative_to(self.root).as_posix()+'/<run_id>/'}

    def prepare(self, case_id, condition_id, run_id=None, fixture=False, bank_plan=None):
        planned = read(Path(bank_plan)) if bank_plan is not None and not isinstance(bank_plan, dict) else bank_plan
        bundle, condition, manifest, config = self.resolve(case_id, condition_id,
            generation_config=planned.get('generation_config') if planned else None,
            authorization=planned.get('authorization') if planned else None)
        bank = None
        if bank_plan is not None:
            from .skillbank import SkillBank
            bank = SkillBank(self.root)
            planned = read(Path(bank_plan)) if not isinstance(bank_plan, dict) else bank_plan
            run_id = run_id or planned['build_run']['run_id']
            expected = bank.plan({'task_key':planned['task_key'],'sources':planned['sources']},
                case_id,condition_id,run_id,family_mode=planned['family_mode'],
                force_generation=planned['force_generation'], generation_config=planned.get('generation_config'),
                authorization=planned.get('authorization'))
            if expected != planned:
                raise ValueError('Bank plan no longer matches inputs/config/code/prompt')
        width = 10 if case_path(self.root,case_id).parent == self.root/'cases/sgb' else 12
        run_id = run_id or 'r' + uuid.uuid4().hex[:width]
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', run_id): raise ValueError('Unsafe run_id')
        upstream = resolve_upstream(self.root)
        target = generation_path(self.root, case_id, condition_id, run_id)
        check_windows_run_path(target)
        from .artifacts import run_refs
        if any(r['run_id']==run_id for r in run_refs(self.root)):
            raise FileExistsError('Globally unique run_id already exists: ' + run_id)
        target.mkdir(parents=True, exist_ok=False)
        (target/'SkillBank').mkdir()
        (target/'inputs').mkdir()
        normalized = []
        for item in manifest['inputs']:
            src = inside(self.root, item['path'])
            dst = target/'inputs'/item['input_id']/src.name
            dst.parent.mkdir()
            shutil.copyfile(src, dst)
            if sha256(dst) != item['sha256']: raise ValueError('Input changed while snapshotting')
            normalized.append(dict(item, original_path=item['path'], path=dst.relative_to(target).as_posix(),
                                   execution_path=str(dst)))
        write(target/'input_manifest.json', dict(manifest, inputs=normalized))
        write(target/'sources.json', [self.cases.sources.sources[s] for s in bundle['case']['source_ids']])
        for name in ('case', 'rules', 'conditions'): write(target/(name+'.json'), bundle[name])
        write(target/'condition.json', condition)
        write(target/'config.json', config)
        # Store environment paths separately from reusable generation parameters.
        write(target/'environment.json', {'upstream_path':str(upstream)})
        write(target/'upstream_before.json', upstream_inventory(upstream))
        package = self.root/'src/degradation_lab'
        if package.is_dir(): shutil.copytree(package, target/'wrapper_snapshot/degradation_lab',
                                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        write(target/'wrapper_manifest.json', inventory(target/'wrapper_snapshot'))
        write(target/'invocation.json', {'started_at':utc(), 'case_id':case_id, 'condition_id':condition_id,
            'run_id':run_id, 'store_path':str(target/'SkillBank'), 'initial_store_entries':[],
            'real_generation':False, 'execution_kind':'fixture' if fixture else 'official'})
        write(target/'status.json', {'state':'PREPARED', 'real_generation':False, 'updated_at':utc()})
        if bank is not None:
            bank.attach_prepared(target, planned)
        return target

    def run(self, case_id, condition_id, run_id=None, resume_from=None, resume_budget=None, bank_plan=None, authorization=None):
        if authorization is not None and not resume_from:
            raise ValueError('Explicit continuation authorization requires resume_from')
        if resume_from and bank_plan is not None:
            raise ValueError('Continuation inherits recorded context; do not supply a fresh bank plan')
        if resume_from:
            from .artifacts import resolve_run
            identity, parent = resolve_run(self.root, resume_from)
            if (identity['case_id'], identity['condition_id']) != (case_id, condition_id):
                raise ValueError('Resume case/condition mismatch')
            bundle, config = {'case':read(parent/'case.json')}, read(parent/'config.json')
            validate_config(config)
            if authorization is not None:
                bundle, _, _, _ = self.resolve(case_id, condition_id,
                    generation_config=bundle['case']['generation_config'], authorization=authorization)
                if not read(inside(self.root, authorization)).get('continuation_authorization'):
                    raise ValueError('Explicit B1 continuation authorization required')
            for key, value in (resume_budget or {}).items():
                if key not in ('max_http_calls', 'max_observed_total_tokens') or type(value) is not int or value < config[key]:
                    raise ValueError('Resume budget must be an explicit nondecreasing integer limit')
                config[key] = value
        else:
            planned = read(Path(bank_plan)) if bank_plan is not None and not isinstance(bank_plan, dict) else bank_plan
            bundle, _, _, config = self.resolve(case_id, condition_id,
                generation_config=planned.get('generation_config') if planned else None,
                authorization=planned.get('authorization') if planned else None)
        gate_path = bundle['case'].get('execution_gate')
        if gate_path:
            gate = read(inside(self.root, gate_path))
            if gate.get('status') != 'PASS':
                raise RuntimeError('BLOCKED: execution gate has not passed: ' + gate_path)
            if gate.get('authorization_contract') == 'exact-generation-v1':
                request = gate.get('requested_generation', {})
                configuration = bundle['case']['generation_config']
                if (request.get('authorization_status') != 'AUTHORIZED'
                        or request.get('run_id') != run_id or request.get('case_id') != case_id
                        or request.get('condition_id') != condition_id
                        or request.get('configuration') != configuration
                        or request.get('configuration_sha256') != sha256(inside(self.root, configuration))
                        or any(request.get(k) != config[k] for k in ('max_http_calls','max_observed_total_tokens'))
                        or request.get('resume_from') != resume_from
                        or request.get('parent_manifest_sha256') != (sha256(parent/'artifact_manifest.json') if resume_from else None)):
                    raise RuntimeError('BLOCKED: exact generation identity/configuration/budget is not authorized')
        if not os.environ.get(config['credential_env']):
            raise RuntimeError('BLOCKED: set environment variable ' + config['credential_env'])
        if resume_from:
            from .resume import prepare_resume
            target = prepare_resume(self.root, resume_from, run_id, budget_overrides=resume_budget)
            if authorization is not None:
                write(target/'case.json', bundle['case'])
            if (parent/'bank_build.json').is_file():
                from .skillbank import SkillBank
                SkillBank(self.root).capture_continuation(target)
        else:
            target = (self.prepare(case_id, condition_id, run_id, bank_plan=bank_plan)
                      if bank_plan is not None else self.prepare(case_id, condition_id, run_id))
        from .adapter import execute
        try:
            code = execute(target)
        except Exception as e:
            # Setup failures precede the observer's finally block; retain them too.
            import traceback
            message = str(e).replace(os.environ[config['credential_env']], '[REDACTED]')
            write(target/'exception.json', {'type':type(e).__name__, 'message':message,
                'traceback':traceback.format_exc().replace(os.environ[config['credential_env']], '[REDACTED]')})
            write(target/'status.json', {'state':'FAILED', 'real_generation':False, 'updated_at':utc()})
            write(target/'upstream_after.json',upstream_inventory(Path(read(target/'environment.json')['upstream_path'])))
            write(target/'execution.json', {'exit_code':1, 'http_attempts':0, 'usage_totals':{},
                'missing_intermediates':['ingest','extract','compile','register'], 'setup_failed':True})
            write(target/'artifact_manifest.json',{p:h for p,h in inventory(target).items() if p!='artifact_manifest.json'})
            code=1
        # Small ledger; artifacts stay isolated and untracked by default.
        index = self.root/'results/run_index.jsonl'
        index.parent.mkdir(exist_ok=True)
        import json
        with index.open('a', encoding='utf-8') as f:
            f.write(json.dumps({'case_id':case_id, 'condition_id':condition_id, 'run_id':target.name,
                                'path':target.relative_to(self.root).as_posix(), 'exit_code':code,
                                'ended_at':utc()}, ensure_ascii=False)+'\n')
        return target, code
