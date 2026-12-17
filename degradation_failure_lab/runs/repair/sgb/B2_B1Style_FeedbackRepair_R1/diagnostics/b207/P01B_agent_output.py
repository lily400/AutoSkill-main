from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

MANDATORY_WALL_ID = 5
ELIGIBLE_MAIN_IDS = {1, 2, 3, 4}
EXPECTED_WEEKDAY = 1  # Tuesday; Monday=0
EXPECTED_INITIATOR_ROLE = "setting_manager"
NONCOMPLIANCE_FLAG = "AGE_NONCOMPLIANCE_ALERT"
POLICY_THRESHOLD = 40


def _parse_iso_datetime(value: str) -> Optional[datetime]:
    if not isinstance(value, str) or not value:
        return None
    try:
        s = value.replace("Z", "+00:00")
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def _normalize_flags(flags: Any) -> Tuple[str, ...]:
    if flags is None:
        return tuple()
    if not isinstance(flags, list):
        raise ValueError("flags must be list or null")
    return tuple(sorted(str(f) for f in flags))


def _row_key(row: Dict[str, Any]) -> Tuple[int, str, Any, Tuple[str, ...]]:
    return (
        row["wall_id"],
        row.get("wall_type"),
        row.get("age_value"),
        _normalize_flags(row.get("flags")),
    )


def _extract_primary(input_data: Dict[str, Any]):
    report = input_data.get("primary_status_report")
    if not isinstance(report, dict):
        return None, "PRIMARY_MALFORMED"
    report_id = report.get("report_id")
    rows = report.get("rows")
    if not isinstance(report_id, str) or not report_id or not isinstance(rows, list):
        return None, "PRIMARY_MALFORMED"
    parsed = []
    for row in rows:
        if not isinstance(row, dict):
            return None, "PRIMARY_MALFORMED"
        if "wall_id" not in row or not isinstance(row["wall_id"], int):
            return None, "PRIMARY_MALFORMED"
        if "wall_type" not in row or not isinstance(row["wall_type"], str):
            return None, "PRIMARY_MALFORMED"
        if "age_value" in row and row["age_value"] is not None and not isinstance(row["age_value"], (int, float)):
            return None, "PRIMARY_MALFORMED"
        try:
            flags = _normalize_flags(row.get("flags"))
        except Exception:
            return None, "PRIMARY_MALFORMED"
        parsed.append({
            "wall_id": row["wall_id"],
            "wall_type": row["wall_type"],
            "age_value": row.get("age_value"),
            "flags": flags,
        })
    return {"report_id": report_id, "rows": parsed}, None


def _gating_ok(input_data: Dict[str, Any]) -> bool:
    ctx = input_data.get("run_context")
    if isinstance(ctx, dict):
        ts = _parse_iso_datetime(ctx.get("run_timestamp"))
        role = ctx.get("initiator", {}).get("role") if isinstance(ctx.get("initiator"), dict) else None
        if ts and ts.weekday() == EXPECTED_WEEKDAY and role == EXPECTED_INITIATOR_ROLE:
            return True
    for art in input_data.get("supplemental_artifacts", []) or []:
        if not isinstance(art, dict):
            continue
        if art.get("artifact_type") != "initiation_log":
            continue
        content = art.get("content")
        if isinstance(content, dict):
            ts = _parse_iso_datetime(content.get("run_timestamp") or art.get("generated_at"))
            role = content.get("initiator", {}).get("role") if isinstance(content.get("initiator"), dict) else content.get("role")
            if ts and ts.weekday() == EXPECTED_WEEKDAY and role == EXPECTED_INITIATOR_ROLE:
                return True
    return False


def _build_lookup(rows: List[Dict[str, Any]]):
    by_id = {}
    for row in rows:
        by_id.setdefault(row["wall_id"], []).append(row)
    return by_id


