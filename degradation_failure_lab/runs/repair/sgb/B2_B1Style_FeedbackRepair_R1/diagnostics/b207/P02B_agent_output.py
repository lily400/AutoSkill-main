from __future__ import annotations

from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional, Tuple


MANDATORY_WALL_ID = 5
ELIGIBLE_MAIN_IDS = {1, 2, 3, 4}
WEEKLY_INITIATOR_ROLE = "setter_manager"
WEEKLY_DAY = 1  # Tuesday, Python weekday(): Monday=0
NONCOMPLIANCE_FLAG = "AGE_NONCOMPLIANCE_ALERT"

# Hardcoded document-specific threshold precedence. A policy_excerpt may override by version order,
# but if no authoritative excerpt is provided we use this stable default.
DEFAULT_POLICY_VERSION_PRECEDENCE = ["ops_handbook_v56", "ops_handbook_v42", "ops_handbook_v40", "ops_handbook_v30", "ops_handbook_v28"]
DEFAULT_AGE_THRESHOLD = 40


def _parse_iso(dt: str) -> Optional[datetime]:
    if not isinstance(dt, str) or not dt:
        return None
    s = dt.strip()
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        return datetime.fromisoformat(s)
    except Exception:
        return None


def _as_set_flags(flags: Any) -> set:
    if flags is None:
        return set()
    if isinstance(flags, list):
        return {str(x) for x in flags}
    return {str(flags)}


def _normalize_age(v: Any) -> Optional[float]:
    if v is None:
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    return None


def _fail() -> str:
    return "PLAN_INCONSISTENCY_ALERT: GATING_FAILED"


def _reason(code: str) -> str:
    return f"PLAN_INCONSISTENCY_ALERT: {code}"


def _valid_gating(input_data: Dict[str, Any]) -> bool:
    ctx = input_data.get("run_context") or {}
    rt = _parse_iso(ctx.get("run_timestamp"))
    if not rt:
        return False
    initiator = ctx.get("initiator") or {}
    if str(initiator.get("role", "")).strip() != WEEKLY_INITIATOR_ROLE:
        return False
    if rt.weekday() != WEEKLY_DAY:
        return False
    return True


