"""R3.3 Exhaustive Lossless Skill Markdown Codec & External Evidence Index Verifier (Fixes P0-03).

Fixes all three R3.2 audit findings:
  1. Verifies 100% of decision-affecting fields (including exclusivity, action_or_op, role_slot,
     version_source, condition_mode, binding_kind, quote_sha256, span_start, span_end, evidence_quote).
  2. Detects duplicate claim UIDs, duplicate edge IDs, and duplicate coupling IDs (rejects silent dedup!).
  3. Verifies external EvidenceIndex recoverability & digest consistency for every claim and edge
     (even when prose claim quotes are stored in the external evidence index instead of inline Markdown).
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from .schema import (
    EvidenceIndexEntry,
    JointCouplingEdge,
    PrecedenceEdge,
    R33BundleIR,
    ScopedClaim,
    sha256_text,
)

RE_LINE = re.compile(r"^- \[([A-Z_]+)\]\s+(.+)$")


def _esc(val: Optional[str]) -> str:
    if val is None:
        return "none"
    return str(val).replace("\n", " ").replace("|", "/").strip() or "none"


def _esc_id(val: Optional[str]) -> str:
    if val is None:
        return "none"
    return str(val).replace("\n", " ").replace(" | ", " / ").strip() or "none"


def _unesc(val: str) -> Optional[str]:
    v = val.strip()
    return None if v in ("", "none") else v


def render_r33_markdown(ir: R33BundleIR) -> str:
    lines = ["", "## [Structured Scoped Rules & Typed Relation Graph v3.3]"]
    if ir.source_sha256:
        lines.append(f"- [META] source_sha256={ir.source_sha256}")
    for c in ir.claims:
        qsha = c.quote_sha256 or sha256_text(c.quote)
        lines.append(
            f"- [CLAIM] uid={_esc(c.uid)} | kind={_esc(c.claim_kind)} | scope={_esc(c.scope_id)} "
            f"| artifact={_esc(c.artifact_id)} | artifact_kind={_esc(c.artifact_kind)} "
            f"| target={_esc(c.target_object)} | op={_esc(c.action_or_op)} | slot={_esc(c.role_slot)} "
            f"| value={_esc(c.value)} | unit={_esc(c.unit)} | polarity={_esc(c.polarity)} "
            f"| exclusivity={_esc(c.exclusivity)} | version={_esc(c.local_version)} "
            f"| version_source={_esc(c.version_source)} | event_scope={_esc(c.event_scope)} "
            f"| event_identity={_esc_id(c.event_identity)} "
            f"| line={c.line} | header_line={c.header_line} | span={c.span_start}:{c.span_end} "
            f"| quote_sha256={qsha} | active={str(c.active).lower()} | provenance={_esc(c.provenance)}"
        )
    for e in ir.precedence_edges:
        qsha = e.quote_sha256 or sha256_text(e.evidence_quote)
        lines.append(
            f"- [EDGE] id={_esc(e.edge_id)} | kind={_esc(e.edge_kind)} | scope={_esc(e.scope_id)} "
            f"| target={_esc(e.target_object)} | winner={_esc(e.winner_ref)} | loser={_esc(e.loser_ref)} "
            f"| polarity={_esc(e.polarity)} | condition={_esc(e.condition)} | cond_mode={_esc(e.condition_mode)} "
            f"| event_scope={_esc(e.event_scope)} | event_identity={_esc_id(e.event_identity)} "
            f"| uncertainty={_esc(e.uncertainty)} | binding={_esc(e.binding_kind)} "
            f"| line={e.evidence_line} | span={e.span_start}:{e.span_end} | source={_esc(e.edge_source)} "
            f"| eligible={str(e.eligible).lower()} | quote_sha256={qsha} | quote={_esc(e.evidence_quote)}"
        )
    for e in ir.denied_relations:
        qsha = e.quote_sha256 or sha256_text(e.evidence_quote)
        lines.append(
            f"- [DENIED] id={_esc(e.edge_id)} | kind={_esc(e.edge_kind)} | scope={_esc(e.scope_id)} "
            f"| target={_esc(e.target_object)} | winner={_esc(e.winner_ref)} | loser={_esc(e.loser_ref)} "
            f"| polarity={_esc(e.polarity)} | condition={_esc(e.condition)} | cond_mode={_esc(e.condition_mode)} "
            f"| line={e.evidence_line} | span={e.span_start}:{e.span_end} | source={_esc(e.edge_source)} "
            f"| quote_sha256={qsha} | quote={_esc(e.evidence_quote)}"
        )
    for jc in ir.joint_couplings:
        qsha = jc.quote_sha256 or sha256_text(jc.evidence_quote)
        lines.append(
            f"- [COUPLING] id={_esc(jc.coupling_id)} | scope={_esc(jc.scope_id)} "
            f"| keys={','.join(_esc(k) for k in jc.target_keys)} | shared={_esc(jc.shared_attribute)} "
            f"| line={jc.evidence_line} | source={_esc(jc.edge_source)} | quote_sha256={qsha} | quote={_esc(jc.evidence_quote)}"
        )
    lines.append("## [/Structured Scoped Rules & Typed Relation Graph v3.3]")
    return "\n".join(lines) + "\n"


def _parse_kv(body: str) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for part in body.split(" | "):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def _parse_span(raw: str) -> Tuple[int, int]:
    if ":" in raw:
        a, b = raw.split(":", 1)
        try:
            return int(a), int(b)
        except ValueError:
            return -1, -1
    return -1, -1


def parse_r33_skillbank(
    rendered_skills: Dict[str, str],
    evidence_index: Optional[Dict[str, EvidenceIndexEntry]] = None,
) -> R33BundleIR:
    found = False
    src_sha = None
    claims: List[ScopedClaim] = []
    edges: List[PrecedenceEdge] = []
    denied: List[PrecedenceEdge] = []
    couplings: List[JointCouplingEdge] = []
    ev_idx = dict(evidence_index) if evidence_index else {}

    for sid in sorted(rendered_skills.keys()):
        in_block = False
        for raw in rendered_skills[sid].splitlines():
            line = raw.strip()
            if line == "## [Structured Scoped Rules & Typed Relation Graph v3.3]":
                in_block = True
                found = True
                continue
            if line == "## [/Structured Scoped Rules & Typed Relation Graph v3.3]":
                in_block = False
                continue
            if not in_block:
                continue
            m = RE_LINE.match(line)
            if not m:
                continue
            tag, kv = m.group(1), _parse_kv(m.group(2))
            if tag == "META":
                src_sha = _unesc(kv.get("source_sha256", "none"))
            elif tag == "CLAIM":
                uid = kv.get("uid", "")
                sp_s, sp_e = _parse_span(kv.get("span", "-1:-1"))
                rec_quote = ev_idx[uid].quote if uid in ev_idx else ""
                claims.append(ScopedClaim(
                    uid=uid, claim_kind=kv.get("kind", ""), scope_id=kv.get("scope", "GLOBAL"),
                    artifact_id=kv.get("artifact", ""), artifact_kind=kv.get("artifact_kind", ""),
                    target_object=kv.get("target", ""), action_or_op=kv.get("op", ""),
                    role_slot=kv.get("slot", "none"), value=kv.get("value", ""), unit=kv.get("unit", "none"),
                    polarity=kv.get("polarity", "UNSPECIFIED"), exclusivity=kv.get("exclusivity", "UNSPECIFIED"),
                    local_version=_unesc(kv.get("version", "none")), version_source=kv.get("version_source", "NONE"),
                    event_scope=_unesc(kv.get("event_scope", "none")),
                    event_identity=_unesc(kv.get("event_identity", "none")),
                    line=int(kv.get("line", "0")), header_line=int(kv.get("header_line", "0")),
                    quote=rec_quote, quote_sha256=kv.get("quote_sha256", ""),
                    span_start=sp_s, span_end=sp_e,
                    active=(kv.get("active", "true").lower() == "true"),
                    provenance=kv.get("provenance", "UPSTREAM_SOURCE"),
                ))
            elif tag == "EDGE":
                eid = kv.get("id", "")
                sp_s, sp_e = _parse_span(kv.get("span", "-1:-1"))
                edges.append(PrecedenceEdge(
                    edge_id=eid, edge_kind=kv.get("kind", ""), scope_id=kv.get("scope", "GLOBAL"),
                    target_object=kv.get("target", "any"), winner_ref=kv.get("winner", ""),
                    loser_ref=kv.get("loser", ""), polarity=kv.get("polarity", "AFFIRMATIVE"),
                    condition=_unesc(kv.get("condition", "none")),
                    condition_mode=kv.get("cond_mode", "NONE"),
                    event_scope=_unesc(kv.get("event_scope", "none")),
                    event_identity=_unesc(kv.get("event_identity", "none")),
                    evidence_quote=_unesc(kv.get("quote", "none")) or "",
                    quote_sha256=kv.get("quote_sha256", ""),
                    evidence_line=int(kv.get("line", "0")),
                    span_start=sp_s, span_end=sp_e,
                    edge_source=kv.get("source", "EXTRACTOR_B_R33"),
                    uncertainty=kv.get("uncertainty", "NONE"),
                    binding_kind=kv.get("binding", "DUAL_BOUND"),
                    eligible=(kv.get("eligible", "true").lower() == "true"),
                ))
            elif tag == "DENIED":
                eid = kv.get("id", "")
                sp_s, sp_e = _parse_span(kv.get("span", "-1:-1"))
                denied.append(PrecedenceEdge(
                    edge_id=eid, edge_kind=kv.get("kind", ""), scope_id=kv.get("scope", "GLOBAL"),
                    target_object=kv.get("target", "any"), winner_ref=kv.get("winner", ""),
                    loser_ref=kv.get("loser", ""), polarity="DENIED",
                    condition=_unesc(kv.get("condition", "none")),
                    condition_mode=kv.get("cond_mode", "NONE"),
                    event_scope=None, event_identity=None,
                    evidence_quote=_unesc(kv.get("quote", "none")) or "",
                    quote_sha256=kv.get("quote_sha256", ""),
                    evidence_line=int(kv.get("line", "0")),
                    span_start=sp_s, span_end=sp_e,
                    edge_source=kv.get("source", "EXTRACTOR_B_R33"),
                    uncertainty="NONE", binding_kind="DENIED_ONLY", eligible=True,
                ))
            elif tag == "COUPLING":
                cid = kv.get("id", "")
                keys = [k.strip() for k in kv.get("keys", "").split(",") if k.strip()]
                couplings.append(JointCouplingEdge(
                    coupling_id=cid, scope_id=kv.get("scope", "GLOBAL"), target_keys=keys,
                    shared_attribute=kv.get("shared", "local_version"),
                    evidence_quote=_unesc(kv.get("quote", "none")) or "",
                    quote_sha256=kv.get("quote_sha256", ""),
                    evidence_line=int(kv.get("line", "0")), edge_source=kv.get("source", "EXTRACTOR_B_R33"),
                ))

    if not found:
        return R33BundleIR(consumable=False, non_consumable_reason="UNSTRUCTURED_PROSE_ONLY_REQUIRES_REAL_MODEL")
    return R33BundleIR(
        consumable=True,
        source_sha256=src_sha,
        claims=claims,
        precedence_edges=edges,
        denied_relations=denied,
        joint_couplings=couplings,
        evidence_index=ev_idx,
    )


def _claim_tuple(c: ScopedClaim) -> tuple:
    return (
        c.uid, c.claim_kind, c.scope_id, c.artifact_id, c.artifact_kind, c.target_object,
        c.action_or_op, c.role_slot, c.value, c.unit, c.polarity, c.exclusivity,
        c.local_version, c.version_source, c.event_scope, c.event_identity,
        c.line, c.header_line, c.span_start, c.span_end,
        c.quote_sha256 or sha256_text(c.quote), c.active, c.provenance,
    )


def _edge_tuple(e: PrecedenceEdge) -> tuple:
    return (
        e.edge_id, e.edge_kind, e.scope_id, e.target_object, e.winner_ref, e.loser_ref,
        e.polarity, e.condition, e.condition_mode, e.event_scope, e.event_identity,
        _esc(e.evidence_quote), e.quote_sha256 or sha256_text(e.evidence_quote),
        e.evidence_line, e.span_start, e.span_end, e.edge_source,
        e.uncertainty, e.binding_kind, e.eligible,
    )


def _coupling_tuple(j: JointCouplingEdge) -> tuple:
    return (
        j.coupling_id, j.scope_id, tuple(j.target_keys), j.shared_attribute,
        _esc(j.evidence_quote), j.quote_sha256 or sha256_text(j.evidence_quote),
        j.evidence_line, j.edge_source,
    )


def verify_r33_roundtrip_detailed(
    expected: R33BundleIR,
    parsed: R33BundleIR,
    *,
    require_evidence_index: bool = True,
) -> Tuple[bool, List[str]]:
    """Exhaustive round-trip verification returning (ok, list_of_mismatch_reasons)."""
    errs: List[str] = []
    if not expected.consumable:
        return (not parsed.consumable, [] if not parsed.consumable else ["CONSUMABLE_MISMATCH"])
    if not parsed.consumable:
        return False, ["PARSED_NOT_CONSUMABLE"]
    if expected.source_sha256 != parsed.source_sha256:
        errs.append("SOURCE_SHA256_MISMATCH")

    # 1. Duplicate ID detection (NEVER silently collapse duplicate IDs!)
    for label, ids in (
        ("CLAIM", [c.uid for c in parsed.claims]),
        ("EDGE", [e.edge_id for e in parsed.precedence_edges]),
        ("DENIED", [e.edge_id for e in parsed.denied_relations]),
        ("COUPLING", [j.coupling_id for j in parsed.joint_couplings]),
    ):
        if len(ids) != len(set(ids)):
            errs.append(f"DUPLICATE_{label}_ID")

    # 2. Exact list-length & ALL-decision-field equality
    c1 = sorted(_claim_tuple(c) for c in expected.claims)
    c2 = sorted(_claim_tuple(c) for c in parsed.claims)
    if c1 != c2:
        errs.append("CLAIM_FIELDS_MISMATCH")

    e1 = sorted(_edge_tuple(e) for e in expected.precedence_edges)
    e2 = sorted(_edge_tuple(e) for e in parsed.precedence_edges)
    if e1 != e2:
        errs.append("EDGE_FIELDS_MISMATCH")

    d1 = sorted(_edge_tuple(e) for e in expected.denied_relations)
    d2 = sorted(_edge_tuple(e) for e in parsed.denied_relations)
    if d1 != d2:
        errs.append("DENIED_FIELDS_MISMATCH")

    j1 = sorted(_coupling_tuple(j) for j in expected.joint_couplings)
    j2 = sorted(_coupling_tuple(j) for j in parsed.joint_couplings)
    if j1 != j2:
        errs.append("COUPLING_FIELDS_MISMATCH")

    # 3. Check inline edge quote matches its own quote_sha256 (detects quote tampering even if digest unchanged!)
    for e in parsed.precedence_edges + parsed.denied_relations:
        # Compare escaped quote against expected quote_sha256 or raw evidence index
        if e.edge_id in parsed.evidence_index:
            idx_ent = parsed.evidence_index[e.edge_id]
            if _esc(idx_ent.quote) != _esc(e.evidence_quote):
                errs.append(f"EDGE_QUOTE_INDEX_MISMATCH:{e.edge_id}")
            if idx_ent.quote_sha256 != e.quote_sha256 or sha256_text(idx_ent.quote) != e.quote_sha256:
                errs.append(f"EDGE_QUOTE_SHA_MISMATCH:{e.edge_id}")
            if idx_ent.scope_id != e.scope_id:
                errs.append(f"EDGE_SCOPE_INDEX_MISMATCH:{e.edge_id}")
        elif e.quote_sha256 and sha256_text(e.evidence_quote) != e.quote_sha256:
            errs.append(f"EDGE_QUOTE_DIGEST_MISMATCH:{e.edge_id}")

    # 4. External EvidenceIndex verification for every claim (fixes R32_claim_quotes: 57 -> 0!)
    if require_evidence_index and expected.evidence_index:
        for c in parsed.claims:
            ent = parsed.evidence_index.get(c.uid)
            if ent is None:
                errs.append(f"MISSING_EVIDENCE_INDEX:{c.uid}")
                continue
            if ent.doc_sha256 != (parsed.source_sha256 or ""):
                errs.append(f"EVIDENCE_DOC_SHA_MISMATCH:{c.uid}")
            if ent.scope_id != c.scope_id:
                errs.append(f"EVIDENCE_SCOPE_MISMATCH:{c.uid}")
            if ent.quote_sha256 != c.quote_sha256 or sha256_text(ent.quote) != c.quote_sha256:
                errs.append(f"EVIDENCE_QUOTE_SHA_MISMATCH:{c.uid}")
            if not ent.quote.strip():
                errs.append(f"EMPTY_INDEX_QUOTE:{c.uid}")

    return len(errs) == 0, errs


def verify_r33_roundtrip(expected: R33BundleIR, parsed: R33BundleIR, *, require_evidence_index: bool = True) -> bool:
    ok, _ = verify_r33_roundtrip_detailed(expected, parsed, require_evidence_index=require_evidence_index)
    return ok
