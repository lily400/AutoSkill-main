from __future__ import annotations

from datetime import datetime, date, timedelta
from typing import Any, Dict, List, Optional


def _parse_date(value: Any) -> Optional[date]:
    if not value or not isinstance(value, str):
        return None
    try:
        return datetime.strptime(value[:10], "%Y-%m-%d").date()
    except Exception:
        return None


def _fmt_date(d: Optional[date]) -> Optional[str]:
    return d.isoformat() if d else None


def _normalize_link(link: Any) -> Optional[str]:
    if not isinstance(link, str):
        return None
    s = link.strip()
    if not s:
        return None
    if s.startswith("http://") or s.startswith("https://"):
        return s
    if s.startswith("www."):
        return "https://" + s
    if s.startswith("internal:") or s.startswith("id:"):
        return None
    # Keep other non-empty links/IDs if they look like references, but drop obvious unstable internal IDs.
    if any(ch in s for ch in ("/", ":", "#", "?")):
        return s
    return None


def _clean_list(values: Any) -> List[str]:
    out: List[str] = []
    if isinstance(values, list):
        for v in values:
            if isinstance(v, str):
                s = v.strip()
                if s:
                    out.append(s)
    return out


def _first_nonempty(*vals: Any) -> Optional[str]:
    for v in vals:
        if isinstance(v, str) and v.strip():
            return v.strip()
    return None


def _desired_license_for_status(status: str) -> str:
    status = (status or "").lower()
    if status in {"excerpt_only"}:
        return "excerpt"
    if status in {"performance_only"}:
        return "performance"
    return "exhibition"


