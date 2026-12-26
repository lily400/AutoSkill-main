"""Extractor A: Read-Only Adapter Wrapping Frozen R3.1 Extractor.

Does NOT modify any R3.1 code. Converts frozen R3.1 outputs into R3.2 RelationCandidate
objects so Extractor A can be evaluated under the EXACT SAME R3.2 Verifier, SkillCodec,
and Solver as Extractors B and C (fair controlled extractor comparison!).
"""
from __future__ import annotations

from hashlib import sha256
from typing import List, Tuple

from prototype_m1m2m3_r3_1.extractor import parse_document_r31

from .schema import JointCouplingEdge, R32BundleIR, RelationCandidate, ScopedClaim
from .verifier import verify_candidates


def _convert_r31_claims(r31_ir) -> List[ScopedClaim]:
    out: List[ScopedClaim] = []
    for c in r31_ir.claims:
        out.append(ScopedClaim(
            uid=c.uid,
            claim_kind=c.claim_kind,
            scope_id=c.scope_id,
            artifact_id=c.artifact_id,
            artifact_kind=c.artifact_kind,
            target_object=c.target_object,
            action_or_op=c.action_or_op,
            role_slot=c.role_slot,
            value=c.value,
            unit=c.unit,
            polarity=c.polarity,
            exclusivity=c.exclusivity,
            local_version=c.local_version,
            version_source=c.version_source,
            event_scope=c.event_scope,
            event_identity=None,  # Frozen R3.1 did not extract structured event identities
            line=c.line,
            header_line=c.header_line,
            quote=c.quote,
            active=c.active,
            provenance=c.provenance,
        ))
    return out


def extract_a_r31_candidates(
    source_text: str,
    shared_claims: List[ScopedClaim] | None = None,
) -> Tuple[List[ScopedClaim], List[RelationCandidate], List[JointCouplingEdge]]:
    """Run frozen R3.1 extractor and adapt its edges into R3.2 RelationCandidate records."""
    r31_ir = parse_document_r31(source_text)
    r31_claims = _convert_r31_claims(r31_ir)
    r31_by_uid = {c.uid: c for c in r31_claims}

    # If shared_claims (from R3.2 Pass 1) are supplied for controlled A/B/C comparison,
    # remap R3.1's UID-based winner/loser refs by (scope_id, artifact_id, claim_kind, line, value)
    # so A is NEVER penalized for UID numbering differences!
    uid_remap = {}
    if shared_claims is not None:
        for rc in r31_claims:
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
            candidate_id=f"CAND-A-{idx:03d}",
            edge_kind=e.edge_kind,
            scope_id=e.scope_id,
            target_object=e.target_object,
            winner_ref=w_ref,
            loser_ref=l_ref,
            polarity=e.polarity,
            condition=e.condition,
            event_scope=e.event_scope,
            event_identity=None,
            evidence_quote=e.evidence_quote,
            evidence_line=e.evidence_line,
            extractor_source="EXTRACTOR_A_R31",
            uncertainty="NONE",
            eligible=e.eligible,
            winner_value_hint=w_hint,
            loser_value_hint=l_hint,
        ))

    couplings = [
        JointCouplingEdge(
            coupling_id=jc.coupling_id,
            scope_id=jc.scope_id,
            target_keys=list(jc.target_keys),
            shared_attribute=jc.shared_attribute,
            evidence_quote=jc.evidence_quote,
            evidence_line=jc.evidence_line,
            edge_source="EXTRACTOR_A_R31",
        )
        for jc in r31_ir.joint_couplings
    ]
    return (shared_claims if shared_claims is not None else r31_claims), cands, couplings


def extract_a_r31_end_to_end(
    source_text: str,
    shared_claims: List[ScopedClaim] | None = None,
) -> R32BundleIR:
    """Run Extractor A and verify its candidates with the shared R3.2 verifier."""
    src_hash = sha256(source_text.encode("utf-8")).hexdigest()
    claims, cands, couplings = extract_a_r31_candidates(source_text, shared_claims=shared_claims)
    verified_edges, ver_log = verify_candidates(source_text, claims, cands)
    return R32BundleIR(
        consumable=True,
        source_sha256=src_hash,
        claims=claims,
        precedence_edges=verified_edges,
        joint_couplings=couplings,
        verification_log=ver_log,
    )
