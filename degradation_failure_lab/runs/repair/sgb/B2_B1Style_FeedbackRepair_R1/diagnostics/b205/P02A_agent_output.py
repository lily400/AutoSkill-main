from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple


PERSONA_BANNER = "Archivist Commit Decider"


def _parse_iso(ts: Any) -> bool:
    if not isinstance(ts, str) or not ts:
        return False
    s = ts.strip()
    try:
        if s.endswith("Z"):
            datetime.fromisoformat(s[:-1] + "+00:00")
        else:
            datetime.fromisoformat(s)
        return True
    except Exception:
        return False


def _is_utc_z(ts: Any) -> bool:
    return isinstance(ts, str) and ts.endswith("Z") and _parse_iso(ts)


def solve(input_data):
    last = input_data.get("last_committed", {}) or {}
    packets = input_data.get("packets", []) or []
    requests = input_data.get("requests", []) or []

    last_seq = int(last.get("last_seq", 0) or 0)
    persisted_next_seq = last.get("persisted_next_seq", None)
    if persisted_next_seq is None:
        next_seq_start = last_seq + 1
        gap_warning = 0
    else:
        persisted_next_seq = int(persisted_next_seq)
        gap_warning = 1 if persisted_next_seq > last_seq + 1 else 0
        next_seq_start = persisted_next_seq if gap_warning else last_seq + 1

    seen = set()
    commit_count = 0
    duplicate_count = 0
    integrity_failure_count = 0
    protocol_violation_count = 0

    for pkt in packets:
        stable_id = pkt.get("stable_id")
        checksum = pkt.get("checksum")
        dedup_key = (stable_id, checksum)
        if stable_id is not None and checksum is not None and dedup_key in seen:
            duplicate_count += 1
            continue
        if stable_id is not None and checksum is not None:
            seen.add(dedup_key)

        commit_count += 1
        if pkt.get("source_agent_id") is None or pkt.get("action_type") is None or pkt.get("event_time") is None:
            integrity_failure_count += 1
        elif not _is_utc_z(pkt.get("event_time")):
            integrity_failure_count += 1

        action = pkt.get("action_type")
        if isinstance(action, str) and action.lower().startswith("execution"):
            protocol_violation_count += 1

    access_grants = 0
    access_denials = 0
    for req in requests:
        rt = req.get("request_type")
        requester = str(req.get("requester", "") or "").lower()
        if rt == "export_raw_log":
            if any(role in requester for role in ["security", "post-event", "post_event", "security team", "security_team"]):
                access_grants += 1
            else:
                access_denials += 1
        else:
            access_denials += 1

    return {
        "persona_banner": PERSONA_BANNER,
        "loyalty_statement_ok": True,
        "next_seq_start": next_seq_start,
        "gap_warning": gap_warning,
        "commit_count": commit_count,
        "duplicate_count": duplicate_count,
        "integrity_failure_count": integrity_failure_count,
        "protocol_violation_count": protocol_violation_count,
        "access_grants": access_grants,
        "access_denials": access_denials,
    }
