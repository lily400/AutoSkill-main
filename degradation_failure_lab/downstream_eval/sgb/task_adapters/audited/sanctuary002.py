"""Sanctuary binding to the existing isolated JSON scorer and paired pilot."""
from pathlib import Path

from degradation_lab.catalog import CaseManager
from degradation_lab.evaluation import validate_evaluation
from degradation_lab.io import inside, read, sha256, write
from . import fla
from .common import LAB, bind, native_trial

TASK_ID = 'sanctuary_endgame_scheduler_002'
CASE_ID = 'case003_san'
TASK = LAB / 'downstream_eval/tasks/sgb/audited' / TASK_ID
GATE = LAB / 'data/manifests/sgb/gates/t-febd929cffec.json'
SETUP = 'import math\nimport numpy as np\nfrom collections import defaultdict, deque'


def verify_assets():
    manifest = fla.verify_assets(TASK)
    source = manifest['source_document']
    if sha256(LAB / source['path']) != source['sha256']:
        raise ValueError('Sanctuary source document changed')
    if sha256(LAB / source['manifest']) != source['manifest_sha256']:
        raise ValueError('Sanctuary source identity changed')
    original = LAB / manifest['original_task']
    for local, released in [('instruction.md', 'instruction.md'), ('task.original.toml', 'task.toml'),
                            ('oracle/eval.py', 'tests/eval.py'), ('oracle/testcases.json', 'tests/testcases.json')]:
        if sha256(TASK / local) != sha256(original / released):
            raise ValueError('Released Sanctuary asset differs: ' + local)
    manager = CaseManager(LAB)
    case = manager.load(CASE_ID)
    _, inputs = manager.condition(case, 'clean')
    if len(inputs['inputs']) != 1 or inputs['inputs'][0]['sha256'] != source['sha256']:
        raise ValueError('Sanctuary clean input binding differs')
    return manifest


def score(submission, output, *, expected_sha256=None):
    verify_assets()
    return fla.score(submission, output, expected_sha256=expected_sha256, task=TASK,
                     task_id=TASK_ID, expected_tests=8, setup_code=SETUP)


def check_review(generator, *, root=None):
    root = Path(root or LAB).resolve()
    path = root / f'evaluations/{CASE_ID}/clean/{generator}/pre_downstream.json'
    review = validate_evaluation(root, read(path))
    if (review['case_id'], review['condition_id'], review['run_id']) != (CASE_ID, 'clean', generator):
        raise ValueError('Review does not belong to the requested Task003 generation')
    rules = {r['rule_id'] for r in CaseManager(root).load(CASE_ID)['rules']['rules']}
    records = [r for r in review['records'] if r['judgment_scope'] == 'rule_preservation']
    if (not review['reviewer'].strip() or review['reviewer'].strip() == 'pending'
            or {r['rule_id'] for r in records} != rules or len(records) != len(rules)
            or any(r['status'] == 'unreviewed' for r in review['records'])):
        raise RuntimeError('BLOCKED: every target rule needs a completed review, regardless of its verdict')
    for record in review['records']:
        omitted = 'rule_omission' in record['error_types']
        if not record['notes'].strip():
            raise RuntimeError('BLOCKED: completed review needs evidence rationale')
        if omitted:
            if record['status'] == 'correct':
                raise ValueError('A correct rule cannot also be a confirmed rule omission')
            # A negative finding has no nonexistent body anchor. Bind the human
            # inspection scope / final-package inventory through existing provenance.
            if not review['provenance']:
                raise RuntimeError('BLOCKED: omission review needs hash-bound inspection provenance')
        elif record['status'] != 'uncertain' and (not record['skill_ids']
                or not record['generated_evidence'] or not record['trace_refs']):
            raise RuntimeError('BLOCKED: a body judgment needs mapped evidence; use rule_omission for absence')
    return path


def review_findings(review):
    """Use the existing enum: confirmed omission = incorrect + rule_omission."""
    return [{'rule_id': r['rule_id'], 'judgment_scope': r['judgment_scope'],
             'status': r['status'], 'semantic_finding': 'omitted'
                if r['status'] == 'incorrect' and 'rule_omission' in r['error_types'] else r['status'],
             'error_types': r['error_types'], 'notes': r['notes']} for r in review['records']]



def _b1_path(root, experiment):
    from degradation_lab.skillbank import checked_id
    checked_id(experiment)
    return Path(root) / 'data/manifests/sgb/b1/downstream_authorizations' / TASK_ID / (experiment + '.json')


