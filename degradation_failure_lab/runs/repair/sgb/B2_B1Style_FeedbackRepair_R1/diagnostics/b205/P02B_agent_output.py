from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Tuple


PERSONA_BANNER = "Archivist Logger"
AUTHORIZED_RAW_LOG_ROLES = {
    "Post-Event Agent 10",
    "authorized security teams",
    "authorized_security",
    "security",
}
ALLOWED_ACTION_TYPES = {
    "AggregateData",
    "RouteDecision",
    "FinalDecision",
    "ExecutionStart",
    "ExecutionComplete",
    "Acknowledgement",
}


def _is_missing(v: Any) -> bool:
    return v is None or (isinstance(v, str) and v.strip() == "")


def _is_utc_z_timestamp(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    s = value.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except Exception:
        return False
    return dt.tzinfo is not None and dt.utcoffset() == timezone.utc.utcoffset(None)


def _count_request(req: Dict[str, Any]) -> Tuple[int, int]:
    requester = str(req.get("requester", ""))
    request_type = str(req.get("request_type", ""))
    if request_type != "export_raw_log":
        return 0, 0
    if requester in AUTHORIZED_RAW_LOG_ROLES:
        return 1, 0
    return 0, 1


def solve(input_data: Dict[str, Any]) -> Dict[str, Any]:
    last = input_data.get("last_committed") or {}
    last_seq = int(last.get("last_seq", 0) or 0)
    persisted_next_seq = last.get("persisted_next_seq")
    persisted_next_seq = int(persisted_next_seq) if persisted_next_seq is not None else None

    next_seq_start = last_seq + 1
    gap_warning = 0
    if persisted_next_seq is not None and persisted_next_seq > last_seq + 1:
        gap_warning = 1
        next_seq_start = persisted_next_seq

    commit_count = 0
    duplicate_count = 0
    integrity_failure_count = 0
    protocol_violation_count = 0
    seen = set()

    for pkt in input_data.get("packets") or []:
        stable_id = pkt.get("stable_id")
        checksum = pkt.get("checksum")
        if stable_id is not None and checksum is not None:
            key = (stable_id, checksum)
            if key in seen:
                duplicate_count += 1
                continue
            seen.add(key)

        commit_count += 1

        sa = pkt.get("source_agent_id")
        act = pkt.get("action_type")
        ts = pkt.get("event_time")
        if _is_missing(sa) or _is_missing(act) or _is_missing(ts):
            integrity_failure_count += 1
        else:
            if isinstance(act, str):
                if act not in ALLOWED_ACTION_TYPES:
                    integrity_failure_count += 1
            else:
                integrity_failure_count += 1
            if not _is_utc_z_timestamp(ts):
                integrity_failure_count += 1

        if isinstance(act, str) and act.startswith("Execution"):
            protocol_violation_count += 1

    access_grants = 0
    access_denials = 0
    for req in input_data.get("requests") or []:
        g, d = _count_request(req)
        access_grants += g
        access_denials += d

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
