from __future__ import annotations

from datetime import date, timedelta, datetime
from typing import Any, Dict, List, Optional


def _parse_iso_date(s: Optional[str]) -> Optional[date]:
    if not s or not isinstance(s, str):
        return None
    try:
        return date.fromisoformat(s[:10])
    except Exception:
        return None


def _fmt_date(d: Optional[date]) -> Optional[str]:
    return d.isoformat() if d else None


def _normalize_links(links: Any) -> List[str]:
    if not isinstance(links, list):
        return []
    out: List[str] = []
    seen = set()
    for raw in links:
        if not isinstance(raw, str):
            continue
        link = raw.strip()
        if not link:
            continue
        if link in seen:
            continue
        seen.add(link)
        out.append(link)
    return out


def _pick_evidence_link(work: Dict[str, Any], notice: Optional[Dict[str, Any]]) -> Optional[str]:
    # Prefer explicit notice evidence, then work-level evidence links, then provenance source link.
    if notice:
        terms = notice.get('terms') or {}
        link = terms.get('evidence_link')
        if isinstance(link, str) and link.strip():
            return link.strip()
    rights = work.get('rights') or {}
    ev = _normalize_links(rights.get('evidence_links'))
    if ev:
        return ev[0]
    prov = work.get('provenance') or {}
    src = prov.get('source_link')
    if isinstance(src, str) and src.strip():
        return src.strip()
    return None


def _contact_hint(work: Dict[str, Any], contact_directory: Dict[str, Any]) -> List[str]:
    hints: List[str] = []
    rights = work.get('rights') or {}
    for party in rights.get('counterparties') or []:
        if not isinstance(party, str):
            continue
        p = party.strip()
        if not p:
            continue
        if '@' in p:
            hints.append(p)
            continue
        if p in contact_directory:
            c = contact_directory[p]
            if isinstance(c, str) and c.strip():
                hints.append(c.strip())
            else:
                hints.append(p)
        else:
            hints.append(p)
    # de-dup
    out = []
    seen = set()
    for x in hints:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


