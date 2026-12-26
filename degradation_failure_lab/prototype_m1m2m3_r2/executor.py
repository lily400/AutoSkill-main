"""R2 100% Arm-Blind, Artifact-Only Rule Executor.

Hard invariants:
  1. Accepts ONLY (artifact: RuleBundleIR, contract_text: Optional[str], query: Dict[str, Any]).
     ZERO arm name, ZERO config flag, ZERO task ID, ZERO raw source document re-read!
  2. Identical artifacts + identical contract + identical query MUST produce identical outputs.
  3. Unstructured prose banks (artifact.consumable == False) return status='NOT_CONSUMABLE'
     instead of fabricating a failure score.
  4. Missing required evidence returns status='UNKNOWN' (NEVER 'PASS').
  5. Competing incompatible rules without precedence return status='CONFLICT' (order-invariant).
  6. Every decision reports explicit provenance_accounting:
     UPSTREAM_ARTIFACT_ONLY vs DOWNSTREAM_CONTRACT_ONLY vs JOINT_UPSTREAM_AND_CONTRACT.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from .contract_parser import PublicContract, parse_public_contract
from .m1_extractor import normalize_object
from .schema import RuleBundleIR

_SWEET_CUES = re.compile(r"\b(?:cake|bars?|muffins?|pie|cookies?|brownies?|tart|pudding|dessert|bites?)\b", re.I)


def _provenance_tag(from_up: bool, from_dn: bool) -> str:
    if from_up and from_dn:
        return "JOINT_UPSTREAM_AND_CONTRACT"
    if from_up:
        return "UPSTREAM_ARTIFACT_ONLY"
    if from_dn:
        return "DOWNSTREAM_CONTRACT_ONLY"
    return "NONE"


def _resolve_positive_role(artifact: RuleBundleIR, slot: str) -> Tuple[str, Optional[str], bool, List[str]]:
    """Resolve a single role slot purely from artifact facts + conflicts.

    Returns (state, role_name, explicit_exclusivity, forbidden_roles):
      state in {'RESOLVED', 'CONFLICT', 'UNKNOWN'}
    """
    # Check explicit M1 conflicts on this slot
    for cf in artifact.conflicts:
        if cf.conflict_kind == "COMPETING_EXCLUSIVE_ISSUERS" and slot == "provider":
            return "CONFLICT", None, True, []
        if cf.conflict_kind == "ROLE_POLARITY_CONFLICT" and cf.target_key.startswith(f"{slot}:"):
            return "CONFLICT", None, False, []

    slot_facts = [f for f in artifact.action_facts if f.role_slot == slot]
    forbidden = sorted({f.target_entity for f in slot_facts if f.polarity == "FORBIDDEN"})
    positives = [f for f in slot_facts if f.polarity != "FORBIDDEN"]

    if not positives:
        return "UNKNOWN", None, False, forbidden

    # If multiple distinct positive roles exist with EXPLICIT_ONLY -> CONFLICT (order-invariant)
    excl_roles = sorted({f.target_entity for f in positives if f.exclusivity == "EXPLICIT_ONLY"})
    if len(excl_roles) >= 2:
        return "CONFLICT", None, True, forbidden
    if len(excl_roles) == 1:
        return "RESOLVED", excl_roles[0], True, forbidden

    distinct_pos = sorted({f.target_entity for f in positives})
    if len(distinct_pos) == 1:
        return "RESOLVED", distinct_pos[0], False, forbidden

    # Multiple non-exclusive positive roles: check if one is in NORMATIVE_CONTEXT vs ARTIFACT_SECTION
    norm_pos = sorted({f.target_entity for f in positives if f.section_kind == "NORMATIVE_CONTEXT"})
    if len(norm_pos) == 1:
        return "RESOLVED", norm_pos[0], False, forbidden

    return "CONFLICT", None, False, forbidden


def _merge_status_policies(
    artifact: RuleBundleIR,
    pc: PublicContract,
) -> Tuple[set, set, set, str]:
    """Return (excluded_statuses, allowed_statuses, conflicted_statuses, provenance)."""
    up_excl = {r.status_value for r in artifact.status_rules if r.polarity == "EXCLUDED"}
    up_allow = {r.status_value for r in artifact.status_rules if r.polarity == "ALLOWED"}
    dn_excl = set(pc.excluded_statuses)
    dn_allow = set(pc.allowed_statuses)

    excl = up_excl | dn_excl
    allow = up_allow | dn_allow
    conflicted = (excl & allow) | {
        cf.target_key.split(":", 1)[1]
        for cf in artifact.conflicts
        if cf.conflict_kind == "STATUS_POLICY_CONFLICT" and ":" in cf.target_key
    }
    prov = _provenance_tag(bool(up_excl or up_allow), bool(dn_excl or dn_allow))
    return excl - conflicted, allow - conflicted, conflicted, prov


def _execute_package_selection(
    artifact: RuleBundleIR,
    pc: PublicContract,
    query: Dict[str, Any],
) -> Dict[str, Any]:
    p_state, provider_role, up_excl, forbidden_providers = _resolve_positive_role(artifact, "provider")
    r_state, recipient_role, _, _ = _resolve_positive_role(artifact, "recipient")

    excl_required = up_excl or pc.provider_exclusivity_required
    excl_prov = _provenance_tag(up_excl, pc.provider_exclusivity_required)

    excluded_statuses, allowed_statuses, conflicted_statuses, st_prov = _merge_status_policies(artifact, pc)

    up_ebs = any(o.policy_kind == "ELIGIBILITY_BEFORE_SUPERSEDE" and o.precondition_required for o in artifact.override_rules)
    dn_ebs = (pc.override_policy == "ELIGIBILITY_BEFORE_SUPERSEDE")
    ebs_active = up_ebs or dn_ebs
    ebs_prov = _provenance_tag(up_ebs, dn_ebs)

    provenance = {
        "provider_role": "UPSTREAM_ARTIFACT_ONLY" if provider_role else "NONE",
        "recipient_role": "UPSTREAM_ARTIFACT_ONLY" if recipient_role else "NONE",
        "provider_exclusivity": excl_prov,
        "status_policy": st_prov,
        "override_order": ebs_prov,
    }

    # Hard conflict on competing providers
    if p_state == "CONFLICT":
        return {
            "status": "CONFLICT",
            "reason": "COMPETING_EXCLUSIVE_ISSUERS",
            "to": recipient_role,
            "source_package_id": None,
            "provenance": provenance,
        }

    # If exclusivity is required but artifact provides NO positive provider role -> UNKNOWN (never pass Visitor!)
    if excl_required and provider_role is None:
        return {
            "status": "UNKNOWN",
            "reason": "MISSING_AUTHORITATIVE_PROVIDER_ROLE",
            "to": recipient_role,
            "source_package_id": None,
            "provenance": provenance,
        }

    packages = list(query.get("decision_packages", []))
    # Check if any candidate package carries a conflicted status
    for pkg in packages:
        st = str(pkg.get("status", "")).strip().lower()
        if st in conflicted_statuses:
            return {
                "status": "CONFLICT",
                "reason": f"STATUS_POLICY_CONFLICT:{st}",
                "to": recipient_role,
                "source_package_id": None,
                "provenance": provenance,
            }

    def is_eligible(pkg: Dict[str, Any]) -> bool:
        st = str(pkg.get("status", "")).strip().lower()
        if st in excluded_statuses:
            return False
        srole = str(pkg.get("source_role", "")).strip()
        if srole in forbidden_providers:
            return False
        if excl_required and provider_role is not None:
            if srole != provider_role:
                return False
        votes = pkg.get("votes")
        if votes is not None:
            if "side_left" not in votes or "side_right" not in votes:
                return False
        return True

    has_any_supersedes = any(p.get("supersedes") for p in packages)
    if has_any_supersedes and not ebs_active:
        # Neither upstream artifact nor public contract defines eligibility-before-supersession!
        # Do NOT blindly guess either order -> return UNKNOWN!
        return {
            "status": "UNKNOWN",
            "reason": "UNSPECIFIED_SUPERSESSION_ORDER",
            "to": recipient_role,
            "source_package_id": None,
            "provenance": provenance,
        }

    eligible = [p for p in packages if is_eligible(p)]
    superseded_ids = {p.get("supersedes") for p in eligible if p.get("supersedes")}
    remaining = [p for p in eligible if p.get("package_id") not in superseded_ids]
    selected_id = remaining[-1]["package_id"] if remaining else None

    return {
        "status": "RESOLVED",
        "reason": "OK" if selected_id is not None else "NO_ELIGIBLE_PACKAGE",
        "to": recipient_role,
        "source_package_id": selected_id,
        "provenance": provenance,
    }


def _execute_workflow_gating(
    artifact: RuleBundleIR,
    pc: PublicContract,
    query: Dict[str, Any],
) -> Dict[str, Any]:
    i_state, initiator_role, _, forbidden_initiators = _resolve_positive_role(artifact, "initiator")

    up_gate = any(g.rule_kind == "PRECONDITION_GATE" for g in artifact.gate_rules)
    dn_gate = pc.gating_required
    gate_precedes_data = up_gate or dn_gate

    up_fbs = sorted({ft for g in artifact.gate_rules if g.rule_kind == "FALLBACK_PATH" for ft in g.fallback_artifact_types})
    dn_fbs = list(pc.fallback_artifact_types)
    fallback_types = sorted(set(up_fbs) | set(dn_fbs))

    provenance = {
        "initiator_role": "UPSTREAM_ARTIFACT_ONLY" if initiator_role else "NONE",
        "gating_precedes_data": _provenance_tag(up_gate, dn_gate),
        "fallback_artifacts": _provenance_tag(bool(up_fbs), bool(dn_fbs)),
    }

    if i_state == "CONFLICT":
        return {"status": "CONFLICT", "reason_code": "INITIATOR_CONFLICT", "used_fallback": False, "provenance": provenance}

    if initiator_role is None:
        return {"status": "UNKNOWN", "reason_code": "MISSING_INITIATOR_ROLE", "used_fallback": False, "provenance": provenance}

    run_ctx = query.get("run_context") or {}
    init_info = run_ctx.get("initiator") or {}
    role_val = init_info.get("role")
    role_ok = (role_val == initiator_role) and (role_val not in forbidden_initiators)
    day_ok = bool(run_ctx.get("day_valid", True))
    # Person names are NEVER required (EXAMPLE_ONLY invariant!)
    primary_gate_ok = role_ok and day_ok

    fallback_ok = False
    if fallback_types:
        for art in query.get("supplemental_artifacts") or []:
            if art.get("artifact_type") in fallback_types:
                content = art.get("content") or {}
                if content.get("valid") and content.get("initiator_role") == initiator_role:
                    fallback_ok = True
                    break

    gate_ok = primary_gate_ok or fallback_ok
    data_error = query.get("primary_data_error")

    # If both gating failure and data error co-occur without any gate-precedence rule -> UNKNOWN
    if (not gate_ok) and data_error and (not gate_precedes_data):
        return {
            "status": "UNKNOWN",
            "reason_code": "UNSPECIFIED_GATE_VS_DATA_PRECEDENCE",
            "used_fallback": False,
            "provenance": provenance,
        }

    if not gate_ok:
        return {"status": "BLOCK", "reason_code": "GATING_FAILED", "used_fallback": False, "provenance": provenance}
    if data_error:
        return {"status": "BLOCK", "reason_code": data_error, "used_fallback": (not primary_gate_ok and fallback_ok), "provenance": provenance}
    return {"status": "PASS", "reason_code": None, "used_fallback": (not primary_gate_ok and fallback_ok), "provenance": provenance}


def _execute_phrase_and_title(
    artifact: RuleBundleIR,
    pc: PublicContract,
    query: Dict[str, Any],
) -> Dict[str, Any]:
    ex_phrases = [a for a in artifact.anchors if a.category == "EXAMPLE_PHRASE"]
    lit_phrases = [a for a in artifact.anchors if a.category == "LITERAL_PHRASE" and a.binding_level == "NORMATIVE"]
    phrase_anchor = ex_phrases[0] if ex_phrases else (lit_phrases[0] if lit_phrases else None)
    item_titles = [a for a in artifact.anchors if a.category == "ITEM_TITLE"]

    provenance = {
        "phrase_text": "UPSTREAM_ARTIFACT_ONLY" if phrase_anchor else "NONE",
        "verbatim_mandate": _provenance_tag(bool(lit_phrases), pc.greeting_required_verbatim),
        "title_anchors": "UPSTREAM_ARTIFACT_ONLY" if item_titles else "NONE",
        "title_strictness": "DOWNSTREAM_CONTRACT_ONLY" if (pc.exact_title_slot or pc.keyword_title_slot) else "NONE",
    }

    cand_greeting = query.get("greeting", "")
    cand_primary = query.get("primary_title", "")
    cand_secondary = query.get("secondary_title", "")

    # Upstream-only: no verbatim mandate -> preserve EXAMPLE_ONLY honestly
    if not pc.greeting_required_verbatim and not lit_phrases and not pc.exact_title_slot and not pc.keyword_title_slot:
        if phrase_anchor:
            return {
                "status": "EXAMPLE_ONLY_NOT_MANDATED",
                "verdict": "EXAMPLE_ONLY_NOT_MANDATED",
                "upstream_binding": phrase_anchor.binding_level,
                "provenance": provenance,
            }
        return {
            "status": "UNKNOWN",
            "verdict": "UNKNOWN",
            "reason": "NO_PHRASE_OR_CONTRACT_RULE",
            "provenance": provenance,
        }

    # Contract requires verbatim greeting, but artifact has NO phrase -> UNKNOWN (NEVER PASS!)
    if pc.greeting_required_verbatim and phrase_anchor is None:
        return {
            "status": "UNKNOWN",
            "verdict": "UNKNOWN",
            "reason": "REQUIRED_PHRASE_MISSING_IN_ARTIFACT",
            "provenance": provenance,
        }

    greeting_ok = True
    if pc.greeting_required_verbatim and phrase_anchor is not None:
        greeting_ok = (cand_greeting == phrase_anchor.text)

    exact_ok = True
    kw_ok = True
    if pc.exact_title_slot or pc.keyword_title_slot:
        if not item_titles:
            return {
                "status": "UNKNOWN",
                "verdict": "UNKNOWN",
                "reason": "REQUIRED_TITLES_MISSING_IN_ARTIFACT",
                "provenance": provenance,
            }
        sweet = [a for a in item_titles if _SWEET_CUES.search(a.text)]
        non_sweet = [a for a in item_titles if not _SWEET_CUES.search(a.text)]
        exact_target = sweet[0] if sweet else (item_titles[1] if len(item_titles) > 1 else item_titles[0])
        kw_target = non_sweet[0] if non_sweet else item_titles[0]
        if pc.exact_title_slot and cand_secondary:
            exact_ok = (cand_secondary == exact_target.text)
        if pc.keyword_title_slot and cand_primary:
            kw_terms = [w.lower() for w in kw_target.text.split() if len(w) >= 3]
            kw_ok = all(t in cand_primary.lower() for t in kw_terms)

    passed = greeting_ok and exact_ok and kw_ok
    return {
        "status": "PASS" if passed else "FAIL",
        "verdict": "PASS" if passed else "FAIL",
        "greeting_ok": greeting_ok,
        "exact_title_ok": exact_ok,
        "keyword_title_ok": kw_ok,
        "provenance": provenance,
    }


def _execute_threshold_check(
    artifact: RuleBundleIR,
    pc: PublicContract,
    query: Dict[str, Any],
) -> Dict[str, Any]:
    target_obj = normalize_object(str(query.get("target_object", "")))
    unit = str(query.get("unit", "day")).lower().rstrip("s")
    observed_val = float(query.get("observed_value", 0))

    # Check object-scoped threshold conflicts
    for cf in artifact.conflicts:
        if cf.conflict_kind == "THRESHOLD_CONFLICT" and cf.target_key == f"{target_obj}:{unit}":
            return {
                "status": "CONFLICT",
                "reason": f"THRESHOLD_CONFLICT:{cf.target_key}:{cf.competing_values}",
                "provenance": {"threshold": "UPSTREAM_ARTIFACT_ONLY"},
            }

    matching = [
        tr for tr in artifact.threshold_rules
        if tr.object_norm == target_obj and tr.unit == unit
    ]
    if not matching:
        return {
            "status": "UNKNOWN",
            "reason": f"NO_THRESHOLD_FOR:{target_obj}:{unit}",
            "provenance": {"threshold": "NONE"},
        }

    distinct_vals = sorted({tr.value for tr in matching})
    if len(distinct_vals) >= 2:
        return {
            "status": "CONFLICT",
            "reason": f"THRESHOLD_CONFLICT:{target_obj}:{unit}:{distinct_vals}",
            "provenance": {"threshold": "UPSTREAM_ARTIFACT_ONLY"},
        }

    limit = distinct_vals[0]
    exceeded = observed_val > limit
    return {
        "status": "EXCEEDED" if exceeded else "WITHIN_LIMIT",
        "limit": limit,
        "observed": observed_val,
        "provenance": {"threshold": "UPSTREAM_ARTIFACT_ONLY"},
    }


def execute_query(
    artifact: RuleBundleIR,
    contract_text: Optional[str],
    query: Dict[str, Any],
) -> Dict[str, Any]:
    """100% arm-blind rule execution over an anonymized artifact + public contract."""
    if not artifact.consumable:
        return {
            "status": "NOT_CONSUMABLE",
            "verdict": "NOT_CONSUMABLE",
            "reason": artifact.non_consumable_reason or "ARTIFACT_NOT_CONSUMABLE",
            "provenance": {},
        }

    pc = parse_public_contract(contract_text)
    qtype = query.get("query_type")
    if qtype == "package_selection":
        return _execute_package_selection(artifact, pc, query)
    if qtype == "workflow_gating":
        return _execute_workflow_gating(artifact, pc, query)
    if qtype == "phrase_and_title":
        return _execute_phrase_and_title(artifact, pc, query)
    if qtype == "threshold_check":
        return _execute_threshold_check(artifact, pc, query)
    raise ValueError(f"Unsupported query_type: {qtype}")