def solve(input_data: Dict[str, Any]) -> Dict[str, Any]:
    as_of_date = _parse_date(input_data.get("as_of_date"))
    deadline_date = _parse_date(input_data.get("deadline_date"))
    works = input_data.get("works") or []
    notices = input_data.get("notices") or []
    contact_directory = input_data.get("contact_directory") or {}

    notices_by_applies: Dict[str, List[Dict[str, Any]]] = {}
    for n in notices:
        if not isinstance(n, dict):
            continue
        key = _first_nonempty(n.get("applies_to"))
        if key:
            notices_by_applies.setdefault(key, []).append(n)

    acquisition_requests: List[Dict[str, Any]] = []
    escalations: List[Dict[str, Any]] = []
    linkages: List[Dict[str, Any]] = []

    verified_statuses = {"cleared"}
    blocking_statuses = {"pending", "unknown", "expired", "withdrawn"}
    limited_statuses = {"education_only", "on_site_only", "performance_only", "excerpt_only"}

    for work in works:
        if not isinstance(work, dict):
            continue
        rights = work.get("rights") or {}
        provenance = work.get("provenance") or {}

        title = _first_nonempty(work.get("title")) or "Untitled Work"
        work_id = _first_nonempty(work.get("work_id"), provenance.get("catalog_id"), title)
        status = (rights.get("status") or "unknown").strip().lower()
        license_type = _first_nonempty(rights.get("license_type"))
        territory = _first_nonempty(rights.get("territory"))
        expiry = _parse_date(rights.get("expiry"))
        evidence_links = [_normalize_link(x) for x in _clean_list(rights.get("evidence_links"))]
        evidence_links = [x for x in evidence_links if x]
        counterparties = _clean_list(rights.get("counterparties"))
        notes = _first_nonempty(rights.get("notes"))
        catalog_id = _first_nonempty(provenance.get("catalog_id"))
        source_link = _normalize_link(provenance.get("source_link"))
        basis_refs = _clean_list(provenance.get("basis_refs"))

        applicable_notices = []
        for key in filter(None, [work_id, title]):
            applicable_notices.extend(notices_by_applies.get(key, []))
        # Deduplicate by ref_id if possible
        seen_refs = set()
        dedup_notices = []
        for n in applicable_notices:
            ref = _first_nonempty(n.get("ref_id"))
            if ref and ref in seen_refs:
                continue
            if ref:
                seen_refs.add(ref)
            dedup_notices.append(n)
        applicable_notices = dedup_notices

        authoritative_notice = None
        for n in applicable_notices:
            n_status = (n.get("status") or "").strip().lower()
            if n_status == "acquired":
                authoritative_notice = n
                break
        if authoritative_notice is None and applicable_notices:
            authoritative_notice = applicable_notices[-1]

        notice_evidence = _normalize_link((authoritative_notice or {}).get("terms", {}).get("evidence_link")) if authoritative_notice else None

        current_status = status if status else "unknown"
        target = work_id or title
        desired_license_type = license_type or _desired_license_for_status(current_status)
        if current_status in limited_statuses and desired_license_type == "exhibition":
            desired_license_type = _desired_license_for_status(current_status)

        evidence_link = source_link or (notice_evidence if notice_evidence else (evidence_links[0] if evidence_links else None))

        # Determine whether rights are verified.
        verified = current_status in verified_statuses
        if authoritative_notice and (authoritative_notice.get("status") or "").strip().lower() == "acquired":
            verified = verified and True
        if current_status in blocking_statuses or current_status in limited_statuses:
            verified = False
        if not evidence_link:
            verified = False

        # Acquisition request for unverified rights.
        if not verified:
            required_by = deadline_date
            if required_by and as_of_date and required_by < as_of_date:
                required_by = as_of_date
            req = {
                "target_work_or_collection": target,
                "desired_license_type": desired_license_type,
                "current_status": current_status,
                "required_by_date": _fmt_date(required_by),
                "provenance_evidence_link": evidence_link,
                "notes_for_orchestrator": "; ".join(
                    x for x in [
                        f"status={current_status}",
                        f"title={title}",
                        f"territory={territory}" if territory else None,
                        f"counterparties={', '.join(counterparties)}" if counterparties else None,
                        f"basis_refs={', '.join(basis_refs)}" if basis_refs else None,
                        f"notice_refs={', '.join(_first_nonempty(n.get('ref_id')) for n in applicable_notices if _first_nonempty(n.get('ref_id')))}" if applicable_notices else None,
                        f"notes={notes}" if notes else None,
                    ] if x
                )
            }
            acquisition_requests.append(req)
            linkages.append({
                "target": target,
                "request_index": len(acquisition_requests) - 1,
                "provenance_basis": {
                    "catalog_id": catalog_id,
                    "source_link": source_link,
                    "basis_refs": basis_refs,
                    "notice_refs": [_first_nonempty(n.get("ref_id")) for n in applicable_notices if _first_nonempty(n.get("ref_id"))],
                }
            })

        reasons = []
        blocking_issue = None
        if current_status in {"withdrawn"}:
            blocking_issue = "rights withdrawn"
        elif current_status in {"expired"}:
            blocking_issue = "rights expired"
        elif current_status in {"pending", "unknown"}:
            blocking_issue = "rights unverifiable"
        elif current_status in limited_statuses:
            blocking_issue = "limited allowance does not match intended exhibition use"
        elif not evidence_link:
            blocking_issue = "missing or unstable evidence"

        if not work_id or work_id == title:
            reasons.append("missing stable identifier")
        if not evidence_link:
            reasons.append("unstable or missing provenance evidence")
        if current_status in blocking_statuses | limited_statuses:
            reasons.append(f"rights status={current_status}")
        if authoritative_notice and applicable_notices:
            statuses = {(n.get("status") or "").strip().lower() for n in applicable_notices}
            if len(statuses) > 1:
                reasons.append("contradictory notice statuses")
        if current_status in limited_statuses:
            reasons.append("limited-use rights require escalation")
        if current_status == "withdrawn":
            reasons.append("withdrawn rights must not be silently approved")

        if reasons:
            escalations.append({
                "target": target,
                "reason": "; ".join(dict.fromkeys(reasons)),
                "blocking_issue": blocking_issue or "permissions cannot be verified",
                "recommended_next_step": "Confirm authoritative notice, rights scope, territory, term/expiry, and counterparty with the orchestrator; do not approve until verified.",
                "evidence": {
                    "provenance_evidence_link": evidence_link,
                    "basis_refs": basis_refs,
                    "notice_refs": [_first_nonempty(n.get("ref_id")) for n in applicable_notices if _first_nonempty(n.get("ref_id"))],
                    "counterparties": counterparties,
                }
            })

    return {
        "acquisition_requests": acquisition_requests,
        "escalations": escalations,
        "linkages": linkages,
    }
