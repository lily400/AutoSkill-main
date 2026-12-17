from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional


def _parse_date(s: Optional[str]) -> Optional[date]:
    if not s or not isinstance(s, str):
        return None
    try:
        return datetime.fromisoformat(s[:10]).date()
    except Exception:
        return None


def _fmt_date(d: Optional[date]) -> Optional[str]:
    return d.isoformat() if d else None


def _normalize_links(links: Any) -> List[str]:
    if not isinstance(links, list):
        return []
    out: List[str] = []
    seen = set()
    for item in links:
        if not isinstance(item, str):
            continue
        s = item.strip()
        if not s:
            continue
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def _stable_target(work: Dict[str, Any]) -> str:
    wid = (work.get('work_id') or '').strip() if isinstance(work.get('work_id'), str) else ''
    title = (work.get('title') or '').strip() if isinstance(work.get('title'), str) else ''
    if wid:
        return f"{wid} — {title}" if title else wid
    return title or 'unidentified work'


def _rights_blocking_status(status: str) -> bool:
    s = (status or '').strip().lower()
    return s in {
        'pending', 'unknown', 'expired', 'withdrawn', 'unverified',
        'education_only', 'on_site_only', 'performance_only', 'excerpt_only',
        'restricted', 'limited'
    }


def _should_escalate(work: Dict[str, Any], rights: Dict[str, Any], notices: List[Dict[str, Any]]) -> (bool, str, str, str):
    status = (rights.get('status') or '').strip().lower()
    links = _normalize_links(rights.get('evidence_links'))
    notes = (rights.get('notes') or '').strip()
    wid = (work.get('work_id') or '').strip() if isinstance(work.get('work_id'), str) else ''
    title = (work.get('title') or '').strip() if isinstance(work.get('title'), str) else ''

    if status == 'withdrawn':
        return True, 'Rights withdrawn.', 'withdrawn rights block exhibition use.', 'Escalate to Orchestrator; do not proceed until reinstated or replaced.'
    if status in {'unknown', 'unverified', 'pending'} and not links:
        return True, 'Permissions cannot be verified from current evidence.', 'missing verifiable evidence.', 'Request authoritative confirmation from rights holder / holder agent.'
    if status in {'education_only', 'on_site_only', 'performance_only', 'excerpt_only', 'restricted', 'limited'}:
        return True, 'Only limited allowances are recorded and they do not match intended exhibition use.', 'limited rights not sufficient for exhibition.', 'Escalate for scope clarification and negotiate broader clearance.'
    if not wid and not links and not notes:
        return True, 'Work lacks stable identifier and usable provenance evidence.', 'unstable provenance / unverifiable identity.', 'Request stable identifier or authoritative provenance record.'
    if notices:
        states = {str(n.get('status', '')).strip().lower() for n in notices}
        if len(states) > 1 and ('withdrawn' in states or 'correction' in states):
            return True, 'Contradictory or corrective notices detected.', 'conflicting acquisition notices.', 'Resolve notice conflict before treating rights as verified.'
    return False, '', '', ''


def solve(input_data: Dict[str, Any]) -> Dict[str, Any]:
    as_of = _parse_date(input_data.get('as_of_date'))
    deadline = _parse_date(input_data.get('deadline_date'))
    works = input_data.get('works') or []
    notices = input_data.get('notices') or []
    contact_directory = input_data.get('contact_directory') or {}

    acquisition_requests: List[Dict[str, Any]] = []
    escalations: List[Dict[str, Any]] = []
    linkages: List[Dict[str, Any]] = []

    notice_by_target: Dict[str, List[Dict[str, Any]]] = {}
    for n in notices:
        key = (n.get('applies_to') or '').strip() if isinstance(n.get('applies_to'), str) else ''
        if key:
            notice_by_target.setdefault(key, []).append(n)

    for work in works:
        rights = work.get('rights') or {}
        provenance = work.get('provenance') or {}
        status = (rights.get('status') or '').strip().lower()
        links = _normalize_links(rights.get('evidence_links'))
        counterparties = [c.strip() for c in (rights.get('counterparties') or []) if isinstance(c, str) and c.strip()]
        basis_refs = [b.strip() for b in (provenance.get('basis_refs') or []) if isinstance(b, str) and b.strip()]
        title = (work.get('title') or '').strip()
        wid = (work.get('work_id') or '').strip() if isinstance(work.get('work_id'), str) else ''
        target_key = wid or title
        target = _stable_target(work)

        associated_notices = notice_by_target.get(wid, []) + notice_by_target.get(title, [])
        escalate, reason, blocking_issue, next_step = _should_escalate(work, rights, associated_notices)

        if escalate:
            escalations.append({
                'target': target,
                'reason': reason,
                'blocking_issue': blocking_issue,
                'recommended_next_step': next_step,
                'evidence': links or [provenance.get('source_link')] if provenance.get('source_link') else []
            })

        if status != 'cleared' or escalate:
            req_type = rights.get('license_type') or 'exhibition'
            req = {
                'target_work_or_collection': target,
                'desired_license_type': req_type,
                'current_status': status or 'unknown',
                'required_by_date': _fmt_date(deadline),
                'provenance_evidence_link': links[0] if links else (provenance.get('source_link') or None),
                'notes_for_orchestrator': '; '.join([p for p in [
                    f"Counterparties: {', '.join(counterparties)}" if counterparties else '',
                    f"Catalog ID: {provenance.get('catalog_id')}" if provenance.get('catalog_id') else '',
                    f"Basis refs: {', '.join(basis_refs)}" if basis_refs else '',
                    f"As of: {_fmt_date(as_of)}" if as_of else '',
                    f"Rights notes: {rights.get('notes')}" if rights.get('notes') else '',
                ] if p]) or 'Acquire/confirm exhibition permissions and evidence.'
            }
            acquisition_requests.append(req)
            linkages.append({
                'target': target,
                'request_index': len(acquisition_requests) - 1,
                'provenance_basis': {
                    'catalog_id': provenance.get('catalog_id'),
                    'source_link': provenance.get('source_link'),
                    'basis_refs': basis_refs,
                    'notice_refs': [n.get('ref_id') for n in associated_notices if n.get('ref_id')],
                }
            })

    return {
        'acquisition_requests': acquisition_requests,
        'escalations': escalations,
        'linkages': linkages,
    }