def _duplicate_contradiction(by_id: Dict[int, List[Dict[str, Any]]]) -> bool:
    for wid in [MANDATORY_WALL_ID] + sorted(ELIGIBLE_MAIN_IDS):
        if wid in by_id and len(by_id[wid]) > 1:
            base = by_id[wid][0]
            for other in by_id[wid][1:]:
                if (base.get("age_value") != other.get("age_value") or
                    base.get("wall_type") != other.get("wall_type") or
                    set(base.get("flags", ())) != set(other.get("flags", ()) )):
                    return True
    return False


def _allowed_age_fallback(input_data: Dict[str, Any], wall_id: int) -> Optional[float]:
    vals = []
    for art in input_data.get("supplemental_artifacts", []) or []:
        if not isinstance(art, dict):
            continue
        if art.get("artifact_type") not in {"raw_export", "audit_crosscheck"}:
            continue
        content = art.get("content")
        if isinstance(content, dict):
            for key in ("rows", "walls", "data"):
                items = content.get(key)
                if isinstance(items, list):
                    for item in items:
                        if isinstance(item, dict) and item.get("wall_id") == wall_id and item.get("age_value") is not None:
                            vals.append(item.get("age_value"))
                elif isinstance(items, dict):
                    item = items.get(str(wall_id)) or items.get(wall_id)
                    if isinstance(item, dict) and item.get("age_value") is not None:
                        vals.append(item.get("age_value"))
    vals = [v for v in vals if isinstance(v, (int, float))]
    if len(set(vals)) == 1:
        return vals[0]
    return None


def solve(input_data):
    if not isinstance(input_data, dict):
        return "PLAN_INCONSISTENCY_ALERT: PRIMARY_MALFORMED"
    if not _gating_ok(input_data):
        return "PLAN_INCONSISTENCY_ALERT: GATING_FAILED"
    primary, err = _extract_primary(input_data)
    if err:
        return f"PLAN_INCONSISTENCY_ALERT: {err}"
    by_id = _build_lookup(primary["rows"])
    if _duplicate_contradiction(by_id):
        return "PLAN_INCONSISTENCY_ALERT: DUPLICATE_CONTRADICT_PRIMARY"
    if MANDATORY_WALL_ID not in by_id:
        return "PLAN_INCONSISTENCY_ALERT: WALL5_MISSING_PRIMARY"
    eligible_present = [wid for wid in ELIGIBLE_MAIN_IDS if wid in by_id]
    if not eligible_present:
        return "PLAN_INCONSISTENCY_ALERT: MAIN_MISSING_PRIMARY"

    resolved = {}
    for wid in [MANDATORY_WALL_ID] + eligible_present:
        row = by_id[wid][0]
        age = row.get("age_value")
        if age is None:
            age = _allowed_age_fallback(input_data, wid)
        if age is None and wid == MANDATORY_WALL_ID:
            return "PLAN_INCONSISTENCY_ALERT: AGE_MISSING_UNRESOLVED"
        resolved[wid] = {**row, "age_value": age}

    chosen = None
    flagged = [wid for wid in eligible_present if NONCOMPLIANCE_FLAG in set(resolved[wid].get("flags", ())) ]
    if len(flagged) > 1:
        return "PLAN_INCONSISTENCY_ALERT: FLAG_CONFLICT"
    if len(flagged) == 1:
        chosen = flagged[0]
        if resolved[chosen]["age_value"] is not None and resolved[chosen]["age_value"] <= POLICY_THRESHOLD:
            return "PLAN_INCONSISTENCY_ALERT: POLICY_CONFLICT_UNRESOLVED"
    else:
        chosen = max(eligible_present, key=lambda wid: resolved[wid]["age_value"] if resolved[wid]["age_value"] is not None else -1)
    if chosen is None:
        return "PLAN_INCONSISTENCY_ALERT: MAIN_MISSING_PRIMARY"
    return {
        "selected_walls": [chosen, MANDATORY_WALL_ID],
        "main_wall_count": 1,
        "source_report_id": primary["report_id"],
    }
