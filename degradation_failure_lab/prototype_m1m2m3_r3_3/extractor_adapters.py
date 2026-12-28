"""R3.3 Read-Only Adapters for Extractor A (Frozen R3.1) & Extractor C (Saved Gemini-Assisted Replay).

Both A and C pass through the EXACT SAME verify_candidates_r33 -> skill_codec -> solver pipeline as B!
"""
from __future__ import annotations

import json
import pathlib
from typing import Any, Dict, List, Optional, Tuple

from prototype_m1m2m3_r3_1.extractor import parse_document_r31

from .extractor_b import extract_claims_and_context_r33
from .normalize import normalize_condition, normalize_object, object_matches
from .schema import JointCouplingEdge, R33BundleIR, RelationCandidate, ScopedClaim, sha256_text
from .verifier import verify_candidates_r33


def extract_a_r31_under_r33(
    source_text: str,
    shared_claims: Optional[List[ScopedClaim]] = None,
    artifact_meta: Optional[Dict[str, Dict[str, str]]] = None,
) -> R33BundleIR:
    """Run frozen R3.1 extractor read-only and evaluate its candidates under R3.3 strict verifier."""
    src_hash = sha256_text(source_text)
    if shared_claims is None:
        shared_claims, _, artifact_meta = extract_claims_and_context_r33(source_text)
    r31_ir = parse_document_r31(source_text)
    r31_by_uid = {c.uid: c for c in r31_ir.claims}

    uid_remap: Dict[str, str] = {}
    for rc in r31_ir.claims:
        for sc in shared_claims:
            if (
                sc.scope_id == rc.scope_id
                and sc.artifact_id == rc.artifact_id
                and sc.claim_kind == rc.claim_kind
                and sc.line == rc.line
                and sc.value.casefold() == rc.value.casefold()
            ):
                uid_remap[rc.uid] = sc.uid
                break

    cands: List[RelationCandidate] = []
    for idx, e in enumerate(r31_ir.precedence_edges, 1):
        w_ref = uid_remap.get(e.winner_ref, e.winner_ref)
        l_ref = uid_remap.get(e.loser_ref, e.loser_ref)
        w_hint = r31_by_uid[e.winner_ref].value if e.winner_ref in r31_by_uid else None
        l_hint = r31_by_uid[e.loser_ref].value if e.loser_ref in r31_by_uid else None
        cands.append(RelationCandidate(
            candidate_id=f"CAND-A33-{idx:03d}",
            edge_kind=e.edge_kind, scope_id=e.scope_id, target_object=e.target_object,
            winner_ref=w_ref, loser_ref=l_ref, polarity=e.polarity,
            condition=e.condition, condition_mode="IF" if e.condition else "NONE",
            event_scope=e.event_scope, event_identity=None,
            evidence_quote=e.evidence_quote, evidence_line=e.evidence_line,
            extractor_source="EXTRACTOR_A_R31", uncertainty="NONE", eligible=e.eligible,
            winner_value_hint=w_hint, loser_value_hint=l_hint,
        ))

    couplings = [
        JointCouplingEdge(
            coupling_id=jc.coupling_id, scope_id=jc.scope_id, target_keys=list(jc.target_keys),
            shared_attribute=jc.shared_attribute, evidence_quote=jc.evidence_quote,
            quote_sha256=sha256_text(jc.evidence_quote), evidence_line=jc.evidence_line,
            edge_source="EXTRACTOR_A_R31",
        )
        for jc in r31_ir.joint_couplings
    ]
    exec_edges, denied_edges, funnel, ev_index = verify_candidates_r33(source_text, shared_claims, cands, artifact_meta)
    return R33BundleIR(
        consumable=True, source_sha256=src_hash, claims=shared_claims,
        precedence_edges=exec_edges, denied_relations=denied_edges,
        joint_couplings=couplings, funnel_log=funnel, evidence_index=ev_index,
    )


def load_gemini_proposals(jsonl_path: pathlib.Path) -> Dict[str, List[Dict[str, Any]]]:
    by_hash: Dict[str, List[Dict[str, Any]]] = {}
    if not jsonl_path.exists():
        return by_hash
    for raw in jsonl_path.read_text(encoding="utf-8-sig").splitlines():
        if not raw.strip():
            continue
        rec = json.loads(raw)
        by_hash[str(rec["text_sha256"]).strip().lower()] = list(rec.get("candidates", []))
    return by_hash


def _resolve_hint(
    hint: str, scope_id: str, target_object: str, edge_kind: str,
    claims: List[ScopedClaim], *, is_loser: bool = False,
) -> Tuple[str, Optional[str]]:
    h = hint.strip()
    h_low = h.casefold()
    if is_loser and h_low.startswith("prior"):
        return h, None
    if edge_kind in ("DATA_UPDATE", "POLICY_OVERRIDE") and h_low.startswith("v") and len(h_low) <= 8:
        scoped_v = [c for c in claims if c.scope_id == scope_id and c.local_version and c.local_version.casefold() == h_low]
        if scoped_v:
            return h_low, scoped_v[0].event_identity

    scoped = [c for c in claims if c.scope_id == scope_id]
    for c in scoped:
        if c.uid.casefold() == h_low:
            return c.uid, c.event_identity

    kind_map = {
        "POLICY_OVERRIDE": {"PERCENT_CAP", "THRESHOLD", "POLICY_RULE"},
        "DATA_UPDATE": {"DATA_FIELD"},
        "TABLE_OVERRIDE": {"TABLE_VALUE"},
        "LOG_STATUS_UPDATE": {"EVENT_ENTRY"},
        "RECORD_SUPERSESSION": {"DECISION_RECORD"},
        "POLICY_EXCEPTION_OVERRIDE": {"POLICY_RULE"},
        "DRAFT_INVALIDATION": {"DATA_FIELD"},
    }
    allowed_kinds = kind_map.get(edge_kind, set())
    pool = [c for c in scoped if not allowed_kinds or c.claim_kind in allowed_kinds]
    if target_object not in ("any", "data_packet"):
        obj_pool = [c for c in pool if object_matches(c.target_object, target_object)]
        if obj_pool:
            pool = obj_pool

    h_num = h_low.rstrip("%").strip()
    for c in pool:
        if c.artifact_id.casefold() == h_low or c.artifact_id.replace("artifact-", "artifact ").casefold() == h_low:
            return c.uid, c.event_identity
        if c.value.casefold() == h_low:
            return c.uid, c.event_identity
        if c.value.casefold().endswith(h_low) and len(h_low) >= 6:
            return c.uid, c.event_identity
        try:
            if float(c.value) == float(h_num):
                return c.uid, c.event_identity
        except ValueError:
            pass
        if c.local_version and c.local_version.casefold() == h_low:
            return c.uid, c.event_identity
    return h, None


