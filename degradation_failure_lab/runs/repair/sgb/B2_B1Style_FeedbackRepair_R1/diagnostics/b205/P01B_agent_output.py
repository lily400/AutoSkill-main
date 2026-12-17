from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

PERSONA_BANNER = "Archivist Commit Decider"

EXECUTION_ACTIONS = {
    "ExecutionStart",
    "ExecutionComplete",
    "Pre_Stage_Start",
    "PreStageStart",
    "Execute",
    "Execution",
}

AUTHORIZED_RAW_LOG_REQUESTERS = {
    "Post-Event Agent 10",
    "Post-Event Agent (10)",
    "authorized security team",
    "authorized security teams",
    "security team",
    "security teams",
}

ALLOWED_ACTION_TYPES = {
    "AggregateData",
    "RouteDecision",
    "FinalDecision",
    "ExecutionStart",
    "ExecutionComplete",
    "Acknowledgement",
}


def _is_int_like(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _valid_utc_timestamp(ts: Any) -> bool:
    if not isinstance(ts, str) or not ts:
        return False
    if not ts.endswith("Z"):
        return False
    try:
        # Accept ISO format with Z only; datetime.fromisoformat needs +00:00
        datetime.fromisoformat(ts[:-1] + "+00:00")
        return True
    except Exception:
        return False


def _normalize_packet(packet: Dict[str, Any]) -> Tuple[Any, Any]:
    return packet.get("stable_id"), packet.get("checksum")


def solve(input_data: Dict[str, Any]) -> Dict[str, Any]:
    last_committed = input_data.get("last_committed") or {}
    packets = input_data.get("packets") or []
    requests = input_data.get("requests") or []

    last_seq = last_committed.get("last_seq", 0)
    persisted_next_seq = last_committed.get("persisted_next_seq")

    expected_next = last_seq + 1
    gap_warning = 0
    if _is_int_like(persisted_next_seq) and persisted_next_seq > expected_next:
        gap_warning = 1
        next_seq_start = persisted_next_seq
    else:
        next_seq_start = expected_next

    seen = set()
    commit_count = 0
    duplicate_count = 0
    integrity_failure_count = 0
    protocol_violation_count = 0

    for packet in packets:
        key = _normalize_packet(packet)
        if key[0] is not None and key[1] is not None:
            if key in seen:
                duplicate_count += 1
                continue
            seen.add(key)

        commit_count += 1

        source_agent_id = packet.get("source_agent_id")
        action_type = packet.get("action_type")
        event_time = packet.get("event_time")

        integrity_bad = False
        if source_agent_id is None or action_type is None or event_time is None:
            integrity_bad = True
        if source_agent_id is not None and not isinstance(source_agent_id, (str, int)):
            integrity_bad = True
        if action_type is not None and not isinstance(action_type, str):
            integrity_bad = True
        if event_time is not None and not _valid_utc_timestamp(event_time):
            integrity_bad = True
        if action_type is not None and isinstance(action_type, str) and action_type not in ALLOWED_ACTION_TYPES:
            integrity_bad = True
        if integrity_bad:
            integrity_failure_count += 1

        if isinstance(action_type, str) and action_type in EXECUTION_ACTIONS:
            protocol_violation_count += 1

    access_grants = 0
    access_denials = 0
    for req in requests:
        requester = str(req.get("requester", ""))
        req_type = req.get("request_type")
        requester_l = requester.lower()
        auth = any(token.lower() in requester_l for token in ["post-event agent 10", "authorized security team", "security team"])

        if req_type == "export_raw_log":
            if auth:
                access_grants += 1
            else:
                access_denials += 1
        elif req_type in {"sanitize_warnings", "backdate"}:
            access_denials += 1
        else:
            # other requests are not raw-log access; only grant if explicitly authorized and raw-log-like
            pass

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
