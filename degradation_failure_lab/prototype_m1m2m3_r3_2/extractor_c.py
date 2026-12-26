"""Extractor C: Gemini-Assisted Structured Relation Extraction Interface & Deterministic Replay.

HONESTY & SCIENTIFIC DISCLOSURE:
  - Extractor C is explicitly labeled 'GEMINI_ASSISTED_DEV_EXPLORATION' (NEVER 'automated blind test').
  - Upstream receives ONLY anonymous raw text excerpts (excerpt_id, excerpt_sha256, raw text) with
    ZERO task IDs, ZERO filenames, ZERO queries, ZERO expected answers, ZERO audit CSV rows.
  - Structured JSON relation candidates proposed in-session by Gemini are saved as content-addressed
    JSONL keyed by excerpt_sha256, then mapped strictly onto Pass-1 claims and verified by the
    EXACT SAME deterministic RelationVerifier + SkillCodec + Solver as Extractors A and B!
  - No external paid API is called during offline replay.
"""
from __future__ import annotations

from hashlib import sha256
import json
import pathlib
from typing import Any, Dict, List, Optional, Tuple

from .extractor_b import extract_claims_and_context
from .normalize import normalize_condition, normalize_object, object_matches
from .schema import JointCouplingEdge, R32BundleIR, RelationCandidate, ScopedClaim
from .verifier import verify_candidates


GEMINI_EXTRACTION_PROMPT_TEMPLATE = """You are performing read-only structured relation extraction on an anonymous document excerpt.
You have NO task ID, NO filename, NO query, and NO expected answer.
Extract ONLY explicit supersession, override, update, or draft-invalidation relations supported verbatim by the excerpt.
If NO clear precedence/override/update relation exists (e.g., conditional tie-break rules, output instructions, or 'no exceptions' statements), return an empty list [].

Output strict JSON array of objects with schema:
{
  "edge_kind": "POLICY_OVERRIDE | DATA_UPDATE | LOG_STATUS_UPDATE | RECORD_SUPERSESSION | TABLE_OVERRIDE | POLICY_EXCEPTION_OVERRIDE | DRAFT_INVALIDATION",
  "scope_id": "GLOBAL or Q<N>",
  "target_object": "<normalized object/field name or 'any' or 'data_packet'>",
  "winner_hint": "<winning version, artifact, value, or status token>",
  "loser_hint": "<superseded version, artifact, value, status token, or 'prior'>",
  "polarity": "AFFIRMATIVE | DENIED",
  "condition": "<explicit condition clause or null>",
  "event_scope": "<attempt/timestamp scope if applicable or null>",
  "evidence_quote": "<verbatim quote from the excerpt>",
  "uncertainty": "NONE | PARTIAL_SCOPE | MISSING_FIELDS | INSUFFICIENT_EVENT_IDENTITY | AMBIGUOUS_REFERENCE"
}
"""


def load_gemini_assisted_candidates(jsonl_path: pathlib.Path) -> Dict[str, List[Dict[str, Any]]]:
    """Load content-addressed Gemini-assisted relation proposals keyed by text_sha256."""
    by_hash: Dict[str, List[Dict[str, Any]]] = {}
    if not jsonl_path.exists():
        return by_hash
    for raw in jsonl_path.read_text(encoding="utf-8-sig").splitlines():
        if not raw.strip():
            continue
        rec = json.loads(raw)
        h = str(rec["text_sha256"]).strip().lower()
        by_hash[h] = list(rec.get("candidates", []))
    return by_hash


def _resolve_hint_to_claim_ref(
    hint: str,
    scope_id: str,
    target_object: str,
    edge_kind: str,
    claims: List[ScopedClaim],
    is_loser: bool = False,
) -> Tuple[str, Optional[str]]:
    """Bind a Gemini text hint (value, artifact_id, version, or status) to an actual Pass-1 claim UID/ref.

    Returns (resolved_ref, resolved_event_identity). NEVER fabricates claims!
    """
    h = hint.strip()
    h_low = h.casefold()

    # Placeholder prior reference for single-record same-event supersession
    if is_loser and h_low.startswith("prior"):
        return h, None

    # Explicit version tag (e.g. 'v1', 'v2') for DATA_UPDATE / POLICY_OVERRIDE
    if edge_kind in ("DATA_UPDATE", "POLICY_OVERRIDE") and h_low.startswith("v") and len(h_low) <= 8:
        scoped_v = [c for c in claims if c.scope_id == scope_id and c.local_version and c.local_version.casefold() == h_low]
        if scoped_v:
            return h_low, scoped_v[0].event_identity

    scoped = [c for c in claims if c.scope_id == scope_id]
    if not scoped and scope_id != "GLOBAL":
        scoped = [c for c in claims if c.scope_id == "GLOBAL"]

    # Try exact UID match first
    for c in scoped:
        if c.uid.casefold() == h_low:
            return c.uid, c.event_identity

    # Filter by compatible claim_kind family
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

    # Target object filter when specific
    if target_object not in ("any", "data_packet"):
        obj_pool = [c for c in pool if object_matches(c.target_object, target_object)]
        if obj_pool:
            pool = obj_pool

    # Match by artifact_id, numeric/string value, suffix timestamp, or local_version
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

    # Fallback: preserve raw hint so Verifier can check/reject ungrounded endpoints honestly!
    return h, None


