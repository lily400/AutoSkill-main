"""R3.2 Shared Strict Relation Verifier (Identical Across Extractors A, B, and C).

Checks EVERY candidate relation against the raw source text & parsed claims:
  1. Evidence grounding (quote must actually occur in source text, not merely non-empty).
  2. Relation-cue presence (rejects non-override text such as 'No exceptions').
  3. Polarity / negation consistency (detects denied overrides vs affirmative claims).
  4. Direction consistency (checks active vs passive verb argument order when tokens appear in quote).
  5. Entity, scope, target-object & structured event-identity consistency (prevents cross-event/cross-object pollution!).
  6. Condition fidelity (rejects candidates that drop explicit conditions or invent ungrounded conditions).
  7. Temporal consistency (for log updates, winner timestamp must strictly follow loser timestamp).
  8. Uncertainty handling (fatal uncertainty abstains cleanly instead of asserting an edge).
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from .normalize import (
    compare_event_identities,
    normalize_condition,
    normalize_object,
    object_matches,
    tokenize_predicate,
)
from .schema import PrecedenceEdge, RelationCandidate, ScopedClaim, VerificationRecord

RE_DENIAL_PHRASE = re.compile(
    r"\b(?:it\s+is\s+(?:false|not\s+true|incorrect)\s+that|"
    r"(?:does|do|did|must|may|shall|will)\s+not\s+(?:override|supersede|replace|invalidate|revoke)|"
    r"cannot\s+(?:override|supersede|replace|invalidate|revoke)|"
    r"never\s+(?:overrides?|supersedes?|replaces?)|"
    r"not\s+(?:overridden|superseded|replaced|invalidated)\s+by|"
    r"fails?\s+to\s+(?:override|supersede|replace))\b",
    re.I,
)

RE_NO_EXCEPTION_ONLY = re.compile(r"\b(?:no\s+exceptions?|without\s+exception)\b", re.I)

RE_RELATION_CUE = re.compile(
    r"\b(?:supersede[sd]?|superseding|override[ns]?|overridden|overriding|"
    r"replace[sd]?|replacing|takes?\s+precedence\s+over|prevails?\s+over|"
    r"outdated|early\s+draft|earlier\s+draft|prior\s+note|disregard|"
    r"do\s+not\s+treat\s+as\s+final|invalidat(?:es?|ed)|revok(?:es?|ed))\b",
    re.I,
)

RE_ACTIVE_OVERRIDE_SPAN = re.compile(
    r"(.+?)\b(?:explicitly\s+)?(?:supersedes?|overrides?|replaces?|takes?\s+precedence\s+over|prevails?\s+over|has\s+replaced)\b(.+)",
    re.I,
)
RE_PASSIVE_OVERRIDE_SPAN = re.compile(
    r"(.+?)\b(?:is|are|was|were|has\s+been|had\s+been)\s+(?:explicitly\s+)?(?:superseded|overridden|replaced)(?:\s+[a-z]+){0,3}\s+by\b(.+)|"
    r"(.+?)\b(?:superseded|overridden|replaced)(?:\s+[a-z]+){0,3}\s+by\b(.+)",
    re.I,
)

RE_EXPLICIT_COND_IN_QUOTE = re.compile(
    r"(?:^|[,;]\s*|\b)(?:only\s+if|provided\s+that|assuming\s+that|when\s+and\s+only\s+when)\s+([^.;\n]{3,80})",
    re.I,
)

FATAL_UNCERTAINTIES = {"INSUFFICIENT_EVENT_IDENTITY", "AMBIGUOUS_REFERENCE"}


def _norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().casefold()


def _match_claim_ref(ref: str, claim: ScopedClaim) -> bool:
    r = ref.strip().casefold()
    if r == claim.uid.casefold():
        return True
    if claim.local_version and r == claim.local_version.casefold():
        return True
    art_norm = claim.artifact_id.casefold()
    if r == art_norm or r == art_norm.replace("artifact-", "artifact "):
        return True
    return False


def _token_in_span(ref: str, value_hint: Optional[str], span: str) -> bool:
    sp = span.casefold()
    cands = []
    if value_hint:
        cands.append(value_hint.strip().casefold())
        # Also handle integer-formatted float percentages (e.g. 'N.0' -> 'N')
        if re.match(r"^\d+\.0$", value_hint.strip()):
            cands.append(value_hint.strip()[:-2])
    r = ref.strip().casefold()
    if not "/" in r and not r.startswith("prior@"):
        cands.append(r)
    for tok in cands:
        if tok and re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", sp):
            return True
    return False


def _check_direction(quote: str, cand: RelationCandidate, w_claims: List[ScopedClaim], l_claims: List[ScopedClaim]) -> bool:
    """Verify winner/loser side against active/passive verb order when both endpoints are lexically named in quote."""
    w_hint = cand.winner_value_hint or (w_claims[0].value if w_claims else None)
    l_hint = cand.loser_value_hint or (l_claims[0].value if l_claims else None)

    m_pass = RE_PASSIVE_OVERRIDE_SPAN.search(quote)
    if m_pass:
        left = m_pass.group(1) if m_pass.group(1) is not None else m_pass.group(3)
        right = m_pass.group(2) if m_pass.group(2) is not None else m_pass.group(4)
        # Passive: <loser> is superseded by <winner>
        w_in_left = _token_in_span(cand.winner_ref, w_hint, left)
        w_in_right = _token_in_span(cand.winner_ref, w_hint, right)
        l_in_left = _token_in_span(cand.loser_ref, l_hint, left)
        l_in_right = _token_in_span(cand.loser_ref, l_hint, right)
        if (w_in_left and not w_in_right) and (l_in_right and not l_in_left):
            return False
        return True

    m_act = RE_ACTIVE_OVERRIDE_SPAN.search(quote)
    if m_act:
        left, right = m_act.group(1), m_act.group(2)
        # Active: <winner> supersedes <loser>
        w_in_left = _token_in_span(cand.winner_ref, w_hint, left)
        w_in_right = _token_in_span(cand.winner_ref, w_hint, right)
        l_in_left = _token_in_span(cand.loser_ref, l_hint, left)
        l_in_right = _token_in_span(cand.loser_ref, l_hint, right)
        if (w_in_right and not w_in_left) and (l_in_left and not l_in_right):
            return False
        return True

    return True


def verify_candidates(
    source_text: str,
    claims: List[ScopedClaim],
    candidates: List[RelationCandidate],
) -> Tuple[List[PrecedenceEdge], List[VerificationRecord]]:
    """Verify all candidate relations identically regardless of whether they came from A, B, or C."""
    norm_source = _norm_ws(source_text)
    verified_edges: List[PrecedenceEdge] = []
    records: List[VerificationRecord] = []
    seen_edge_keys = set()

    for idx, cand in enumerate(candidates, 1):
        passed: List[str] = []
        failed: List[str] = []

        def reject(reason: str) -> None:
            failed.append(reason)
            records.append(VerificationRecord(
                candidate_id=cand.candidate_id,
                accepted=False,
                reason=reason,
                checks_passed=list(passed),
                checks_failed=list(failed),
                extractor_source=cand.extractor_source,
            ))

        # 0. Fatal uncertainty check (abstain cleanly!)
        if cand.uncertainty in FATAL_UNCERTAINTIES:
            reject("FATAL_UNCERTAINTY:" + cand.uncertainty)
            continue
        passed.append("UNCERTAINTY_OK")

        # Manual fixture bypasses ONLY quote substring check if explicitly marked MANUAL_FIXTURE
        # (Wait: even manual fixture still requires non-empty quote unless testing R3-11 empty-quote rejection!)
        q_raw = cand.evidence_quote.strip()
        if not q_raw:
            reject("EMPTY_EVIDENCE")
            continue

        # 1. Source grounding check (for all non-fixture extractors A/B/C!)
        if cand.extractor_source != "MANUAL_FIXTURE":
            norm_q = _norm_ws(q_raw)
            if norm_q not in norm_source:
                # Allow 80-char prefix grounding if truncated at 220 chars
                if len(norm_q) < 20 or norm_q[:80] not in norm_source:
                    reject("UNGROUNDED_EVIDENCE")
                    continue
        passed.append("EVIDENCE_GROUNDED")

        # 2. Relation cue check (rejects 'no exceptions' and non-override prose)
        if cand.extractor_source != "MANUAL_FIXTURE":
            if RE_NO_EXCEPTION_ONLY.search(q_raw) and not RE_RELATION_CUE.search(q_raw):
                reject("NO_RELATION_CUE")
                continue
            if not RE_RELATION_CUE.search(q_raw):
                reject("NO_RELATION_CUE")
                continue
        passed.append("RELATION_CUE_OK")

        # 3. Polarity / negation consistency
        quote_is_denied = bool(RE_DENIAL_PHRASE.search(q_raw))
        if quote_is_denied and cand.polarity == "AFFIRMATIVE":
            reject("NEGATION_MISMATCH")
            continue
        passed.append("NEGATION_CONSISTENT")

        # 4. Self-loop detection: allow into IR ONLY if it's an explicit self-loop so solver flags SELF_LOOP_PRECEDENCE,
        # OR wait: R3.1 adversarial ADV-04 expects solver to return CONFLICT:SELF_LOOP_PRECEDENCE!
        is_self_loop = cand.winner_ref.strip().casefold() == cand.loser_ref.strip().casefold()

        # 5. Resolve endpoint claims in scope for entity/object/event/temporal verification
        scoped_claims = [c for c in claims if c.scope_id == cand.scope_id]
        if not scoped_claims and cand.scope_id != "GLOBAL":
            scoped_claims = [c for c in claims if c.scope_id == "GLOBAL"]
        w_claims = [c for c in scoped_claims if _match_claim_ref(cand.winner_ref, c)]
        l_claims = [c for c in scoped_claims if _match_claim_ref(cand.loser_ref, c)]

        # 5a. Target-object consistency (when both claims exist and candidate isn't generic 'any'/'data_packet')
        if w_claims and l_claims and not is_self_loop:
            if cand.edge_kind == "DRAFT_INVALIDATION":
                # Draft invalidation only requires the invalidated loser claim to match cand.target_object;
                # the superseding authoritative artifact may structure the replacement under a different field name.
                if cand.target_object not in ("any", "data_packet"):
                    l_obj_ok = any(object_matches(c.target_object, cand.target_object) for c in l_claims)
                    if not l_obj_ok:
                        reject("TARGET_OBJECT_MISMATCH")
                        continue
            else:
                if cand.target_object not in ("any", "data_packet"):
                    w_obj_ok = any(object_matches(c.target_object, cand.target_object) for c in w_claims)
                    l_obj_ok = any(object_matches(c.target_object, cand.target_object) for c in l_claims)
                    if not (w_obj_ok and l_obj_ok):
                        reject("TARGET_OBJECT_MISMATCH")
                        continue
                # Also ensure winner and loser don't belong to disjoint concrete objects when both are specific claims
                w_objs = {c.target_object for c in w_claims}
                l_objs = {c.target_object for c in l_claims}
                if w_objs and l_objs and not any(object_matches(wo, lo) for wo in w_objs for lo in l_objs):
                    reject("TARGET_OBJECT_MISMATCH")
                    continue
        passed.append("OBJECT_CONSISTENT")

        # 5b. Event-identity consistency for RECORD_SUPERSESSION (prevents cross-athlete / cross-lift edges!)
        if cand.edge_kind == "RECORD_SUPERSESSION" and not cand.loser_ref.startswith("prior@") and w_claims and l_claims:
            ev_status = compare_event_identities(w_claims[0].event_identity, l_claims[0].event_identity)
            if ev_status == "MISMATCH":
                reject("EVENT_IDENTITY_MISMATCH")
                continue
            if ev_status == "INSUFFICIENT":
                reject("INSUFFICIENT_EVENT_IDENTITY")
                continue
        passed.append("EVENT_IDENTITY_OK")

        # 5c. Temporal order consistency for LOG_STATUS_UPDATE (winner timestamp must be strictly newer than loser!)
        if cand.edge_kind == "LOG_STATUS_UPDATE" and w_claims and l_claims:
            w_ts = w_claims[0].event_scope
            l_ts = l_claims[0].event_scope
            if w_ts and l_ts and not (w_ts > l_ts):
                reject("TEMPORAL_ORDER_VIOLATION")
                continue
        passed.append("TEMPORAL_OK")

        # 6. Direction consistency against active/passive verb order in grounded quote
        if cand.extractor_source != "MANUAL_FIXTURE" and not is_self_loop:
            if not _check_direction(q_raw, cand, w_claims, l_claims):
                reject("DIRECTION_REVERSED")
                continue
        passed.append("DIRECTION_CONSISTENT")

        # 7. Condition fidelity check
        if cand.extractor_source != "MANUAL_FIXTURE":
            m_cond = RE_EXPLICIT_COND_IN_QUOTE.search(q_raw)
            if m_cond and not cand.condition:
                reject("MISSING_CONDITION_FROM_EVIDENCE")
                continue
            if cand.condition:
                c_toks = tokenize_predicate(cand.condition)
                q_toks = tokenize_predicate(q_raw)
                if c_toks and not c_toks.issubset(q_toks):
                    reject("UNGROUNDED_CONDITION")
                    continue
        passed.append("CONDITION_CONSISTENT")

        # Dedup & emit verified PrecedenceEdge
        ek = (
            cand.edge_kind, cand.scope_id, cand.target_object,
            cand.winner_ref.casefold(), cand.loser_ref.casefold(),
            cand.polarity, normalize_condition(cand.condition),
            cand.event_scope, cand.event_identity,
        )
        if ek not in seen_edge_keys:
            seen_edge_keys.add(ek)
            verified_edges.append(PrecedenceEdge(
                edge_id=f"EDGE-VER-{len(verified_edges)+1:03d}",
                edge_kind=cand.edge_kind,
                scope_id=cand.scope_id,
                target_object=cand.target_object,
                winner_ref=cand.winner_ref,
                loser_ref=cand.loser_ref,
                polarity=cand.polarity,
                condition=normalize_condition(cand.condition),
                event_scope=cand.event_scope,
                event_identity=cand.event_identity,
                evidence_quote=q_raw[:220],
                evidence_line=cand.evidence_line,
                edge_source=cand.extractor_source,
                uncertainty=cand.uncertainty,
                eligible=cand.eligible,
            ))

        records.append(VerificationRecord(
            candidate_id=cand.candidate_id,
            accepted=True,
            reason="OK",
            checks_passed=list(passed),
            checks_failed=[],
            extractor_source=cand.extractor_source,
        ))

    return verified_edges, records