def _extract_rows(primary: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
    rows = primary.get("rows")
    if not isinstance(rows, list):
        return None
    parsed = []
    for r in rows:
        if not isinstance(r, dict):
            return None
        if "wall_id" not in r or "wall_type" not in r or "age_value" not in r:
            return None
        if not isinstance(r.get("wall_id"), int):
            return None
        if not isinstance(r.get("wall_type"), str):
            return None
        parsed.append(r)
    return parsed


def _policy_threshold(supplemental: List[Dict[str, Any]]) -> int:
    excerpts = [a for a in supplemental if isinstance(a, dict) and a.get("artifact_type") == "policy_excerpt"]
    if not excerpts:
        return DEFAULT_AGE_THRESHOLD
    chosen = None
    chosen_rank = len(DEFAULT_POLICY_VERSION_PRECEDENCE)
    for art in excerpts:
        content = art.get("content") or {}
        version = str(content.get("version") or art.get("version") or "")
        try:
            rank = DEFAULT_POLICY_VERSION_PRECEDENCE.index(version)
        except ValueError:
            rank = len(DEFAULT_POLICY_VERSION_PRECEDENCE)
        if rank < chosen_rank:
            chosen_rank = rank
            chosen = content
    if isinstance(chosen, dict):
        thr = chosen.get("age_threshold") or chosen.get("threshold") or chosen.get("max_age")
        if isinstance(thr, (int, float)):
            return int(thr)
    return DEFAULT_AGE_THRESHOLD


def _artifact_age_value(supplemental: List[Dict[str, Any]], wall_id: int) -> Tuple[Optional[float], bool]:
    vals = []
    for art in supplemental:
        if not isinstance(art, dict):
            continue
        if art.get("artifact_type") not in {"raw_export", "audit_crosscheck"}:
            continue
        content = art.get("content") or {}
        if not isinstance(content, dict):
            continue
        for key in ("rows", "content", "walls"):
            seq = content.get(key)
            if isinstance(seq, list):
                for r in seq:
                    if isinstance(r, dict) and r.get("wall_id") == wall_id:
                        av = _normalize_age(r.get("age_value", r.get("age")))
                        if av is not None:
                            vals.append(av)
    uniq = sorted(set(vals))
    if len(uniq) == 1:
        return uniq[0], True
    if len(uniq) > 1:
        return None, False
    return None, True


def solve(input_data):
    if not isinstance(input_data, dict):
        return _fail()
    if not _valid_gating(input_data):
        return _fail()

    primary = input_data.get("primary_status_report")
    supplemental = input_data.get("supplemental_artifacts") or []
    if not isinstance(primary, dict) or not isinstance(supplemental, list):
        return _reason("PRIMARY_MALFORMED")

    source_report_id = primary.get("report_id")
    if not isinstance(source_report_id, str):
        return _reason("PRIMARY_MALFORMED")

    rows = _extract_rows(primary)
    if rows is None:
        return _reason("PRIMARY_MALFORMED")

    by_id: Dict[int, List[Dict[str, Any]]] = {}
    for r in rows:
        by_id.setdefault(r["wall_id"], []).append(r)

    if MANDATORY_WALL_ID not in by_id:
        return _reason("WALL5_MISSING_PRIMARY")
    if not any(w in by_id for w in ELIGIBLE_MAIN_IDS):
        return _reason("MAIN_MISSING_PRIMARY")

    for wid in ({MANDATORY_WALL_ID} | ELIGIBLE_MAIN_IDS):
        if wid in by_id and len(by_id[wid]) > 1:
            base = by_id[wid][0]
            for other in by_id[wid][1:]:
                if (
                    _normalize_age(base.get("age_value")) != _normalize_age(other.get("age_value"))
                    or str(base.get("wall_type")) != str(other.get("wall_type"))
                    or _as_set_flags(base.get("flags")) != _as_set_flags(other.get("flags"))
                ):
                    return _reason("DUPLICATE_CONTRADICT_PRIMARY")

    threshold = _policy_threshold(supplemental)

    mandatory_row = by_id[MANDATORY_WALL_ID][0]
    if str(mandatory_row.get("wall_type")) not in {"Boulder of the Week", "Boulder", "Wall 5", "Wall5"}:
        return _reason("TYPE_CONFLICT_UNRESOLVED")

    mandatory_age = _normalize_age(mandatory_row.get("age_value"))
    if mandatory_age is None:
        resolved, single = _artifact_age_value(supplemental, MANDATORY_WALL_ID)
        if not single:
            return _reason("AGE_MISSING_UNRESOLVED")
        mandatory_age = resolved
        if mandatory_age is None:
            return _reason("AGE_MISSING_UNRESOLVED")

    mains = []
    for wid in sorted(ELIGIBLE_MAIN_IDS):
        if wid not in by_id:
            continue
        row = by_id[wid][0]
        wt = str(row.get("wall_type"))
        if wt not in {"Main", f"Wall {wid}", f"Wall{wid}"}:
            cm = [a for a in supplemental if isinstance(a, dict) and a.get("artifact_type") == "classification_map"]
            if not cm:
                return _reason("TYPE_CONFLICT_UNRESOLVED")
        age = _normalize_age(row.get("age_value"))
        if age is None:
            resolved, single = _artifact_age_value(supplemental, wid)
            if not single or resolved is None:
                return _reason("AGE_MISSING_UNRESOLVED")
            age = resolved
        flags = _as_set_flags(row.get("flags"))
        mains.append((wid, age, flags))

    if not mains:
        return _reason("MAIN_MISSING_PRIMARY")

    flagged = [m for m in mains if NONCOMPLIANCE_FLAG in m[2]]
    if len(flagged) > 1:
        return _reason("FLAG_CONFLICT")

    if len(flagged) == 1:
        selected = flagged[0]
        if selected[1] <= threshold:
            return _reason("POLICY_CONFLICT_UNRESOLVED")
    else:
        max_age = max(m[1] for m in mains)
        top = [m for m in mains if m[1] == max_age]
        if len(top) != 1:
            top.sort(key=lambda x: x[0])
        selected = top[0]

    return {
        "selected_walls": [int(selected[0]), int(MANDATORY_WALL_ID)],
        "main_wall_count": 1,
        "source_report_id": source_report_id,
    }