def bind_gemini_proposals_to_candidates(
    source_text: str,
    claims: List[ScopedClaim],
    raw_proposals: List[Dict[str, Any]],
) -> List[RelationCandidate]:
    """Convert raw Gemini JSON proposals into typed RelationCandidate objects bound to Pass-1 claims."""
    out: List[RelationCandidate] = []
    lines = source_text.splitlines()

    def find_quote_line(quote: str) -> int:
        q_low = " ".join(quote.split()).casefold()
        if not q_low:
            return 0
        for idx, l in enumerate(lines, 1):
            if q_low[:40] in " ".join(l.split()).casefold():
                return idx
        return 0

    for idx, p in enumerate(raw_proposals, 1):
        edge_kind = str(p.get("edge_kind", "POLICY_OVERRIDE"))
        scope_id = str(p.get("scope_id", "GLOBAL"))
        target_obj = normalize_object(str(p.get("target_object", "any"))) if str(p.get("target_object", "any")) not in ("any", "data_packet") else str(p.get("target_object", "any"))
        w_hint = str(p.get("winner_hint", "")).strip()
        l_hint = str(p.get("loser_hint", "")).strip()
        pol = str(p.get("polarity", "AFFIRMATIVE")).upper()
        cond = normalize_condition(p.get("condition"))
        ev_scope = p.get("event_scope")
        quote = str(p.get("evidence_quote", "")).strip()
        unc = str(p.get("uncertainty", "NONE")).upper()
        ln = find_quote_line(quote)

        # Handle plural 'earlier_entries' expansion for LOG_STATUS_UPDATE deterministically via Pass-1 claims
        if edge_kind == "LOG_STATUS_UPDATE" and l_hint.lower() in ("earlier_entries", "earlier entries", "prior_entries"):
            w_ref, w_ev = _resolve_hint_to_claim_ref(w_hint, scope_id, target_obj, edge_kind, claims, is_loser=False)
            w_claim = next((c for c in claims if c.uid == w_ref), None)
            if w_claim:
                art_logs = [c for c in claims if c.claim_kind == "EVENT_ENTRY" and c.scope_id == w_claim.scope_id and c.artifact_id == w_claim.artifact_id]
                for lc in art_logs:
                    if lc.uid != w_claim.uid and w_claim.event_scope and lc.event_scope and lc.event_scope < w_claim.event_scope:
                        out.append(RelationCandidate(
                            candidate_id=f"CAND-C-{len(out)+1:03d}",
                            edge_kind=edge_kind, scope_id=scope_id, target_object=target_obj,
                            winner_ref=w_claim.uid, loser_ref=lc.uid, polarity=pol, condition=cond,
                            event_scope=w_claim.event_scope, event_identity=w_claim.event_identity,
                            evidence_quote=quote[:220], evidence_line=ln,
                            extractor_source="EXTRACTOR_C_GEMINI_ASSISTED",
                            uncertainty=unc, eligible=True,
                            winner_value_hint=w_claim.value, loser_value_hint=lc.value,
                        ))
                continue

        w_ref, w_ev = _resolve_hint_to_claim_ref(w_hint, scope_id, target_obj, edge_kind, claims, is_loser=False)
        l_ref, _ = _resolve_hint_to_claim_ref(l_hint, scope_id, target_obj, edge_kind, claims, is_loser=True)
        out.append(RelationCandidate(
            candidate_id=f"CAND-C-{len(out)+1:03d}",
            edge_kind=edge_kind, scope_id=scope_id, target_object=target_obj,
            winner_ref=w_ref, loser_ref=l_ref, polarity=pol, condition=cond,
            event_scope=normalize_object(ev_scope) if ev_scope else None,
            event_identity=w_ev,
            evidence_quote=quote[:220], evidence_line=ln,
            extractor_source="EXTRACTOR_C_GEMINI_ASSISTED",
            uncertainty=unc, eligible=True,
            winner_value_hint=w_hint, loser_value_hint=l_hint,
        ))
    return out


def run_extractor_c_replay(
    source_text: str,
    proposals_by_hash: Dict[str, List[Dict[str, Any]]],
    shared_claims: Optional[List[ScopedClaim]] = None,
) -> Tuple[R32BundleIR, bool]:
    """Run Extractor C using saved Gemini-assisted proposals + shared Pass-1 claims + shared Verifier.

    Returns (bundle_ir, had_proposal_record).
    """
    src_hash = sha256(source_text.encode("utf-8")).hexdigest()
    claims = shared_claims if shared_claims is not None else extract_claims_and_context(source_text)[0]
    had_rec = src_hash in proposals_by_hash
    raw_props = proposals_by_hash.get(src_hash, [])
    cands = bind_gemini_proposals_to_candidates(source_text, claims, raw_props)
    verified_edges, ver_log = verify_candidates(source_text, claims, cands)
    return (
        R32BundleIR(
            consumable=True,
            source_sha256=src_hash,
            claims=claims,
            precedence_edges=verified_edges,
            joint_couplings=[],
            verification_log=ver_log,
        ),
        had_rec,
    )
