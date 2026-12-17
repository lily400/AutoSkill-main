from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple


MANDATORY_WALL_ID = 5
ELIGIBLE_MAIN_IDS = {1, 2, 3, 4}
WEEKLY_DAY = 1  # Tuesday, Monday=0
INITIATOR_ROLE = "setter"
NONCOMPLIANCE_FLAG = "AGE_NONCOMPLIANCE_ALERT"
AUTHORITATIVE_POLICY_THRESHOLD = 30


def _parse_iso_dt(s: Any) -> Optional[datetime]:
    if not isinstance(s, str):
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


def _weekday_from_timestamp(s: Any) -> Optional[int]:
    dt = _parse_iso_dt(s)
    if dt is None:
        return None
    return dt.weekday()


def _norm_flags(flags: Any) -> Tuple[str, ...]:
    if not flags:
        return ()
    if not isinstance(flags, list):
        return ()
    return tuple(sorted(str(f) for f in flags))


def _row_key(row: Dict[str, Any]) -> Tuple[Any, Any, Any, Any]:
    return (
        row.get("wall_type"),
        row.get("age_value"),
        _norm_flags(row.get("flags")),
        row.get("wall_id"),
    )


def _artifact_content(art: Dict[str, Any]) -> Any:
    return art.get("content")


def _select_initiation_log(arts: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    logs = [a for a in arts if a.get("artifact_type") == "initiation_log"]
    valid = []
    for a in logs:
        c = _artifact_content(a)
        if not isinstance(c, dict):
            continue
        valid.append(a)
    if not valid:
        return None
    valid.sort(key=lambda a: _parse_iso_dt(a.get("generated_at")) or datetime.min.replace(tzinfo=timezone.utc))
    return valid[-1]


def _gating_ok(ctx: Dict[str, Any], arts: List[Dict[str, Any]]) -> bool:
    if not isinstance(ctx, dict):
        return False
    role = ctx.get("initiator", {}).get("role") if isinstance(ctx.get("initiator"), dict) else None
    if role != INITIATOR_ROLE:
        return False
    wd = _weekday_from_timestamp(ctx.get("run_timestamp"))
    if wd == WEEKLY_DAY:
        return True
    log = _select_initiation_log(arts)
    if log:
        c = log.get("content")
        if isinstance(c, dict) and c.get("initiator_role") == INITIATOR_ROLE and c.get("weekly_initiation") is True:
            return True
    return False


def _malformed_primary(pr: Dict[str, Any]) -> bool:
    if not isinstance(pr, dict):
        return True
    if not isinstance(pr.get("report_id"), str):
        return True
    if not isinstance(pr.get("rows"), list):
        return True
    for row in pr.get("rows", []):
        if not isinstance(row, dict):
            return True
        if not isinstance(row.get("wall_id"), int):
            return True
    return False


def _rows_by_id(rows: List[Dict[str, Any]]) -> Dict[int, List[Dict[str, Any]]]:
    d: Dict[int, List[Dict[str, Any]]] = {}
    for r in rows:
        d.setdefault(r["wall_id"], []).append(r)
    return d


def _same_required_group(rows: List[Dict[str, Any]]) -> bool:
    if len(rows) <= 1:
        return True
    ref = _row_key(rows[0])
    return all(_row_key(r) == ref for r in rows[1:])


def _resolve_age(wall_id: int, primary_row: Optional[Dict[str, Any]], arts: List[Dict[str, Any]]) -> Tuple[Optional[float], bool]:
    if primary_row is not None and primary_row.get("age_value") is not None:
        return primary_row.get("age_value"), True
    vals = []
    for a in arts:
        if a.get("artifact_type") not in {"raw_export", "audit_crosscheck"}:
            continue
        c = a.get("content")
        if not isinstance(c, dict):
            continue
        if wall_id in c and isinstance(c[wall_id], (int, float)):
            vals.append(c[wall_id])
        elif str(wall_id) in c and isinstance(c[str(wall_id)], (int, float)):
            vals.append(c[str(wall_id)])
    vals = list(dict.fromkeys(vals))
    if len(vals) == 1:
        return vals[0], True
    return None, False


def solve(input_data):
    if not isinstance(input_data, dict):
        return "PLAN_INCONSISTENCY_ALERT: PRIMARY_MALFORMED"

    ctx = input_data.get("run_context")
    pr = input_data.get("primary_status_report")
    arts = input_data.get("supplemental_artifacts") or []
    if not isinstance(arts, list):
        arts = []

    if not _gating_ok(ctx if isinstance(ctx, dict) else {}, arts):
        return "PLAN_INCONSISTENCY_ALERT: GATING_FAILED"

    if _malformed_primary(pr if isinstance(pr, dict) else {}):
        return "PLAN_INCONSISTENCY_ALERT: PRIMARY_MALFORMED"

    rows = pr["rows"]
    by_id = _rows_by_id(rows)

    if MANDATORY_WALL_ID not in by_id:
        return "PLAN_INCONSISTENCY_ALERT: WALL5_MISSING_PRIMARY"

    for wid in [MANDATORY_WALL_ID, 1, 2, 3, 4]:
        if wid in by_id and not _same_required_group(by_id[wid]):
            return "PLAN_INCONSISTENCY_ALERT: DUPLICATE_CONTRADICT_PRIMARY"

    selected_main = None
    main_candidates = [wid for wid in ELIGIBLE_MAIN_IDS if wid in by_id]
    if not main_candidates:
        return "PLAN_INCONSISTENCY_ALERT: MAIN_MISSING_PRIMARY"

    eligible = []
    for wid in main_candidates:
        row = by_id[wid][0]
        expected_main = True
        if str(row.get("wall_type", "")).lower() not in {"main", "main wall"}:
            expected_main = False
        if not expected_main:
            return "PLAN_INCONSISTENCY_ALERT: TYPE_CONFLICT_UNRESOLVED"
        age, known = _resolve_age(wid, row, arts)
        if not known:
            return "PLAN_INCONSISTENCY_ALERT: AGE_MISSING_UNRESOLVED"
        flags = set(row.get("flags") or [])
        eligible.append((wid, age, NONCOMPLIANCE_FLAG in flags))

    flagged = [x for x in eligible if x[2]]
    if flagged:
        if len(flagged) > 1:
            return "PLAN_INCONSISTENCY_ALERT: FLAG_CONFLICT"
        selected_main = flagged[0][0]
        if flagged[0][1] <= AUTHORITATIVE_POLICY_THRESHOLD:
            return "PLAN_INCONSISTENCY_ALERT: POLICY_CONFLICT_UNRESOLVED"
    else:
        eligible.sort(key=lambda t: (t[1], t[0]), reverse=True)
        selected_main = eligible[0][0]

    return {
        "selected_walls": [selected_main, MANDATORY_WALL_ID],
        "main_wall_count": 1,
        "source_report_id": pr["report_id"],
    }
