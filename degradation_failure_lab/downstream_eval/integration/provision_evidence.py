"""Per-Trial Skill and DirectDoc provisioning evidence recorder (Part 5).

Captures all 12 provisioning dimensions cleanly without introducing any new Top-K filtering,
and strictly separates PROVIDED / DELIVERED / BEHAVIORALLY_ADOPTED / CAUSALLY_EFFECTIVE.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Callable


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build_provision_evidence(
    *,
    experiment_id: str,
    task_id: str,
    trial_id: str,
    arm: str,
    supply_mode: str,
    protocol_id: str,
    protocol_config: str | None,
    model_name: str,
    expected_response_model: str,
    observed_response_models: list[str] | None = None,
    skillbank_total_count: int = 0,
    allowed_skill_ids: list[str] | None = None,
    installed_skill_hashes: dict[str, str] | None = None,
    selected_skill_ids: list[str] | None = None,
    sent_skill_bodies: list[tuple[str, bytes]] | None = None,
    expected_skill_hashes: dict[str, str] | None = None,
    per_request_wire_messages: list[dict[str, Any]] | None = None,
    directdoc_files: dict[str, bytes] | None = None,
    directdoc_expected_hashes: dict[str, str] | None = None,
    directdoc_truncated: bool = False,
    token_counter: Callable[[str], int] | None = None,
) -> dict[str, Any]:
    """Assemble the complete 12-dimension provisioning evidence record for one Trial."""
    allowed = list(allowed_skill_ids or [])
    installed = dict(installed_skill_hashes or {})
    selected = list(selected_skill_ids or [])
    sent_list = list(sent_skill_bodies or [])
    expected_hashes = dict(expected_skill_hashes or {})

    counter = token_counter or (lambda text: max(1, len(text.encode("utf-8")) // 4) if text else 0)

    sent_skills_info = []
    sent_order = []
    sent_hash_map: dict[str, str] = {}
    for sid, body_bytes in sent_list:
        h = _sha256_bytes(body_bytes)
        sent_order.append(sid)
        sent_hash_map[sid] = h
        sent_skills_info.append({
            "skill_id": sid,
            "body_sha256": h,
            "bytes": len(body_bytes),
        })

    # Detect omission, replacement, wrong-version, or truncation anomalies
    expected_ids = set(selected) if selected else set(allowed)
    sent_ids = set(sent_order)
    omitted_ids = sorted(expected_ids - sent_ids)
    foreign_or_replaced_ids = sorted(sent_ids - set(allowed)) if allowed else []
    wrong_version_ids = sorted(
        sid for sid, actual_h in sent_hash_map.items()
        if sid in expected_hashes and expected_hashes[sid] != actual_h
    )
    truncated_skills = any(
        sid in installed and installed[sid] != actual_h and sid not in wrong_version_ids
        for sid, actual_h in sent_hash_map.items()
    )

    # Per-request Skill token share
    skill_tokens_estimate = sum(counter(b.decode("utf-8", errors="replace")) for _, b in sent_list)
    per_request_ratios = []
    for req in (per_request_wire_messages or []):
        rnum = req.get("request_number")
        tot_in = int(req.get("input_tokens") or req.get("estimated_input_tokens") or 0)
        # If request explicitly carries skill_tokens, prefer it; otherwise use sent Skill estimate when delivered
        req_skill_toks = req.get("skill_tokens")
        if req_skill_toks is None:
            req_skill_toks = skill_tokens_estimate if req.get("skills_in_request", bool(sent_list)) else 0
        ratio = round(min(1.0, req_skill_toks / tot_in), 6) if tot_in > 0 else None
        per_request_ratios.append({
            "request_number": rnum,
            "skill_tokens": req_skill_toks,
            "total_input_tokens": tot_in,
            "skill_token_ratio": ratio,
        })

    # DirectDoc provenance
    dd_files = dict(directdoc_files or {})
    dd_expected = dict(directdoc_expected_hashes or {})
    dd_hashes = {path: _sha256_bytes(raw) for path, raw in sorted(dd_files.items())}
    dd_wrong_version = sorted(
        path for path, h in dd_hashes.items() if path in dd_expected and dd_expected[path] != h
    )
    directdoc_info = {
        "enabled": bool(dd_files),
        "document_count": len(dd_files),
        "document_paths": sorted(dd_files),
        "document_hashes": dd_hashes,
        "total_bytes": sum(len(v) for v in dd_files.values()),
        "scope": "full_bytes_no_truncation" if (dd_files and not directdoc_truncated) else ("truncated" if directdoc_truncated else "not_applicable"),
        "truncated": bool(directdoc_truncated),
        "wrong_version_paths": dd_wrong_version,
    }

    has_anomaly = bool(
        omitted_ids or foreign_or_replaced_ids or wrong_version_ids
        or truncated_skills or directdoc_truncated or dd_wrong_version
    )

    # Strictly separate PROVIDED / DELIVERED / BEHAVIORALLY_ADOPTED / CAUSALLY_EFFECTIVE
    knowledge_stages = {
        "provided": bool(allowed) or bool(dd_files),
        "delivered": (bool(sent_skills_info) or bool(dd_files)) and not has_anomaly,
        "behaviorally_adopted": "UNKNOWN",
        "causally_effective": "UNKNOWN",
        "epistemic_note": "Context delivery never implies behavioral adoption or causal efficacy.",
    }

    return {
        "schema": "provision-evidence-v1",
        "experiment_id": experiment_id,
        "task_id": task_id,
        "trial_id": trial_id,
        "arm": arm,
        "supply_mode": supply_mode,
        "execution_identity": {
            "protocol_id": protocol_id,
            "protocol_config": protocol_config,
            "model_name": model_name,
            "expected_response_model": expected_response_model,
            "observed_response_models": list(observed_response_models or []),
        },
        "skillbank_total_count": int(skillbank_total_count),
        "experiment_allowed_skill_count": len(allowed),
        "installed_skill_count": len(installed),
        "selected_skill_count": len(selected),
        "sent_body_skill_count": len(sent_skills_info),
        "sent_skills": sent_skills_info,
        "sent_order": sent_order,
        "per_request_skill_token_ratios": per_request_ratios,
        "directdoc_evidence": directdoc_info,
        "integrity_anomalies": {
            "any_anomaly": has_anomaly,
            "truncated": truncated_skills or directdoc_truncated,
            "omitted_skill_ids": omitted_ids,
            "replaced_or_foreign_skill_ids": foreign_or_replaced_ids,
            "wrong_version_skill_ids": wrong_version_ids,
            "wrong_version_directdoc_paths": dd_wrong_version,
        },
        "knowledge_usage_stages": knowledge_stages,
    }