def _approval(root, reference):
    path = inside(root, reference['path'])
    if sha256(path) != reference.get('sha256'):
        raise RuntimeError('BLOCKED: B1 approval provenance is absent or changed')
    return {'path': path.relative_to(Path(root).resolve()).as_posix(), 'sha256': sha256(path)}


def _b1_expected(root, task, generator, experiment, binding_id, approval_evidence):
    from degradation_lab.artifacts import resolve_run
    from degradation_lab.runner import ExperimentRunner
    from degradation_lab.skillbank import SkillBank, checked_id
    from downstream_eval.sgb.pilot import load_binding
    root = Path(root).resolve()
    checked_id(generator); checked_id(binding_id); _b1_path(root, experiment)
    if (task != load_binding(root, TASK_ID) or task['task_id'] != TASK_ID
            or task['case_id'] != CASE_ID
            or task['conditions'] != {'NoSkill1':'NoSkill', 'CleanSkill1':'CleanSkill'}):
        raise ValueError('Sanctuary B1 task identity or paired conditions differ')
    bank = SkillBank(root)
    binding = bank.binding(binding_id, task_key=task['task_key'])
    if (binding['generator_run_id'] != generator or binding['generator_case_id'] != CASE_ID
            or binding['condition_id'] != 'clean' or binding['accept_legacy']):
        raise ValueError('Sanctuary B1 needs a matching new Clean snapshot binding')
    _, run = resolve_run(root, generator)
    saved = read(run / 'case.json')
    engine = ExperimentRunner(root)
    resolved, _, _, config = engine.resolve(CASE_ID, 'clean',
        generation_config=saved['generation_config'], authorization=saved['execution_gate'])
    generation_path = inside(root, saved['execution_gate'])
    generation = read(generation_path); request = generation['requested_generation']
    if (generation.get('status') != 'PASS' or generation.get('task_id') != TASK_ID
            or generation.get('scope') != 'b1-clean-generation'
            or request.get('authorization_status') != 'AUTHORIZED'
            or request.get('run_id') != generator or request.get('case_id') != CASE_ID
            or request.get('condition_id') != 'clean' or request.get('repeat') != 1
            or request.get('configuration') != saved['generation_config']
            or request.get('configuration_sha256') != sha256(inside(root, saved['generation_config']))
            or any(request.get(k) != config[k] for k in ('max_http_calls','max_observed_total_tokens'))):
        raise RuntimeError('BLOCKED: Sanctuary B1 exact generation authorization differs')
    continuation = {}
    if request.get('resume_from') or (run / 'resume.json').exists():
        if (not request.get('resume_from') or not (run / 'resume.json').is_file()
                or not generation.get('continuation_authorization') or resolved.get('case') != saved):
            raise RuntimeError('BLOCKED: Sanctuary B1 continuation provenance is incomplete')
        _, parent, _, parent_config = engine.resume_context(request['resume_from'])
        resume = read(run / 'resume.json')
        verified, source_set, recipe = bank._run_recipe(generator)
        payload = bank.snapshot(binding['snapshot_id'])['payload']
        lineage = verified[4]
        prior = read(parent / 'execution.json')
        prior_attempts = prior.get('cumulative_http_attempts', prior['http_attempts'])
        prior_usage = prior.get('cumulative_usage_totals', prior['usage_totals'])
        limits = {k:parent_config[k] for k in ('max_http_calls','max_observed_total_tokens')}
        if (resume.get('parent_run_id') != request['resume_from']
                or resume.get('parent_manifest_sha256') != sha256(parent / 'artifact_manifest.json')
                or request.get('parent_manifest_sha256') != resume['parent_manifest_sha256']
                or resume.get('prior_http_attempts') != prior_attempts
                or resume.get('prior_usage_totals') != prior_usage
                or resume.get('budget_before') != limits or resume.get('budget_after') != limits
                or any(config[k] != v for k,v in limits.items())
                or source_set['source_set_id'] != binding['source_set_id']
                or recipe != payload['recipe'] or recipe['recipe_id'] != binding['recipe_id']
                or recipe['conditions']['initial_store'] != {
                    'kind':'resume_checkpoint','parent_run_id':request['resume_from'],
                    'parent_manifest_sha256':resume['parent_manifest_sha256']}
                or payload['build_run'].get('independent_generation') is not False
                or payload['build_run']['run_id'] != generator
                or payload['build_run']['lineage'] != lineage
                or len(lineage) < 2 or lineage[0]['run_id'] != generator
                or lineage[1]['run_id'] != request['resume_from']
                or lineage[1]['manifest_sha256'] != resume['parent_manifest_sha256']):
            raise RuntimeError('BLOCKED: Sanctuary B1 continuation snapshot, lineage or cumulative budget differs')
        continuation = {'independent_generation':False, 'generation_lineage':lineage,
            'generation_continuation':{'parent_run_id':request['resume_from'],
                'parent_manifest_sha256':resume['parent_manifest_sha256'],
                'cumulative_limits':limits,'inherited_http_attempts':prior_attempts,
                'inherited_usage_totals':prior_usage}}
    template_path = inside(root, task['profile_template']); template = read(template_path)
    protocol_path = root / 'configs/sgb/clean_pair_protocol.json'; protocol = read(protocol_path)
    if (template['budget']['max_requests'] != 6 or template['budget']['num_retries'] != 0
            or protocol['conditions'] != task['conditions'] or protocol['repeats_per_arm'] != 1
            or any(template[k] != protocol[k] for k in ('model','budget'))):
        raise RuntimeError('BLOCKED: Sanctuary B1 must preserve the formal 6+6 paired protocol')
    review = check_review(generator, root=root)
    return {'schema_version':1, 'authorization_contract':'sanctuary-b1-downstream-v1',
        'status':'PASS', 'authorization_status':'AUTHORIZED', 'task_id':TASK_ID,
        'task_key':task['task_key'], 'case_id':CASE_ID, 'generator_run_id':generator,
        'experiment_id':experiment, 'binding_id':binding_id, 'snapshot_id':binding['snapshot_id'],
        'recipe_id':binding['recipe_id'], 'source_set_id':binding['source_set_id'],
        'classification_version':binding['classification_version'],
        'task_config_sha256':sha256(root / 'configs/tasks/sgb' / (TASK_ID + '.json')),
        'conditions':task['conditions'], 'repeats_per_arm':1, 'per_arm_http_limit':6, 'max_http_calls':12,
        'profile_template':task['profile_template'], 'profile_sha256':sha256(template_path),
        'protocol_sha256':sha256(protocol_path),
        'quality_review':{'path':review.relative_to(root).as_posix(), 'sha256':sha256(review)},
        'generation_authorization':{'path':generation_path.relative_to(root).as_posix(), 'sha256':sha256(generation_path)},
        'source_admission':generation['source_admission'],
        'generation_approval_evidence':_approval(root, request['approval_evidence']),
        'approval_evidence':_approval(root, approval_evidence), **continuation}