def run_extractor_c_under_r33(
    source_text: str,
    proposals_by_hash: Dict[str, List[Dict[str, Any]]],
    *,
    shared_claims: Optional[List[ScopedClaim]] = None,
    artifact_meta: Optional[Dict[str, Dict[str, str]]] = None,
) -> Tuple[R33BundleIR, bool]:
    """Replay saved Gemini-assisted candidates strictly through R3.3 verifier (GEMINI_ASSISTED_DEV_EXPLORATION)."""
    src_hash = sha256_text(source_text)
    if shared_claims is None:
        shared_claims, _, artifact_meta = extract_claims_and_context_r33(source_text)
    had_rec = src_hash in proposals_by_hash
    raw_props = proposals_by_hash.get(src_hash, [])

    cands: List[RelationCandidate] = []
    for p in raw_props:
        edge_kind = str(p.get("edge_kind", "POLICY_OVERRIDE"))
        scope_id = str(p.get("scope_id", "GLOBAL"))
        raw_tgt = str(p.get("target_object", "any"))
        target_obj = raw_tgt if raw_tgt in ("any", "data_packet") else normalize_object(raw_tgt)
        w_hint = str(p.get("winner_hint", "")).strip()
        l_hint = str(p.get("loser_hint", "")).strip()
        pol = str(p.get("polarity", "AFFIRMATIVE")).upper()
        cond = normalize_condition(p.get("condition"))
        cond_mode = str(p.get("condition_mode") or ("IF" if cond else "NONE")).upper()
        ev_scope = p.get("event_scope")
        quote = str(p.get("evidence_quote", "")).strip()
        unc = str(p.get("uncertainty", "NONE")).upper()

        if edge_kind == "LOG_STATUS_UPDATE" and l_hint.lower() in ("earlier_entries", "earlier entries", "prior_entries"):
            w_ref, _ = _resolve_hint(w_hint, scope_id, target_obj, edge_kind, shared_claims, is_loser=False)
            w_claim = next((c for c in shared_claims if c.uid == w_ref), None)
            if w_claim:
                art_logs = [c for c in shared_claims if c.claim_kind == "EVENT_ENTRY" and c.scope_id == w_claim.scope_id and c.artifact_id == w_claim.artifact_id]
                for lc in art_logs:
                    if lc.uid != w_claim.uid and w_claim.event_scope and lc.event_scope and lc.event_scope < w_claim.event_scope:
                        cands.append(RelationCandidate(
                            candidate_id=f"CAND-C33-{len(cands)+1:03d}",
                            edge_kind=edge_kind, scope_id=scope_id, target_object=target_obj,
                            winner_ref=w_claim.uid, loser_ref=lc.uid, polarity=pol,
                            condition=cond, condition_mode=cond_mode,
                            event_scope=w_claim.event_scope, event_identity=w_claim.event_identity,
                            evidence_quote=quote, evidence_line=0,
                            extractor_source="EXTRACTOR_C_GEMINI_ASSISTED", uncertainty=unc,
                            winner_value_hint=w_claim.value, loser_value_hint=lc.value,
                        ))
                continue

        w_ref, w_ev = _resolve_hint(w_hint, scope_id, target_obj, edge_kind, shared_claims, is_loser=False)
        l_ref, _ = _resolve_hint(l_hint, scope_id, target_obj, edge_kind, shared_claims, is_loser=True)
        cands.append(RelationCandidate(
            candidate_id=f"CAND-C33-{len(cands)+1:03d}",
            edge_kind=edge_kind, scope_id=scope_id, target_object=target_obj,
            winner_ref=w_ref, loser_ref=l_ref, polarity=pol,
            condition=cond, condition_mode=cond_mode,
            event_scope=normalize_object(ev_scope) if ev_scope else None, event_identity=w_ev,
            evidence_quote=quote, evidence_line=0,
            extractor_source="EXTRACTOR_C_GEMINI_ASSISTED", uncertainty=unc,
            winner_value_hint=w_hint, loser_value_hint=l_hint,
        ))

    exec_edges, denied_edges, funnel, ev_index = verify_candidates_r33(source_text, shared_claims, cands, artifact_meta)
    return (
        R33BundleIR(
            consumable=True, source_sha256=src_hash, claims=shared_claims,
            precedence_edges=exec_edges, denied_relations=denied_edges,
            joint_couplings=[], funnel_log=funnel, evidence_index=ev_index,
        ),
        had_rec,
    )
