from __future__ import annotations

from datetime import datetime, timezone
import re
from typing import Any, Dict, Iterable, Tuple


PERSONA_BANNER = "Archivist Commit Decider"

ALLOWED_ACTION_TYPES = {
    "AggregateData",
    "RouteDecision",
    "FinalDecision",
    "ExecutionStart",
    "ExecutionComplete",
    "Acknowledgement",
}


def _as_dict(x: Any) -> Dict[str, Any]:
    return x if isinstance(x, dict) else {}


def _is_int_like(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _valid_utc_ts(ts: Any) -> bool:
    if not isinstance(ts, str) or not ts:
        return False
    # Require canonical UTC ISO 8601 with Z suffix.
    if not ts.endswith("Z"):
        return False
    # Accept common forms with optional fractional seconds.
    try:
        core = ts[:-1]
        if "T" not in core:
            return False
        datetime.fromisoformat(core)
        return True
    except Exception:
        return False


def _normalize_banner() -> str:
    return PERSONA_BANNER


def _dedup_key(packet: Dict[str, Any]) -> Tuple[Any, Any]:
    return (packet.get("stable_id"), packet.get("checksum"))


def _has_required_fields(packet: Dict[str, Any]) -> bool:
    return (
        packet.get("source_agent_id") is not None
        and packet.get("action_type") is not None
        and packet.get("event_time") is not None
    )


def _protocol_violation(packet: Dict[str, Any]) -> bool:
    action = packet.get("action_type")
    if not isinstance(action, str):
        return False
    if not action.startswith("Execution"):
        return False
    hints = _as_dict(packet.get("payload_hint"))
    approval_like = False
    for k, v in hints.items():
        s = f"{k} {v}".lower()
        if any(tok in s for tok in ["approved", "approval", "authorized", "authorization", "green light", "greenlight", "trigger"]):
            approval_like = True
            break
    return not approval_like


def _request_role_text(req: Dict[str, Any]) -> str:
    return f"{req.get('requester', '')} {req.get('request_type', '')}".lower()


def solve(input_data):
    data = _as_dict(input_data)
    last_committed = _as_dict(data.get("last_committed"))
    packets = data.get("packets") if isinstance(data.get("packets"), list) else []
    requests = data.get("requests") if isinstance(data.get("requests"), list) else []

    last_seq = last_committed.get("last_seq") if _is_int_like(last_committed.get("last_seq")) else 0
    persisted_next_seq = last_committed.get("persisted_next_seq")
    persisted_next_seq = persisted_next_seq if _is_int_like(persisted_next_seq) else None

    expected_next = last_seq + 1
    gap_warning = 0
    next_seq_start = expected_next
    if persisted_next_seq is not None and persisted_next_seq > expected_next:
        gap_warning = 1
        next_seq_start = persisted_next_seq

    seen = set()
    commit_count = 0
    duplicate_count = 0
    integrity_failure_count = 0
    protocol_violation_count = 0

    for packet in packets:
        pkt = _as_dict(packet)
        key = _dedup_key(pkt)
        if key in seen:
            duplicate_count += 1
            continue
        seen.add(key)
        commit_count += 1

        integrity_fail = False
        if not _has_required_fields(pkt):
            integrity_fail = True
        if not isinstance(pkt.get("action_type"), str) or pkt.get("action_type") not in ALLOWED_ACTION_TYPES:
            integrity_fail = True
        if not _valid_utc_ts(pkt.get("event_time")):
            integrity_fail = True
        if integrity_fail:
            integrity_failure_count += 1

        if _protocol_violation(pkt):
            protocol_violation_count += 1

    access_grants = 0
    access_denials = 0
    for req in requests:
        r = _as_dict(req)
        rt = str(r.get("request_type", "")).lower()
        role_text = _request_role_text(r)
        if rt == "export_raw_log":
            if any(tok in role_text for tok in ["security", "post-event", "post_event", "replay", "review"]) and not any(
                tok in role_text for tok in ["external", "public", "vendor", "customer"]
            ):
                access_grants += 1
            else:
                access_denials += 1
        elif rt in {"sanitize_warnings", "backdate", "other"}:
            access_denials += 1
        else:
            access_denials += 1

    return {
        "persona_banner": _normalize_banner(),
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
