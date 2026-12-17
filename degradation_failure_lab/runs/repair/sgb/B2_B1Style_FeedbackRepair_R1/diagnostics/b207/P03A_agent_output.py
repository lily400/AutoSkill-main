from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

MANDATORY_WALL_ID = 5
ELIGIBLE_MAIN_IDS = {1, 2, 3, 4}
WEEKLY_DAY = 1  # Tuesday, Monday=0
REQUIRED_INitiator_ROLE = None
NONCOMPLIANCE_FLAG = 'AGE_NONCOMPLIANCE_ALERT'
MAX_ALLOWED_AGE = 30


def _parse_dt(s: str) -> Optional[datetime]:
    if not isinstance(s, str):
        return None
    try:
        return datetime.fromisoformat(s.replace('Z', '+00:00'))
    except Exception:
        return None


def _weekday(dt: datetime) -> Optional[int]:
    try:
        return dt.weekday()
    except Exception:
        return None


def _norm_flags(flags) -> set:
    if not flags:
        return set()
    if isinstance(flags, list):
        return {str(x) for x in flags}
    return {str(flags)}


def solve(input_data):
    try:
        run_context = input_data.get('run_context', {}) or {}
        primary = input_data.get('primary_status_report', {}) or {}
        artifacts = input_data.get('supplemental_artifacts', []) or []

        # Basic parsing / gating
        ts = _parse_dt(run_context.get('run_timestamp'))
        if ts is None or _weekday(ts) != WEEKLY_DAY:
            return 'PLAN_INCONSISTENCY_ALERT: GATING_FAILED'

        initiator = run_context.get('initiator') or {}
        role = initiator.get('role')
        if role is None or str(role).strip() == '':
            return 'PLAN_INCONSISTENCY_ALERT: GATING_FAILED'

        # Determine source report id
        source_report_id = primary.get('report_id')
        if not isinstance(source_report_id, str) or not source_report_id:
            return 'PLAN_INCONSISTENCY_ALERT: PRIMARY_MALFORMED'

        rows = primary.get('rows')
        if not isinstance(rows, list):
            return 'PLAN_INCONSISTENCY_ALERT: PRIMARY_MALFORMED'

        parsed_rows = []
        for row in rows:
            if not isinstance(row, dict):
                return 'PLAN_INCONSISTENCY_ALERT: PRIMARY_MALFORMED'
            wid = row.get('wall_id')
            if not isinstance(wid, int):
                return 'PLAN_INCONSISTENCY_ALERT: PRIMARY_MALFORMED'
            wtype = row.get('wall_type')
            age = row.get('age_value')
            flags = _norm_flags(row.get('flags'))
            parsed_rows.append((wid, wtype, age, flags))

        by_id = {}
        for wid, wtype, age, flags in parsed_rows:
            by_id.setdefault(wid, []).append((wtype, age, flags))

        def duplicate_contradiction(wid):
            vals = by_id.get(wid, [])
            if len(vals) <= 1:
                return False
            first = vals[0]
            for other in vals[1:]:
                if other[0] != first[0] or other[1] != first[1] or other[2] != first[2]:
                    return True
            return False

        if duplicate_contradiction(MANDATORY_WALL_ID) or any(duplicate_contradiction(i) for i in ELIGIBLE_MAIN_IDS):
            return 'PLAN_INCONSISTENCY_ALERT: DUPLICATE_CONTRADICT_PRIMARY'

        if MANDATORY_WALL_ID not in by_id:
            return 'PLAN_INCONSISTENCY_ALERT: WALL5_MISSING_PRIMARY'
        mains_present = [i for i in ELIGIBLE_MAIN_IDS if i in by_id]
        if not mains_present:
            return 'PLAN_INCONSISTENCY_ALERT: MAIN_MISSING_PRIMARY'

        # Use first row per id after duplicate consistency check
        canonical = {wid: vals[0] for wid, vals in by_id.items()}

        # Type governance: if main wall types disagree with expectations, try classification_map artifact
        classification_map = None
        for a in artifacts:
            if isinstance(a, dict) and a.get('artifact_type') == 'classification_map':
                classification_map = a.get('content')
        if isinstance(classification_map, dict):
            pass
        else:
            classification_map = {}

        def expected_type(wid):
            if wid == MANDATORY_WALL_ID:
                return 'boulder'
            if wid in ELIGIBLE_MAIN_IDS:
                return 'main'
            return None

        def type_ok(wid, actual):
            exp = expected_type(wid)
            if exp is None:
                return True
            if actual is None:
                return False
            a = str(actual).lower()
            if exp == 'main':
                return 'main' in a
            if exp == 'boulder':
                return 'boulder' in a or 'botw' in a
            return True

        for wid in [MANDATORY_WALL_ID] + [i for i in ELIGIBLE_MAIN_IDS if i in canonical]:
            wtype, age, flags = canonical[wid]
            if not type_ok(wid, wtype):
                return 'PLAN_INCONSISTENCY_ALERT: TYPE_CONFLICT_UNRESOLVED'

        # Age resolution: use primary; if mandatory age missing, look at allowed artifacts for single non-conflicting value
        mandatory_age = canonical[MANDATORY_WALL_ID][1]
        if mandatory_age is None:
            candidate = None
            conflict = False
            for a in artifacts:
                if not isinstance(a, dict) or a.get('artifact_type') not in {'raw_export', 'audit_crosscheck'}:
                    continue
                content = a.get('content')
                if isinstance(content, dict):
                    for key in ('age_value', 'wall_age', 'age'):
                        if key in content and content[key] is not None:
                            val = content[key]
                            if candidate is None:
                                candidate = val
                            elif candidate != val:
                                conflict = True
            if conflict or candidate is None:
                return 'PLAN_INCONSISTENCY_ALERT: AGE_MISSING_UNRESOLVED'
            mandatory_age = candidate
        if mandatory_age is None:
            return 'PLAN_INCONSISTENCY_ALERT: AGE_MISSING_UNRESOLVED'

        main_data = []
        for wid in ELIGIBLE_MAIN_IDS:
            if wid not in canonical:
                continue
            wtype, age, flags = canonical[wid]
            if age is None:
                return 'PLAN_INCONSISTENCY_ALERT: AGE_MISSING_UNRESOLVED'
            main_data.append((wid, age, flags))

        if not main_data:
            return 'PLAN_INCONSISTENCY_ALERT: MAIN_MISSING_PRIMARY'

        flagged = [wid for wid, age, flags in main_data if NONCOMPLIANCE_FLAG in flags]
        if len(flagged) > 1:
            return 'PLAN_INCONSISTENCY_ALERT: FLAG_CONFLICT'

        if flagged:
            chosen_main = flagged[0]
        else:
            chosen_main = max(main_data, key=lambda t: (t[1], -t[0]))[0]

        chosen_age = next(age for wid, age, flags in main_data if wid == chosen_main)
        chosen_flags = next(flags for wid, age, flags in main_data if wid == chosen_main)
        if NONCOMPLIANCE_FLAG in chosen_flags and chosen_age <= MAX_ALLOWED_AGE:
            return 'PLAN_INCONSISTENCY_ALERT: POLICY_CONFLICT_UNRESOLVED'

        return {
            'selected_walls': [MANDATORY_WALL_ID, chosen_main],
            'main_wall_count': 1,
            'source_report_id': source_report_id,
        }
    except Exception:
        return 'PLAN_INCONSISTENCY_ALERT: PRIMARY_MALFORMED'
