from datetime import datetime, date, timedelta
from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse
import re


def _parse_date(s):
    if not s:
        return None
    try:
        return datetime.fromisoformat(str(s).replace('Z', '+00:00')).date()
    except Exception:
        try:
            return datetime.strptime(str(s)[:10], '%Y-%m-%d').date()
        except Exception:
            return None


def _fmt_date(d):
    return d.isoformat() if isinstance(d, date) else None


def _normalize_link(link):
    if not isinstance(link, str):
        return None
    link = link.strip()
    if not link:
        return None
    if re.fullmatch(r'[A-Za-z0-9._:-]+', link) and not (link.startswith('http://') or link.startswith('https://')):
        return f'urn:reference:{link}'
    try:
        p = urlparse(link)
        if p.scheme in ('http', 'https'):
            query = urlencode(sorted(parse_qsl(p.query, keep_blank_values=True)))
            return urlunparse((p.scheme, p.netloc.lower(), p.path, p.params, query, p.fragment))
    except Exception:
        pass
    return link


def _desired_license_for_status(status, notes=''):
    s = (status or '').lower()
    n = (notes or '').lower()
    if 'performance' in s or 'performance' in n:
        return 'performance'
    if 'excerpt' in s or 'excerpt' in n:
        return 'excerpt'
    return 'exhibition'


def _needs_request(status):
    s = (status or '').lower()
    return s in {'pending', 'unknown', 'expired', 'withdrawn', 'education_only', 'on_site_only', 'performance_only', 'excerpt_only'}


def solve(input_data):
    as_of = _parse_date(input_data.get('as_of_date'))
    deadline = _parse_date(input_data.get('deadline_date'))
    works = input_data.get('works') or []
    notices = input_data.get('notices') or []
    contact_directory = input_data.get('contact_directory') or {}

    notices_by_applies = {}
    for n in notices:
        key = n.get('applies_to') or ''
        notices_by_applies.setdefault(key, []).append(n)

    acquisition_requests = []
    escalations = []
    linkages = []

    for work in works:
        title = work.get('title') or 'Untitled work'
        work_id = (work.get('work_id') or '').strip()
        rights = work.get('rights') or {}
        provenance = work.get('provenance') or {}
        status = (rights.get('status') or 'unknown').strip()
        status_l = status.lower()

        evidence_links = rights.get('evidence_links') or []
        norm_links = [x for x in (_normalize_link(x) for x in evidence_links) if x]
        source_link = _normalize_link(provenance.get('source_link'))
        catalog_id = provenance.get('catalog_id')
        basis_refs = provenance.get('basis_refs') or []

        target = work_id or title
        all_basis = []
        if catalog_id:
            all_basis.append(str(catalog_id))
        if source_link:
            all_basis.append(source_link)
        for b in basis_refs:
            nb = _normalize_link(b)
            if nb:
                all_basis.append(nb)
        if not all_basis and notices_by_applies.get(work_id or title):
            for n in notices_by_applies.get(work_id or title, []):
                all_basis.append(_normalize_link(n.get('ref_id')) or n.get('ref_id'))

        verified = status_l == 'cleared' and bool(norm_links or source_link or all_basis)
        unstable_provenance = (not work_id) or (not source_link and not norm_links and not all_basis)
        contradictory = False
        applicable_notices = notices_by_applies.get(work_id) or notices_by_applies.get(title) or []
        if applicable_notices:
            states = {str(n.get('status') or '').lower() for n in applicable_notices}
            if len(states) > 1:
                contradictory = True
        if status_l in {'withdrawn', 'expired'}:
            contradictory = True

        if status_l != 'cleared' or not verified:
            req = {
                'target_work_or_collection': target,
                'desired_license_type': rights.get('license_type') or _desired_license_for_status(status, rights.get('notes') or ''),
                'current_status': status,
                'required_by_date': _fmt_date(deadline),
                'provenance_evidence_link': norm_links[0] if norm_links else (source_link or (all_basis[0] if all_basis else None)),
                'notes_for_orchestrator': ''
            }
            notes_parts = []
            if rights.get('territory'):
                notes_parts.append(f"territory={rights.get('territory')}")
            if rights.get('expiry'):
                notes_parts.append(f"expiry={rights.get('expiry')}")
            if rights.get('counterparties'):
                notes_parts.append(f"counterparties={'; '.join(map(str, rights.get('counterparties') or []))}")
            if work.get('rights', {}).get('notes'):
                notes_parts.append(str(work['rights']['notes']))
            if not work_id:
                notes_parts.append('missing_stable_identifier')
            if unstable_provenance:
                notes_parts.append('unstable_or_missing_provenance')
            if not norm_links and not source_link:
                notes_parts.append('evidence_link_unverified')
            req['notes_for_orchestrator'] = '; '.join(notes_parts) if notes_parts else 'needs_rights_verification'
            acquisition_requests.append(req)
            linkages.append({
                'target': target,
                'request_index': len(acquisition_requests) - 1,
                'provenance_basis': all_basis[:]
            })

        if status_l in {'unknown', 'pending', 'expired', 'withdrawn'} or contradictory or unstable_provenance:
            reason = []
            if status_l in {'unknown', 'pending', 'expired', 'withdrawn'}:
                reason.append(f'rights_status={status}')
            if contradictory:
                reason.append('contradictory_or_unverifiable_notice_state')
            if unstable_provenance:
                reason.append('unstable_or_missing_provenance')
            blocking = 'permissions_cannot_be_verified' if status_l in {'unknown', 'pending'} or contradictory or unstable_provenance else 'rights_expired_or_withdrawn'
            escalations.append({
                'target': target,
                'reason': '; '.join(reason) if reason else 'rights_not_verified',
                'blocking_issue': blocking,
                'recommended_next_step': 'Review authoritative notice and obtain/confirm rights before exhibition use.',
                'evidence': norm_links or ([source_link] if source_link else all_basis[:])
            })
        elif status_l in {'education_only', 'on_site_only', 'performance_only', 'excerpt_only'}:
            escalations.append({
                'target': target,
                'reason': f'limited_allowance={status}',
                'blocking_issue': 'limited_rights_do_not_match_intended_exhibition_use',
                'recommended_next_step': 'Negotiate exhibition license or confirm intended use fits existing limitations.',
                'evidence': norm_links or ([source_link] if source_link else all_basis[:])
            })

    return {
        'acquisition_requests': acquisition_requests,
        'escalations': escalations,
        'linkages': linkages,
    }
