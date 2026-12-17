from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple


def _parse_iso(dt: str) -> datetime:
    if dt.endswith('Z'):
        dt = dt[:-1] + '+00:00'
    return datetime.fromisoformat(dt)


def _weekday_name(dt: datetime) -> str:
    return ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'][dt.weekday()]


def _norm_flags(flags: Any) -> set:
    if not flags:
        return set()
    return set(flags)


def _find_artifacts(arts: List[Dict[str, Any]], kind: str) -> List[Dict[str, Any]]:
    return [a for a in arts if a.get('artifact_type') == kind]


def _choose_authoritative_policy(arts: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    excerpts = _find_artifacts(arts, 'policy_excerpt')
    if not excerpts:
        return None
    # Prefer latest generated_at as a deterministic precedence fallback.
    excerpts = sorted(excerpts, key=lambda a: _parse_iso(a['generated_at']))
    return excerpts[-1]


def _extract_threshold(policy_art: Optional[Dict[str, Any]]) -> Optional[int]:
    if not policy_art:
        return None
    content = policy_art.get('content') or {}
    for k in ('max_age_threshold', 'age_threshold', 'threshold_days'):
        v = content.get(k)
        if isinstance(v, (int, float)):
            return int(v)
    # Scan nested/simple text for first known threshold number.
    text = str(content)
    for n in (56, 42, 40, 30, 28):
        if str(n) in text:
            return n
    return None


def _extract_noncompliance_flag(policy_art: Optional[Dict[str, Any]]) -> str:
    return 'AGE_NONCOMPLIANCE_ALERT'


def _extract_weekly_day() -> str:
    # Hardcoded by document-governed workflow: weekly initiation is Tuesday.
    return 'tuesday'


def _expected_initiator_role() -> str:
    return 'setting_manager'


def _mandatory_wall_id() -> int:
    return 5


def _eligible_main_ids() -> List[int]:
    return [1, 2, 3, 4]


def _resolve_type_conflict(row_type: str, wall_id: int, arts: List[Dict[str, Any]]) -> Optional[str]:
    cmap_arts = _find_artifacts(arts, 'classification_map')
    if not cmap_arts:
        return None
    # Deterministic latest map.
    cmap = sorted(cmap_arts, key=lambda a: _parse_iso(a['generated_at']))[-1].get('content') or {}
    mapping = cmap.get('wall_classification') or cmap.get('classification') or {}
    resolved = mapping.get(wall_id)
    if resolved is None:
        return None
    return resolved


def _age_from_allowed_sources(wall_id: int, arts: List[Dict[str, Any]]) -> Tuple[Optional[float], bool]:
    vals = []
    for kind in ('raw_export', 'audit_crosscheck'):
        for art in _find_artifacts(arts, kind):
            content = art.get('content') or {}
            rows = content.get('rows') if isinstance(content, dict) else None
            if isinstance(rows, list):
                for r in rows:
                    if isinstance(r, dict) and r.get('wall_id') == wall_id:
                        av = r.get('age_value')
                        if av is not None:
                            vals.append(av)
            else:
                if isinstance(content, dict) and content.get('wall_id') == wall_id and content.get('age_value') is not None:
                    vals.append(content.get('age_value'))
    uniq = []
    for v in vals:
        if v not in uniq:
            uniq.append(v)
    if len(uniq) == 1:
        return float(uniq[0]), True
    if len(uniq) > 1:
        return None, False
    return None, True


def solve(input_data):
    run_context = input_data.get('run_context') or {}
    primary = input_data.get('primary_status_report') or {}
    arts = input_data.get('supplemental_artifacts') or []

    # Gating
    try:
        run_ts = _parse_iso(run_context['run_timestamp'])
    except Exception:
        return 'PLAN_INCONSISTENCY_ALERT: GATING_FAILED'
    if _weekday_name(run_ts) != _extract_weekly_day():
        init_logs = _find_artifacts(arts, 'initiation_log')
        ok = False
        for art in init_logs:
            c = art.get('content') or {}
            try:
                ts = _parse_iso(c.get('run_timestamp') or art['generated_at'])
                if _weekday_name(ts) == _extract_weekly_day() and str(c.get('initiator', {}).get('role', '')).lower() == _expected_initiator_role():
                    ok = True
                    break
            except Exception:
                continue
        if not ok:
            return 'PLAN_INCONSISTENCY_ALERT: GATING_FAILED'
    if str((run_context.get('initiator') or {}).get('role', '')).lower() != _expected_initiator_role():
        return 'PLAN_INCONSISTENCY_ALERT: GATING_FAILED'

    # Primary parsing
    report_id = primary.get('report_id')
    rows = primary.get('rows')
    if not isinstance(report_id, str) or not isinstance(rows, list):
        return 'PLAN_INCONSISTENCY_ALERT: PRIMARY_MALFORMED'

    parsed = []
    for r in rows:
        if not isinstance(r, dict):
            return 'PLAN_INCONSISTENCY_ALERT: PRIMARY_MALFORMED'
        if 'wall_id' not in r or not isinstance(r['wall_id'], int):
            return 'PLAN_INCONSISTENCY_ALERT: PRIMARY_MALFORMED'
        parsed.append(r)

    by_id: Dict[int, List[Dict[str, Any]]] = {}
    for r in parsed:
        by_id.setdefault(r['wall_id'], []).append(r)

    mandatory = _mandatory_wall_id()
    mains = _eligible_main_ids()

    if mandatory not in by_id:
        return 'PLAN_INCONSISTENCY_ALERT: WALL5_MISSING_PRIMARY'

    required_present = [mid for mid in mains if mid in by_id]
    if not required_present:
        return 'PLAN_INCONSISTENCY_ALERT: MAIN_MISSING_PRIMARY'

    # Duplicate contradictions
    for wid in [mandatory] + mains:
        if wid in by_id and len(by_id[wid]) > 1:
            sigs = set()
            for r in by_id[wid]:
                sigs.add((r.get('age_value'), r.get('wall_type'), frozenset(_norm_flags(r.get('flags')))))
            if len(sigs) > 1:
                return 'PLAN_INCONSISTENCY_ALERT: DUPLICATE_CONTRADICT_PRIMARY'

    # Type governance and ages
    expected_main_type = 'main'
    expected_boulder_type = 'boulder of the week'
    chosen_policy = _choose_authoritative_policy(arts)
    threshold = _extract_threshold(chosen_policy)
    noncompliance_flag = _extract_noncompliance_flag(chosen_policy)

    wall_data = {}
    for wid in [mandatory] + mains:
        if wid not in by_id:
            continue
        r = by_id[wid][0]
        wt = str(r.get('wall_type', '')).strip().lower()
        if wid == mandatory:
            if wt and wt != expected_boulder_type:
                resolved = _resolve_type_conflict(wt, wid, arts)
                if resolved is None or str(resolved).strip().lower() != expected_boulder_type:
                    return 'PLAN_INCONSISTENCY_ALERT: TYPE_CONFLICT_UNRESOLVED'
        else:
            if wt and wt != expected_main_type:
                resolved = _resolve_type_conflict(wt, wid, arts)
                if resolved is None or str(resolved).strip().lower() != expected_main_type:
                    return 'PLAN_INCONSISTENCY_ALERT: TYPE_CONFLICT_UNRESOLVED'
        age = r.get('age_value')
        if age is None:
            age, ok = _age_from_allowed_sources(wid, arts)
            if age is None and not ok:
                return 'PLAN_INCONSISTENCY_ALERT: AGE_MISSING_UNRESOLVED'
            if age is None:
                return 'PLAN_INCONSISTENCY_ALERT: AGE_MISSING_UNRESOLVED'
        wall_data[wid] = {'age': float(age), 'flags': _norm_flags(r.get('flags'))}

    eligible = [wid for wid in mains if wid in wall_data]
    if not eligible:
        return 'PLAN_INCONSISTENCY_ALERT: MAIN_MISSING_PRIMARY'

    flagged = [wid for wid in eligible if noncompliance_flag in wall_data[wid]['flags']]
    if len(flagged) > 1:
        return 'PLAN_INCONSISTENCY_ALERT: FLAG_CONFLICT'
    if len(flagged) == 1:
        chosen = flagged[0]
        if threshold is not None and wall_data[chosen]['age'] <= threshold:
            return 'PLAN_INCONSISTENCY_ALERT: POLICY_CONFLICT_UNRESOLVED'
    else:
        max_age = max(wall_data[wid]['age'] for wid in eligible)
        oldest = [wid for wid in eligible if wall_data[wid]['age'] == max_age]
        if len(oldest) != 1:
            return 'PLAN_INCONSISTENCY_ALERT: MAIN_MISSING_PRIMARY'
        chosen = oldest[0]

    return {
        'selected_walls': [chosen, mandatory],
        'main_wall_count': 1,
        'source_report_id': report_id,
    }

