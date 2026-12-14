"""Rule retention experiment: source anchors, exact deduplication and rendering.

Pure integrity operations are carried forward from the reviewed rule_ir.py prototype.
Extraction-time checks receive only the visible excerpt, never the review reference.
"""
from copy import deepcopy
import hashlib
import json
import re

FIELDS = ('entity', 'attribute', 'value', 'polarity', 'condition', 'exception', 'scope')
CORE = FIELDS[:4]


class RuleError(ValueError):
    pass


def stable(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def semantic_key(rule):
    fields = deepcopy(rule['fields'])
    for slot in fields.values():
        slot.pop('evidence_ids', None)
    return stable([rule['provenance']['window_sha256'], fields])


def reconcile(rules):
    """Collapse only exact duplicates and retain all of their evidence."""
    kept, seen = {}, {}
    for rule in rules:
        key = semantic_key(rule)
        namespace, fields = json.loads(key)
        family = stable([namespace, {k: v for k, v in fields.items() if k not in ('value', 'polarity')}])
        if family in seen and seen[family] != key:
            raise RuleError('conflicting same-scope rule records')
        seen[family] = key
        if key not in kept:
            current = kept[key] = deepcopy(rule)
            current['member_rule_ids'] = [rule['rule_id']]
            continue
        current = kept[key]
        current['member_rule_ids'].append(rule['rule_id'])
        evidence = {ev['id']: ev for ev in current['evidence'] + rule['evidence']}
        current['evidence'] = list(evidence.values())
        for field in FIELDS:
            left, right = current['fields'][field], rule['fields'][field]
            if left['state'] == 'STATED':
                left['evidence_ids'] = sorted(set(left['evidence_ids'] + right['evidence_ids']))
    return list(kept.values())


def require_coverage(before, survivors):
    if {semantic_key(r) for r in before} != {semantic_key(r) for r in survivors}:
        raise RuleError('unique rule missing or added after extraction')


def _literal(value, text):
    left = r'(?<!\w)' if value[0].isalnum() or value[0] == '_' else ''
    right = r'(?!\w)' if value[-1].isalnum() or value[-1] == '_' else ''
    return re.search(left + re.escape(value) + right, text) is not None


def _source_spans(excerpt, quotes):
    if not isinstance(quotes, list) or not quotes:
        raise RuleError('no source quotes')
    tokens = list(re.finditer(r'\S+', excerpt))
    compact = ' '.join(m.group() for m in tokens)
    offsets = []
    for match in tokens:
        offsets.extend(range(match.start(), match.end()))
        offsets.append(match.end())
    result = []
    for raw in quotes:
        if not isinstance(raw, str) or not raw.strip():
            raise RuleError('empty source quote')
        quote = ' '.join(raw.split())
        pos = compact.find(quote)
        if pos < 0 or compact.find(quote, pos + 1) >= 0:
            raise RuleError('source quote absent or ambiguous')
        first, last = offsets[pos], offsets[pos + len(quote) - 1] + 1
        result.append({'id': f'span-{first}-{last}', 'start': first, 'end': last, 'text': excerpt[first:last]})
    return result


def _admit(raw, number, excerpt, window_sha):
    if not isinstance(raw, dict) or set(raw) != {'fields', 'quotes'}:
        raise RuleError('expected fields and quotes')
    slots = raw['fields']
    if not isinstance(slots, dict) or set(slots) - set(FIELDS):
        raise RuleError('invalid rule fields')
    if any(k not in slots or not isinstance(slots[k], dict) or slots[k].get('state') != 'STATED'
           for k in CORE):
        raise RuleError('unresolved core proposition')
    spans = _source_spans(excerpt, raw['quotes'])
    fields = {}
    for field in FIELDS:
        if field not in slots:
            fields[field] = {'state': 'ABSENT'}
            continue
        slot = slots[field]
        if not isinstance(slot, dict):
            raise RuleError('invalid slot')
        state = slot.get('state')
        if state in ('UNKNOWN', 'NOT_APPLICABLE') and set(slot) == {'state'}:
            fields[field] = {'state': state}
            continue
        if state != 'STATED' or set(slot) != {'state', 'value', 'cite'}:
            raise RuleError('non-stated slot cannot assert a value')
        links = slot['cite']
        if not isinstance(links, list) or not links or any(type(i) is not int or not 1 <= i <= len(spans) for i in links):
            raise RuleError('invalid evidence links')
        value = slot['value']
        values = value if isinstance(value, list) else [value]
        if not values or any(not isinstance(v, str) or not v.strip() for v in values):
            raise RuleError('slot must preserve a nonempty source phrase or list')
        evidence = [spans[i - 1] for i in links]
        text = [' '.join(ev['text'].split()) for ev in evidence]
        if field == 'polarity':
            if not isinstance(value, str) or value not in ('AFFIRMED', 'NEGATED'):
                raise RuleError('invalid polarity')
        elif any(not any(_literal(' '.join(v.split()), e) for e in text) for v in values):
            raise RuleError('asserted phrase lacks literal evidence')
        parsed = [' '.join(v.split()) for v in values]
        fields[field] = {'state': state, 'value': parsed if isinstance(value, list) else parsed[0],
                         'evidence_ids': sorted({ev['id'] for ev in evidence})}
    # Requiring a shared local quote prevents joining completely unrelated citations.
    # Nearby words still need an independent entailment judgement.
    if not set.intersection(*(set(fields[k]['evidence_ids']) for k in CORE)):
        raise RuleError('core relation has no shared source quote')
    return {'rule_id': f'rule-{number:03d}', 'fields': fields,
            'provenance': {'window_sha256': window_sha, 'offset_unit': 'Unicode code points'},
            'evidence': list({span['id']: span for span in spans}.values())}


def check_rules(raw_rules, excerpt):
    if not isinstance(raw_rules, list):
        raise RuleError('expected an array of proposed rules')
    window_sha = hashlib.sha256(excerpt.encode('utf-8')).hexdigest()
    rules, abstentions = [], []
    for number, raw in enumerate(raw_rules, 1):
        try:
            rules.append(_admit(raw, number, excerpt, window_sha))
        except RuleError as error:
            abstentions.append({'number': number, 'reason': str(error)})
    try:
        survivors = reconcile(rules)
        require_coverage(rules, survivors)
    except RuleError as error:
        return [], {'proposed': len(raw_rules), 'admitted': 0, 'status': 'ABSTAIN_CONFLICT',
                    'reason': str(error), 'abstentions': abstentions}
    return survivors, {'proposed': len(raw_rules), 'admitted': len(survivors),
                       'status': 'LEXICALLY_LINKED' if survivors else 'ABSTAIN_NO_SUPPORTED_RECORD',
                       'abstentions': abstentions, 'source_rule_recall': None}


def render_rules(rules):
    """Keep source quotes in the evidence sidecar, not as extra skill claims."""
    if not rules:
        return ''
    blocks = ['## Source-linked rules']
    for rule in rules:
        lines = [f"### {rule['rule_id']}"]
        for field, slot in rule['fields'].items():
            if slot['state'] == 'ABSENT':
                continue
            value = stable(slot['value']) if slot['state'] == 'STATED' else slot['state']
            links = ' [' + ', '.join(slot['evidence_ids']) + ']' if 'evidence_ids' in slot else ''
            lines.append(f'- {field}: {value}{links}')
        blocks.append('\n'.join(lines))
    return '\n\n'.join(blocks)


def verify_rendered(markdown, rules):
    section = render_rules(rules)
    if section and (markdown.count('## Source-linked rules\n') != 1 or not markdown.rstrip().endswith(section)):
        raise RuleError('rule projection changed in the final Skill')