def _choose_notice(works: Dict[str, Any], notices: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    # Prefer authoritative acquisition notices over older/historic sheets.
    work_id = works.get('work_id')
    title = works.get('title')
    applicable = []
    for n in notices:
        applies = n.get('applies_to')
        if applies and (applies == work_id or applies == title):
            applicable.append(n)
    if not applicable:
        return None
    status_priority = {'acquired': 3, 'initiated': 2, 'correction': 1, 'withdrawn': 0}
    applicable.sort(key=lambda n: status_priority.get(str(n.get('status') or '').lower(), -1), reverse=True)
    return applicable[0]


def solve(input_data):
    as_of = _parse_iso_date(input_data.get('as_of_date'))
    deadline = _parse_iso_date(input_data.get('deadline_date'))
    works = input_data.get('works') or []
    notices = input_data.get('notices') or []
    contact_directory = input_data.get('contact_directory') or {}

    acquisition_requests: List[Dict[str, Any]] = []
    escalations: List[Dict[str, Any]] = []
    linkages: List[Dict[str, Any]] = []

    limited_status_to_license = {
        'education_only': 'exhibition',
        'on_site_only': 'exhibition',
        'performance_only': 'performance',
        'excerpt_only': 'exhibition',
    }

    requestable_statuses = {
        'pending', 'unknown', 'expired', 'withdrawn', '', None,
        'unverified', 'not verified', 'absent', 'missing'
    }

    for work in works:
        rights = work.get('rights') or {}
        prov = work.get('provenance') or {}
        status_raw = rights.get('status')
        status = str(status_raw).strip().lower() if isinstance(status_raw, str) else status_raw
        work_id = work.get('work_id') or ''
        title = work.get('title') or ''

        notice = _choose_notice(work, notices)
        notice_status = str((notice or {}).get('status') or '').lower() if notice else ''
        notice_terms = (notice or {}).get('terms') or {}

        stable_id_missing = not isinstance(work_id, str) or not work_id.strip()
        unstable_provenance = False
        source_link = prov.get('source_link')
        if source_link and isinstance(source_link, str):
            s = source_link.strip()
            if not (s.startswith('http://') or s.startswith('https://') or s.startswith('doi:') or s.startswith('urn:')):
                unstable_provenance = True
        elif not source_link:
            unstable_provenance = True

        evidence_link = _pick_evidence_link(work, notice)
        if not evidence_link:
            unstable_provenance = True

        expiry = _parse_iso_date(rights.get('expiry'))
        expired_by_date = bool(expiry and as_of and expiry < as_of)

        limited_license = limited_status_to_license.get(status)
        desired_license_type = notice_terms.get('license_type') or rights.get('license_type') or ('exhibition' if limited_license != 'performance' else 'performance')
        current_status = status_raw if isinstance(status_raw, str) and status_raw else 'unknown'

        requires_request = False
        escalation_reasons: List[str] = []
        blocking_issue: List[str] = []

        if stable_id_missing:
            escalation_reasons.append('missing stable identifier')
        if unstable_provenance:
            escalation_reasons.append('unstable or missing provenance evidence')
        if status in requestable_statuses or expired_by_date:
            requires_request = True
        if status in limited_status_to_license:
            requires_request = True
            if limited_license and limited_license != 'exhibition':
                blocking_issue.append(f'only {status} allowance; intended use requires exhibition rights')
            if status == 'performance_only':
                blocking_issue.append('performance-only allowance does not cover exhibition use')
        if status == 'withdrawn' or notice_status == 'withdrawn':
            escalation_reasons.append('rights withdrawn')
            blocking_issue.append('withdrawn rights block exhibition use')
            requires_request = True
        if status == 'expired' or expired_by_date:
            escalation_reasons.append('rights expired')
        if status == 'pending' or status == 'unknown' or status is None:
            escalation_reasons.append('permissions not verified')
        if notice and notice_status == 'correction' and not notice_terms:
            escalation_reasons.append('correction notice without clear terms')
        if not notice and status not in {'cleared'}:
            escalation_reasons.append('no authoritative acquisition notice found')

        if requires_request and status != 'cleared':
            req = {
                'target_work_or_collection': title or work_id or 'unknown work',
                'desired_license_type': limited_license or notice_terms.get('license_type') or rights.get('license_type') or 'exhibition',
                'current_status': current_status,
                'required_by_date': _fmt_date(deadline),
                'provenance_evidence_link': evidence_link,
                'notes_for_orchestrator': '; '.join(
                    [
                        *([f"counterparties/contact: {', '.join(_contact_hint(work, contact_directory))}"] if _contact_hint(work, contact_directory) else []),
                        *([f"territory: {rights.get('territory')}" ] if rights.get('territory') else []),
                        *([f"expiry: {rights.get('expiry')}" ] if rights.get('expiry') else []),
                        *([f"notice_ref: {notice.get('ref_id')}" ] if notice and notice.get('ref_id') else []),
                    ]
                )
            }
            acquisition_requests.append(req)
            linkages.append({
                'target': title or work_id or 'unknown work',
                'request_index': len(acquisition_requests) - 1,
                'provenance_basis': prov.get('basis_refs') or ([notice.get('ref_id')] if notice and notice.get('ref_id') else []) or ([prov.get('catalog_id')] if prov.get('catalog_id') else [])
            })

        if escalation_reasons:
            escalations.append({
                'target': title or work_id or 'unknown work',
                'reason': '; '.join(dict.fromkeys(escalation_reasons)),
                'blocking_issue': '; '.join(dict.fromkeys(blocking_issue)) if blocking_issue else 'permissions cannot be verified',
                'recommended_next_step': 'Verify rights with holder/orchestrator and confirm license scope, territory, term, and evidence before exhibition use.',
                'evidence': evidence_link or prov.get('source_link') or title or work_id or 'unavailable'
            })

    return {
        'acquisition_requests': acquisition_requests,
        'escalations': escalations,
        'linkages': linkages,
    }
