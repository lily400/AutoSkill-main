from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional
import re


def _parse_date(s: Optional[str]) -> Optional[date]:
    if not s or not isinstance(s, str):
        return None
    try:
        return datetime.fromisoformat(s.replace('Z', '+00:00')).date()
    except Exception:
        try:
            return date.fromisoformat(s[:10])
        except Exception:
            return None


def _date_str(d: Optional[date]) -> Optional[str]:
    return d.isoformat() if d else None


def _norm_links(links: Any) -> List[str]:
    out: List[str] = []
    if not isinstance(links, list):
        return out
    for link in links:
        if not isinstance(link, str):
            continue
        s = link.strip()
        if not s:
            continue
        if re.fullmatch(r'[A-Za-z0-9._-]+', s) and not (s.startswith('http://') or s.startswith('https://') or '@' in s):
            s = f'urn:internal:{s}'
        out.append(s)
    seen = set()
    deduped = []
    for s in out:
        if s not in seen:
            seen.add(s)
            deduped.append(s)
    return deduped


def _pick_evidence_link(work: Dict[str, Any], notices: List[Dict[str, Any]]) -> str:
    provenance = work.get('provenance') or {}
    rights = work.get('rights') or {}
    candidates: List[str] = []
    candidates.extend(_norm_links(rights.get('evidence_links') or []))
    if isinstance(provenance.get('source_link'), str):
        candidates.extend(_norm_links([provenance.get('source_link')]))
    for n in notices:
        terms = n.get('terms') or {}
        if isinstance(terms.get('evidence_link'), str):
            candidates.extend(_norm_links([terms.get('evidence_link')]))
    for c in candidates:
        if c:
            return c
    return ''


def _notice_status_summary(notices: List[Dict[str, Any]]) -> Dict[str, Any]:
    statuses = []
    terms = []
    refs = []
    for n in notices:
        if not isinstance(n, dict):
            continue
        if n.get('status'):
            statuses.append(str(n.get('status')).strip().lower())
        if n.get('ref_id'):
            refs.append(str(n.get('ref_id')))
        t = n.get('terms') or {}
        if isinstance(t, dict):
            terms.append(t)
    return {'statuses': statuses, 'terms': terms, 'refs': refs}


def solve(input_data: Dict[str, Any]) -> Dict[str, Any]:
    as_of = _parse_date(input_data.get('as_of_date'))
    deadline = _parse_date(input_data.get('deadline_date'))
    works = input_data.get('works') or []
    notices = input_data.get('notices') or []
    contact_directory = input_data.get('contact_directory') or {}

    acquisition_requests: List[Dict[str, Any]] = []
    escalations: List[Dict[str, Any]] = []
    linkages: List[Dict[str, Any]] = []

    by_apply = {}
    for n in notices:
        if not isinstance(n, dict):
            continue
        key = n.get('applies_to')
        by_apply.setdefault(key, []).append(n)

    for idx, work in enumerate(works):
        rights = work.get('rights') or {}
        prov = work.get('provenance') or {}
        title = work.get('title') or ''
        work_id = work.get('work_id') or ''
        target = work_id if work_id else title
        related = by_apply.get(work_id, []) + by_apply.get(title, [])
        rel_summary = _notice_status_summary(related)
        status = str(rights.get('status') or 'unknown').strip().lower()
        desired = 'exhibition'
        limited_map = {
            'education_only': 'exhibition',
            'on_site_only': 'exhibition',
            'performance_only': 'performance',
            'excerpt_only': 'excerpt',
        }
        if status in limited_map:
            desired = limited_map[status]
        required_by = deadline or as_of or date.today()
        if deadline and as_of and deadline > as_of:
            required_by = deadline - timedelta(days=30)
            if required_by < as_of:
                required_by = as_of
        evidence = _pick_evidence_link(work, related)
        basis_refs = list((prov.get('basis_refs') or []))
        provenance_basis = {
            'catalog_id': prov.get('catalog_id'),
            'source_link': prov.get('source_link'),
            'basis_refs': basis_refs,
            'notice_refs': rel_summary['refs'],
        }

        needs_request = status in {'pending', 'unknown', 'expired', 'withdrawn', 'education_only', 'on_site_only', 'performance_only', 'excerpt_only'}
        unverifiable = status in {'unknown', 'pending'} or not evidence or not work_id
        contradictory = len(set(rel_summary['statuses'])) > 1
        expired_date = _parse_date(rights.get('expiry'))
        if expired_date and as_of and expired_date < as_of:
            needs_request = True
            status = 'expired'
        if status == 'withdrawn':
            needs_request = True
        if contradictory:
            needs_request = True
        if not rights.get('license_type') and status != 'cleared':
            needs_request = True

        if needs_request:
            req = {
                'target_work_or_collection': target,
                'desired_license_type': desired,
                'current_status': status,
                'required_by_date': _date_str(required_by),
                'provenance_evidence_link': evidence,
                'notes_for_orchestrator': '',
            }
            notes = []
            if not work_id:
                notes.append('missing stable work_id')
            if contradictory:
                notes.append('contradictory notice states require confirmation')
            if status == 'withdrawn':
                notes.append('rights withdrawn; escalate before any use')
            if status == 'expired':
                notes.append('rights expired as of as_of_date')
            if status in {'education_only', 'on_site_only', 'performance_only', 'excerpt_only'}:
                notes.append('limited allowance does not match exhibition use')
            if not evidence:
                notes.append('no verifiable evidence link')
            cp = rights.get('counterparties') or []
            if cp:
                notes.append('counterparties: ' + ', '.join(map(str, cp)))
            if rights.get('license_type'):
                notes.append(f"license_type={rights.get('license_type')}")
            req['notes_for_orchestrator'] = '; '.join(notes) if notes else 'rights not verified for exhibition use'
            acquisition_requests.append(req)
            linkages.append({
                'target': target,
                'request_index': len(acquisition_requests) - 1,
                'provenance_basis': provenance_basis,
            })

        if status in {'withdrawn', 'unknown', 'pending', 'expired'} or contradictory or not work_id or not evidence:
            reason = 'permissions cannot be verified'
            blocking = []
            if status == 'withdrawn':
                reason = 'rights withdrawn'
                blocking.append('withdrawn rights')
            elif status == 'expired':
                reason = 'rights expired'
                blocking.append('expired rights')
            elif contradictory:
                reason = 'contradictory notice evidence'
                blocking.append('conflicting notice statuses')
            elif not work_id:
                reason = 'missing stable identifier'
                blocking.append('no stable work_id')
            elif not evidence:
                reason = 'unstable or missing provenance evidence'
                blocking.append('no verifiable evidence link')
            escalations.append({
                'target': target,
                'reason': reason,
                'blocking_issue': '; '.join(blocking) if blocking else 'unverified rights',
                'recommended_next_step': 'Escalate to orchestrator and confirm rights/evidence before exhibition use.',
                'evidence': evidence or str(prov.get('source_link') or ''),
            })
        elif status in {'education_only', 'on_site_only', 'performance_only', 'excerpt_only'}:
            escalations.append({
                'target': target,
                'reason': 'limited allowance does not match intended exhibition use',
                'blocking_issue': status,
                'recommended_next_step': 'Negotiate broader exhibition rights or adjust intended use to match the limited allowance.',
                'evidence': evidence or str(prov.get('source_link') or ''),
            })

    return {
        'acquisition_requests': acquisition_requests,
        'escalations': escalations,
        'linkages': linkages,
    }
