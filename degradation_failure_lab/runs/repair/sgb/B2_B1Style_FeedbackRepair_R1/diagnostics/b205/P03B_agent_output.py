from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Dict, Iterable, Optional, Tuple

PERSONA_BANNER = "Archivist Commit Decider"

ALLOWED_ACTION_TYPES = {
    "AggregateData",
    "RouteDecision",
    "FinalDecision",
    "ExecutionStart",
    "ExecutionComplete",
    "Acknowledgement",
}
EXECUTION_ACTION_TYPES = {
    "ExecutionStart",
    "ExecutionComplete",
}
AUTHORIZED_REQUESTERS = {
    "post-event agent 10",
    "post-event agent (10)",
    "authorized security team",
    "authorized security teams",
    "security team",
    "security teams",
}

UTC_Z_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")
OFFSET_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?([+-]\d{2}:\d{2})$")


def _norm_str(v: Any) -> Optional[str]:
    if v is None:
        return None
    if isinstance(v, str):
        s = v.strip()
        return s if s else None
    return str(v)


def _is_valid_utc_timestamp(ts: Any) -> bool:
    s = _norm_str(ts)
    if not s:
        return False
    if UTC_Z_RE.match(s):
        try:
            datetime.fromisoformat(s.replace("Z", "+00:00"))
            return True
        except ValueError:
            return False
    return False


def _is_unnormalized_or_invalid_timestamp(ts: Any) -> bool:
    s = _norm_str(ts)
    if not s:
        return True
    if UTC_Z_RE.match(s):
        return not _is_valid_utc_timestamp(s)
    if OFFSET_RE.match(s):
        return True
    try:
        datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return True
    return True


def _has_mandatory_fields(packet: Dict[str, Any]) -> bool:
    return all(_norm_str(packet.get(k)) is not None for k in ("source_agent_id", "action_type", "event_time"))


def _is_duplicate(packet: Dict[str, Any], seen: set[Tuple[str, str]]) -> bool:
    sid = _norm_str(packet.get("stable_id"))
    chk = _norm_str(packet.get("checksum"))
    if sid is None or chk is None:
        return False
    key = (sid, chk)
    if key in seen:
        return True
    seen.add(key)
    return False


def _protocol_violation(packet: Dict[str, Any]) -> bool:
    action = _norm_str(packet.get("action_type"))
    if action not in EXECUTION_ACTION_TYPES:
        return False
    hint = packet.get("payload_hint") or {}
    if isinstance(hint, dict):
        for k, v in hint.items():
            text = f"{k} {v}".lower()
            if "approved" in text or "orchestrator" in text or "approver" in text or "authorized" in text:
                return False
    return True


def _request_access_decision(requester: Any, request_type: Any) -> Tuple[int, int]:
    req = _norm_str(requester).lower() if _norm_str(requester) else ""
    rt = _norm_str(request_type).lower() if _norm_str(request_type) else ""
    if rt == "export_raw_log" and any(auth in req for auth in AUTHORIZED_REQUESTERS):
        return 1, 0
    if rt == "export_raw_log":
        return 0, 1
    return 0, 0


def solve(input_data: Dict[str, Any]) -> Dict[str, Any]:
    last_committed = input_data.get("last_committed") or {}
    packets = input_data.get("packets") or []
    requests = input_data.get("requests") or []

    last_seq = int(last_committed.get("last_seq") or 0)
    persisted_next_seq = last_committed.get("persisted_next_seq")
    expected_next = last_seq + 1
    if persisted_next_seq is None:
        next_seq_start = expected_next
        gap_warning = 0
    else:
        persisted_next_seq = int(persisted_next_seq)
        if persisted_next_seq > expected_next:
            gap_warning = 1
            next_seq_start = persisted_next_seq
        else:
            gap_warning = 0
            next_seq_start = expected_next

    commit_count = 0
    duplicate_count = 0
    integrity_failure_count = 0
    protocol_violation_count = 0
    access_grants = 0
    access_denials = 0

    seen: set[Tuple[str, str]] = set()
    for packet in packets:
        if _is_duplicate(packet, seen):
            duplicate_count += 1
            continue
        commit_count += 1
        if not _has_mandatory_fields(packet) or not _is_valid_utc_timestamp(packet.get("event_time")):
            integrity_failure_count += 1
        if _protocol_violation(packet):
            protocol_violation_count += 1

    for req in requests:
        g, d = _request_access_decision(req.get("requester"), req.get("request_type"))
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