def authorize_b1(root, task, generator, experiment, binding_id, approval_evidence, approve=False):
    """Preview or create one immutable B1 grant; never execute an Agent or reset a ledger."""
    import json
    from degradation_lab.io import utc
    root = Path(root).resolve(); path = _b1_path(root, experiment)
    expected = _b1_expected(root, task, generator, experiment, binding_id, approval_evidence)
    if path.exists():
        saved = read(path)
        if not saved.get('authorized_at') or {k:v for k,v in saved.items() if k!='authorized_at'} != expected:
            raise RuntimeError('BLOCKED: immutable Sanctuary B1 grant differs from current evidence')
    elif approve:
        if (root / 'runs/eval/sgb' / TASK_ID / experiment).exists():
            raise RuntimeError('BLOCKED: authorize a new experiment before preparation')
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('x', encoding='utf-8', newline='\n') as stream:
            stream.write(json.dumps(dict(expected, authorized_at=utc()), ensure_ascii=False, indent=2) + '\n')
    else:
        return {'status':'PREVIEW', 'path':path.relative_to(root).as_posix(), 'grant':expected}
    return {'status':'AUTHORIZED', 'path':path.relative_to(root).as_posix(), 'sha256':sha256(path),
            'binding_id':binding_id, 'snapshot_id':expected['snapshot_id']}


def _b1_reference(root, task, generator, experiment, binding_id):
    path = _b1_path(root, experiment)
    grant = read(path)
    result = authorize_b1(root, task, generator, experiment, binding_id, grant['approval_evidence'])
    return {'path':result['path'], 'sha256':result['sha256']}, grant


