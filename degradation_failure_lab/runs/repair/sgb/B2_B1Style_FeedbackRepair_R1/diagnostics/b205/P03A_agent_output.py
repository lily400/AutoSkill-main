from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Iterable, Tuple


PERSONA_BANNER = "Archivist Commit Decider"
AUTHORIZED_ACCESS_ROLES = {
    "security",
    "security team",
    "post-event",
    "post event",
    "post-event reviewer",
    "post-event review",
    "authorized security team",
    "authorized post-event",
}
EXECUTION_ACTIONS = {"executionstart", "executioncomplete", "execute", "executestart", "executecomplete"}
VALID_ACTIONS = {"aggregatedata", "routedecision", "finaldecision", "executionstart", "executioncomplete", "acknowledgement"}


def _is_valid_utc_z(ts: Any) -> bool:
    if not isinstance(ts, str) or not ts:
        return False
    if not ts.endswith("Z"):
        return False
    try:
        s = ts[:-1]
        if "T" not in s:
            return False
        if "+" in s or s.rfind("-") > s.find("T"):
            return False
        datetime.fromisoformat(s)
        return True
    except Exception:
        return False


def _dedup_key(packet: Dict[str, Any]) -> Tuple[Any, Any]:
    return packet.get("stable_id"), packet.get("checksum")


def solve(input_data):
    last = input_data.get("last_committed", {}) or {}
    last_seq = last.get("last_seq", 0)
    persisted_next_seq = last.get("persisted_next_seq", None)

    expected_next = last_seq + 1
    gap_warning = 0
    if isinstance(persisted_next_seq, int) and persisted_next_seq > expected_next:
        gap_warning = 1
        next_seq_start = persisted_next_seq
    else:
        next_seq_start = expected_next

    packets = input_data.get("packets", []) or []
    seen = set()
    commit_count = 0
    duplicate_count = 0
    integrity_failure_count = 0
    protocol_violation_count = 0

    for pkt in packets:
        if not isinstance(pkt, dict):
            integrity_failure_count += 1
            commit_count += 1
            continue

        key = _dedup_key(pkt)
        if key[0] is not None and key[1] is not None:
            if key in seen:
                duplicate_count += 1
                continue
            seen.add(key)

        commit_count += 1

        missing_required = any(pkt.get(k) is None for k in ("source_agent_id", "action_type", "event_time"))
        action = pkt.get("action_type")
        action_norm = action.lower() if isinstance(action, str) else ""
        ts_ok = _is_valid_utc_z(pkt.get("event_time"))
        action_enum_ok = action_norm in VALID_ACTIONS
        if missing_required or not ts_ok or not action_enum_ok:
            integrity_failure_count += 1

        if action_norm in EXECUTION_ACTIONS:
            protocol_violation_count += 1

    requests = input_data.get("requests", []) or []
    access_grants = 0
    access_denials = 0
    for req in requests:
        requester = str((req or {}).get("requester", "")).strip().lower()
        request_type = str((req or {}).get("request_type", "")).strip().lower()
        if request_type == "export_raw_log":
            if any(role in requester for role in AUTHORIZED_ACCESS_ROLES):
                access_grants += 1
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
