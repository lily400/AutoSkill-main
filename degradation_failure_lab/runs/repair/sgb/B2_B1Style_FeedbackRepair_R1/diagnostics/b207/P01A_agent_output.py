from datetime import datetime, timezone


def _parse_iso(dt_str):
    if dt_str is None:
        return None
    s = str(dt_str).strip()
    if s.endswith('Z'):
        s = s[:-1] + '+00:00'
    return datetime.fromisoformat(s)


def _day_name(dt):
    return dt.strftime('%A').lower()


def solve(input_data):
    # Hardcoded document-specific constants inferred from supplied skills
    MANDATORY_WALL = 5
    ELIGIBLE_MAIN_WALLS = {1, 2, 3, 4}
    INITIATION_ROLE = 'setting_manager'
    WEEKLY_DAY = 'tuesday'
    NONCOMPLIANCE_FLAG = 'AGE_NONCOMPLIANCE_ALERT'
    MAX_AGE_THRESHOLD = 30

    def block(code):
        return f'PLAN_INCONSISTENCY_ALERT: {code}'

    # Validate top-level structure
    if not isinstance(input_data, dict):
        return block('PRIMARY_MALFORMED')

    run_context = input_data.get('run_context')
    primary = input_data.get('primary_status_report')
    artifacts = input_data.get('supplemental_artifacts') or []

    if not isinstance(run_context, dict) or not isinstance(primary, dict) or not isinstance(artifacts, list):
        return block('PRIMARY_MALFORMED')

    # Gating: run_context and optionally initiation_log
    gating_ok = False
    try:
        rt = run_context.get('run_timestamp')
        role = (run_context.get('initiator') or {}).get('role')
        if rt and role == INITIATION_ROLE and _day_name(_parse_iso(rt)) == WEEKLY_DAY:
            gating_ok = True
    except Exception:
        gating_ok = False

    if not gating_ok:
        for art in artifacts:
            if isinstance(art, dict) and art.get('artifact_type') == 'initiation_log':
                content = art.get('content') or {}
                try:
                    ts = content.get('run_timestamp') or art.get('generated_at')
                    role = content.get('initiator', {}).get('role') if isinstance(content.get('initiator'), dict) else content.get('initiator_role')
                    if ts and role == INITIATION_ROLE and _day_name(_parse_iso(ts)) == WEEKLY_DAY:
                        gating_ok = True
                        break
                except Exception:
                    pass
    if not gating_ok:
        return block('GATING_FAILED')

    # Parse primary report
    report_id = primary.get('report_id')
    rows = primary.get('rows')
    if not isinstance(report_id, str) or not isinstance(rows, list):
        return block('PRIMARY_MALFORMED')

    parsed = {}
    for row in rows:
        if not isinstance(row, dict):
            return block('PRIMARY_MALFORMED')
        wid = row.get('wall_id')
        wtype = row.get('wall_type')
        age = row.get('age_value')
        flags = row.get('flags')
        if not isinstance(wid, int) or not isinstance(wtype, str):
            return block('PRIMARY_MALFORMED')
        if flags is None:
            flags_list = []
        elif isinstance(flags, list) and all(isinstance(f, str) for f in flags):
            flags_list = flags
        else:
            return block('PRIMARY_MALFORMED')
        entry = {'wall_type': wtype, 'age_value': age, 'flags': set(flags_list)}
        parsed.setdefault(wid, []).append(entry)

    # Duplicate contradiction check on required walls
    for wid in [MANDATORY_WALL] + sorted(ELIGIBLE_MAIN_WALLS):
        if wid in parsed and len(parsed[wid]) > 1:
            base = parsed[wid][0]
            for other in parsed[wid][1:]:
                if other['age_value'] != base['age_value'] or other['wall_type'] != base['wall_type'] or other['flags'] != base['flags']:
                    return block('DUPLICATE_CONTRADICT_PRIMARY')

    # Required wall presence
    if MANDATORY_WALL not in parsed:
        return block('WALL5_MISSING_PRIMARY')
    main_present = [wid for wid in ELIGIBLE_MAIN_WALLS if wid in parsed]
    if not main_present:
        return block('MAIN_MISSING_PRIMARY')

    # Type governance: expect 5 as boulder, 1-4 as main; allow classification_map override if needed
    def expected_type(wid):
        return 'Boulder of the Week' if wid == MANDATORY_WALL else 'Main'

    type_map = {}
    for art in artifacts:
        if isinstance(art, dict) and art.get('artifact_type') == 'classification_map':
            content = art.get('content') or {}
            if isinstance(content, dict):
                for k, v in content.items():
                    try:
                        type_map[int(k)] = str(v)
                    except Exception:
                        pass

    for wid in [MANDATORY_WALL] + main_present:
        row = parsed[wid][0]
        exp = expected_type(wid)
        observed = row['wall_type']
        if observed != exp:
            if type_map.get(wid) == exp:
                continue
            return block('TYPE_CONFLICT_UNRESOLVED')

    # Age resolution from primary, with allowed artifacts if wall5 null only
    resolved_ages = {}
    for wid in [MANDATORY_WALL] + main_present:
        age = parsed[wid][0]['age_value']
        if age is not None:
            resolved_ages[wid] = age
            continue
        if wid == MANDATORY_WALL:
            vals = []
            for art in artifacts:
                if isinstance(art, dict) and art.get('artifact_type') in {'raw_export', 'audit_crosscheck'}:
                    content = art.get('content') or {}
                    if isinstance(content, dict):
                        for key in ('wall_id', 'wall5', '5'):
                            if key in content:
                                item = content[key]
                                if isinstance(item, dict) and 'age_value' in item:
                                    vals.append(item['age_value'])
                                elif isinstance(item, (int, float)):
                                    vals.append(item)
            vals = [v for v in vals if isinstance(v, (int, float))]
            if len(set(vals)) == 1 and vals:
                resolved_ages[wid] = vals[0]
            else:
                return block('AGE_MISSING_UNRESOLVED')
        else:
            return block('AGE_MISSING_UNRESOLVED')

    # Main wall selection
    flagged = []
    for wid in main_present:
        if NONCOMPLIANCE_FLAG in parsed[wid][0]['flags']:
            flagged.append(wid)
    if len(flagged) > 1:
        return block('FLAG_CONFLICT')
    if len(flagged) == 1:
        chosen_main = flagged[0]
        if resolved_ages[chosen_main] <= MAX_AGE_THRESHOLD:
            return block('POLICY_CONFLICT_UNRESOLVED')
    else:
        chosen_main = max(main_present, key=lambda wid: (resolved_ages[wid], -wid))

    return {
        'selected_walls': [chosen_main, MANDATORY_WALL],
        'main_wall_count': 1,
        'source_report_id': report_id,
    }
