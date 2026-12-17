from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Dict, List, Optional
import re


def _parse_date(value: Optional[str]) -> Optional[date]:
    if not value:
        return None
    try:
        return date.fromisoformat(value[:10])
    except Exception:
        return None


def _fmt_date(d: Optional[date]) -> Optional[str]:
    return d.isoformat() if d else None


def _normalize_link(link: str) -> Optional[str]:
    if not isinstance(link, str):
        return None
    s = link.strip()
    if not s:
        return None
    if re.fullmatch(r"[A-Za-z0-9._-]{4,}", s) and not re.search(r"[/:@]", s):
        return None
    if s.startswith("http://"):
        s = "https://" + s[len("http://"):]
    return s


def _dedupe_preserve(items: List[str]) -> List[str]:
    seen = set()
    out = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def solve(input_data: Dict[str, Any]) -> Dict[str, Any]:
    as_of = _parse_date(input_data.get("as_of_date"))
    deadline = _parse_date(input_data.get("deadline_date"))
    works = input_data.get("works", []) or []
    notices = input_data.get("notices", []) or []
    contact_directory = input_data.get("contact_directory", {}) or {}

    notices_by_target: Dict[str, List[Dict[str, Any]]] = {}
    for n in notices:
        key = str(n.get("applies_to", "")).strip()
        if key:
            notices_by_target.setdefault(key, []).append(n)

    acquisition_requests: List[Dict[str, Any]] = []
    escalations: List[Dict[str, Any]] = []
    linkages: List[Dict[str, Any]] = []

    blocked_or_limited = {
        "pending", "unknown", "expired", "withdrawn", "education_only",
        "on_site_only", "performance_only", "excerpt_only", "escalated",
    }

    desired_by_status = {
        "performance_only": "performance",
        "excerpt_only": "excerpt",
        "education_only": "exhibition",
        "on_site_only": "exhibition",
    }

    buffer_days = 14
    default_required_by = _fmt_date(deadline - timedelta(days=buffer_days)) if deadline else None

    for w in works:
        title = (w.get("title") or "").strip() or "Untitled work"
        work_id = (w.get("work_id") or "").strip()
        rights = w.get("rights", {}) or {}
        prov = w.get("provenance", {}) or {}

        status = str(rights.get("status", "")).strip().lower() or "unknown"
        license_type = rights.get("license_type")
        territory = rights.get("territory")
        expiry = rights.get("expiry")
        evidence_links = rights.get("evidence_links", []) or []
        counterparties = rights.get("counterparties", []) or []
        notes = rights.get("notes", "") or ""

        target = work_id or title
        basis_refs = [b for b in (prov.get("basis_refs", []) or []) if b]
        if not basis_refs:
            basis_refs = [f"provenance:{target}"]

        normalized_links = _dedupe_preserve([x for x in (_normalize_link(x) for x in evidence_links) if x])
        source_link = _normalize_link(prov.get("source_link", ""))
        catalog_id = (prov.get("catalog_id") or "").strip()

        has_unstable_provenance = not work_id or not source_link or not normalized_links
        contradictory_notice = False
        if target in notices_by_target:
            states = {str(n.get("status", "")).strip().lower() for n in notices_by_target[target]}
            if len(states) > 1 and ("acquired" in states or "withdrawn" in states or "correction" in states or "initiated" in states):
                contradictory_notice = True
            if any(str(n.get("terms", {}).get("evidence_link", "")).strip() == "" for n in notices_by_target[target]):
                contradictory_notice = True

        expiry_dt = _parse_date(expiry)
        expired_by_date = bool(expiry_dt and as_of and expiry_dt < as_of)
        is_blocking = status in blocked_or_limited or expired_by_date or has_unstable_provenance or contradictory_notice

        if is_blocking:
            reason_parts = []
            if status in {"withdrawn", "expired"} or expired_by_date:
                reason_parts.append("rights withdrawn or expired")
            elif status in {"pending", "unknown", "escalated"}:
                reason_parts.append("permissions not verified")
            else:
                reason_parts.append(f"limited or non-exhibition status: {status}")
            if has_unstable_provenance:
                reason_parts.append("unstable or incomplete provenance")
            if contradictory_notice:
                reason_parts.append("contradictory notice evidence")

            escalations.append({
                "target": target,
                "reason": "; ".join(reason_parts),
                "blocking_issue": ", ".join([p for p in [
                    "no stable identifier" if not work_id else None,
                    "missing source link" if not source_link else None,
                    "missing usable evidence link" if not normalized_links else None,
                    "rights withdrawn/expired" if status in {"withdrawn", "expired"} or expired_by_date else None,
                    "rights unverifiable" if status in {"pending", "unknown", "escalated"} else None,
                    "notice conflict" if contradictory_notice else None,
                    "limited allowance does not match exhibition use" if status in desired_by_status else None,
                ] if p]),
                "recommended_next_step": "Pause approval, confirm rights holder and authoritative notice trail, and obtain exhibition-clearing license or escalation decision.",
                "evidence": _dedupe_preserve([x for x in [source_link, *normalized_links] if x])
            })

        if status == "cleared" and not expired_by_date and not has_unstable_provenance and not contradictory_notice:
            continue

        desired_license_type = desired_by_status.get(status, license_type or "exhibition")
        if desired_license_type not in {"exhibition", "excerpt", "performance"}:
            desired_license_type = "exhibition"

        req = {
            "target_work_or_collection": target,
            "desired_license_type": desired_license_type,
            "current_status": status,
            "required_by_date": default_required_by,
            "provenance_evidence_link": normalized_links[0] if normalized_links else source_link,
            "notes_for_orchestrator": "; ".join([p for p in [
                f"title={title}",
                f"territory={territory}" if territory else None,
                f"expiry={expiry}" if expiry else None,
                f"counterparties={', '.join(counterparties)}" if counterparties else None,
                f"catalog_id={catalog_id}" if catalog_id else None,
                f"notes={notes}" if notes else None,
            ] if p]),
        }
        acquisition_requests.append(req)
        linkages.append({
            "target": target,
            "request_index": len(acquisition_requests) - 1,
            "provenance_basis": basis_refs,
        })

    return {
        "acquisition_requests": acquisition_requests,
        "escalations": escalations,
        "linkages": linkages,
    }