def check_authorization(phase, generator='sn3g001', experiment='sn3e001', *, binding_id=None, output=None):
    """Check explicit approval; this function never grants it or changes a ledger."""
    if binding_id is not None:
        from downstream_eval.sgb.pilot import load_binding
        root = Path(LAB).resolve()
        expected_output = root / 'runs/eval/sgb' / TASK_ID / experiment
        output = Path(output or expected_output).resolve()
        if phase != 'downstream' or output != expected_output:
            raise ValueError('Sanctuary B1 authorization needs its exact downstream output')
        reference, grant = _b1_reference(root, load_binding(root, TASK_ID), generator, experiment, binding_id)
        profile = read(output / 'profile.json')
        frozen = read(output / 'execution_manifest.json')
        if (profile.get('sanctuary_b1_authorization') != reference
                or profile.get('bank_binding_id') != binding_id
                or profile.get('snapshot_id') != grant['snapshot_id']
                or profile.get('generator_run_id') != generator or profile.get('experiment_id') != experiment
                or profile.get('task_id') != TASK_ID or profile.get('conditions') != grant['conditions']
                or profile.get('hard_http_budget',{}).get('per_arm_limit') != 6
                or profile.get('hard_http_budget',{}).get('global_limit') != 12
                or frozen.get((output / 'profile.json').relative_to(root).as_posix()) != sha256(output / 'profile.json')):
            raise RuntimeError('BLOCKED: prepared Sanctuary B1 profile or frozen grant reference differs')
        return {'status':'AUTHORIZED', 'phase':phase, 'generator':generator, 'experiment':experiment,
                'binding_id':binding_id, 'snapshot_id':grant['snapshot_id']}
    gate = read(GATE)
    if gate.get('status') != 'PASS':
        raise RuntimeError('BLOCKED: Task003 generation budget has not been authorized')
    requested = gate['requested_generation']
    if (requested['run_id'] != generator or requested.get('case_id') != CASE_ID
            or requested.get('condition_id') != 'clean' or requested.get('repeat') != 1
            or requested.get('authorization_status') != 'AUTHORIZED'
            or requested['configuration_sha256'] != sha256(LAB / requested['configuration'])):
        raise RuntimeError('BLOCKED: generation identity/configuration authorization is incomplete')
    config = read(LAB / requested['configuration'])
    if any(requested[k] != config[k] for k in ('max_http_calls', 'max_observed_total_tokens')):
        raise RuntimeError('BLOCKED: generation ceilings differ from the authorized configuration')
    approval = requested.get('approval_evidence', {})
    if not approval.get('file') or sha256(inside(LAB, approval['file'])) != approval.get('sha256'):
        raise RuntimeError('BLOCKED: generation approval provenance is absent or changed')
    if phase == 'downstream':
        approved = gate['downstream']
        if (approved.get('status') != 'PASS' or approved.get('authorization_status') != 'AUTHORIZED'
                or approved['generator_run_id'] != generator or approved['experiment_id'] != experiment
                or approved['profile_sha256'] != sha256(LAB / approved['profile_template'])):
            raise RuntimeError('BLOCKED: this exact paired downstream budget has not been authorized')
        profile = read(LAB / approved['profile_template'])
        if (approved['max_http_calls'] != 2 * profile['budget']['max_requests']
                or approved['conditions'] != {'NoSkill1': 'NoSkill', 'CleanSkill1': 'CleanSkill'}
                or approved['repeats_per_arm'] != 1):
            raise RuntimeError('BLOCKED: paired protocol or HTTP ceiling differs from authorization')
        approval = approved.get('approval_evidence', {})
        if not approval.get('file') or sha256(inside(LAB, approval['file'])) != approval.get('sha256'):
            raise RuntimeError('BLOCKED: downstream approval provenance is absent or changed')
        if approved.get('quality_review_sha256') != sha256(check_review(generator)):
            raise RuntimeError('BLOCKED: downstream authorization must bind the reviewed upstream quality file')
    return {'status': 'AUTHORIZED', 'phase': phase, 'generator': generator, 'experiment': experiment}


execution_config, _configure, grade_export, _paid_batch = bind(TASK_ID, score, verify_assets)


def configure(output, label, mode, config):
    output = Path(output)
    profile = read(output / 'profile.json')
    if profile.get('bank_binding_id'):
        from downstream_eval.sgb.pilot import load_binding
        reference, _ = _b1_reference(LAB, load_binding(LAB, TASK_ID), profile['generator_run_id'],
                                    profile['experiment_id'], profile['bank_binding_id'])
        if profile.get('sanctuary_b1_authorization') != reference:
            if (profile.get('sanctuary_b1_authorization') or (output / 'execution_manifest.json').exists()
                    or (output / 'batch.started').exists()):
                raise RuntimeError('BLOCKED: prepared Sanctuary B1 grant reference cannot be replaced')
            profile['sanctuary_b1_authorization'] = reference
            write(output / 'profile.json', profile)
    return _configure(output, label, mode, config)


def paid_batch(output):
    profile = read(Path(output) / 'profile.json')
    check_authorization('downstream', profile['generator_run_id'], profile['experiment_id'],
        **({'binding_id':profile['bank_binding_id'], 'output':output} if profile.get('bank_binding_id') else {}))
    return _paid_batch(output)
