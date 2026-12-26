"""R3.2 Lossless Skill Markdown Codec & Round-Trip Parser (ZERO side-channel JSON)."""
from __future__ import annotations

import re
from typing import Dict, List, Optional

from .schema import JointCouplingEdge, PrecedenceEdge, R32BundleIR, ScopedClaim

RE_LINE = re.compile(r"^- \[([A-Z_]+)\]\s+(.+)$")


def _esc(val: Optional[str]) -> str:
    if val is None:
        return "none"
    return str(val).replace("\n", " ").replace("|", "/").strip() or "none"


def _esc_id(val: Optional[str]) -> str:
    """Escape structured event_identity without destroying internal '|' separators."""
    if val is None:
        return "none"
    return str(val).replace("\n", " ").replace(" | ", " / ").strip() or "none"


def _unesc(val: str) -> Optional[str]:
    v = val.strip()
    return None if v in ("", "none") else v


def render_r32_markdown(ir: R32BundleIR) -> str:
    lines = ["", "## [Structured Scoped Rules & Typed Relation Graph v3.2]"]
    if ir.source_sha256:
        lines.append(f"- [META] source_sha256={ir.source_sha256[:16]}")
    for c in ir.claims:
        lines.append(
            f"- [CLAIM] uid={_esc(c.uid)} | kind={_esc(c.claim_kind)} | scope={_esc(c.scope_id)} "
            f"| artifact={_esc(c.artifact_id)} | artifact_kind={_esc(c.artifact_kind)} "
            f"| target={_esc(c.target_object)} | op={_esc(c.action_or_op)} | slot={_esc(c.role_slot)} "
            f"| value={_esc(c.value)} | unit={_esc(c.unit)} | polarity={_esc(c.polarity)} "
            f"| exclusivity={_esc(c.exclusivity)} | version={_esc(c.local_version)} "
            f"| version_source={_esc(c.version_source)} | event_scope={_esc(c.event_scope)} "
            f"| event_identity={_esc_id(c.event_identity)} "
            f"| line={c.line} | header_line={c.header_line} | active={str(c.active).lower()} | provenance={_esc(c.provenance)}"
        )
    for e in ir.precedence_edges:
        lines.append(
            f"- [EDGE] id={_esc(e.edge_id)} | kind={_esc(e.edge_kind)} | scope={_esc(e.scope_id)} "
            f"| target={_esc(e.target_object)} | winner={_esc(e.winner_ref)} | loser={_esc(e.loser_ref)} "
            f"| polarity={_esc(e.polarity)} | condition={_esc(e.condition)} | event_scope={_esc(e.event_scope)} "
            f"| event_identity={_esc_id(e.event_identity)} | uncertainty={_esc(e.uncertainty)} "
            f"| line={e.evidence_line} | source={_esc(e.edge_source)} | eligible={str(e.eligible).lower()} | quote={_esc(e.evidence_quote)}"
        )
    for jc in ir.joint_couplings:
        lines.append(
            f"- [COUPLING] id={_esc(jc.coupling_id)} | scope={_esc(jc.scope_id)} "
            f"| keys={','.join(_esc(k) for k in jc.target_keys)} | shared={_esc(jc.shared_attribute)} "
            f"| line={jc.evidence_line} | source={_esc(jc.edge_source)} | quote={_esc(jc.evidence_quote)}"
        )
    lines.append("## [/Structured Scoped Rules & Typed Relation Graph v3.2]")
    return "\n".join(lines) + "\n"


def _parse_kv(body: str) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for part in body.split(" | "):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def parse_r32_skillbank(rendered_skills: Dict[str, str]) -> R32BundleIR:
    found = False
    src_sha = None
    claims: List[ScopedClaim] = []
    edges: List[PrecedenceEdge] = []
    couplings: List[JointCouplingEdge] = []
    seen_c, seen_e, seen_jc = set(), set(), set()

    for sid in sorted(rendered_skills.keys()):
        in_block = False
        for raw in rendered_skills[sid].splitlines():
            line = raw.strip()
            if line == "## [Structured Scoped Rules & Typed Relation Graph v3.2]":
                in_block = True
                found = True
                continue
            if line == "## [/Structured Scoped Rules & Typed Relation Graph v3.2]":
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
                if uid not in seen_c:
                    seen_c.add(uid)
                    claims.append(ScopedClaim(
                        uid=uid, claim_kind=kv.get("kind", ""), scope_id=kv.get("scope", "GLOBAL"),
                        artifact_id=kv.get("artifact", ""), artifact_kind=kv.get("artifact_kind", ""),
                        target_object=kv.get("target", ""), action_or_op=kv.get("op", ""),
                        role_slot=kv.get("slot", "none"), value=kv.get("value", ""), unit=kv.get("unit", "none"),
                        polarity=kv.get("polarity", "UNSPECIFIED"), exclusivity=kv.get("exclusivity", "UNSPECIFIED"),
                        local_version=_unesc(kv.get("version", "none")), version_source=kv.get("version_source", "NONE"),
                        event_scope=_unesc(kv.get("event_scope", "none")),
                        event_identity=_unesc(kv.get("event_identity", "none")),
                        line=int(kv.get("line", "0")), header_line=int(kv.get("header_line", "0")), quote="",
                        active=(kv.get("active", "true").lower() == "true"),
                        provenance=kv.get("provenance", "UPSTREAM_SOURCE"),
                    ))
            elif tag == "EDGE":
                eid = kv.get("id", "")
                if eid not in seen_e:
                    seen_e.add(eid)
                    edges.append(PrecedenceEdge(
                        edge_id=eid, edge_kind=kv.get("kind", ""), scope_id=kv.get("scope", "GLOBAL"),
                        target_object=kv.get("target", "any"), winner_ref=kv.get("winner", ""),
                        loser_ref=kv.get("loser", ""), polarity=kv.get("polarity", "AFFIRMATIVE"),
                        condition=_unesc(kv.get("condition", "none")),
                        event_scope=_unesc(kv.get("event_scope", "none")),
                        event_identity=_unesc(kv.get("event_identity", "none")),
                        evidence_quote=_unesc(kv.get("quote", "none")) or "",
                        evidence_line=int(kv.get("line", "0")), edge_source=kv.get("source", "EXTRACTOR_B_GENERAL"),
                        uncertainty=kv.get("uncertainty", "NONE"),
                        eligible=(kv.get("eligible", "true").lower() == "true"),
                    ))
            elif tag == "COUPLING":
                cid = kv.get("id", "")
                if cid not in seen_jc:
                    seen_jc.add(cid)
                    keys = [k.strip() for k in kv.get("keys", "").split(",") if k.strip()]
                    couplings.append(JointCouplingEdge(
                        coupling_id=cid, scope_id=kv.get("scope", "GLOBAL"), target_keys=keys,
                        shared_attribute=kv.get("shared", "local_version"),
                        evidence_quote=_unesc(kv.get("quote", "none")) or "",
                        evidence_line=int(kv.get("line", "0")), edge_source=kv.get("source", "EXTRACTOR_B_GENERAL"),
                    ))

    if not found:
        return R32BundleIR(consumable=False, non_consumable_reason="UNSTRUCTURED_PROSE_ONLY_REQUIRES_REAL_MODEL")
    return R32BundleIR(consumable=True, source_sha256=src_sha, claims=claims, precedence_edges=edges, joint_couplings=couplings)


def verify_r32_roundtrip(expected: R32BundleIR, parsed: R32BundleIR) -> bool:
    if not expected.consumable:
        return not parsed.consumable
    c1 = {
        (c.uid, c.claim_kind, c.scope_id, c.artifact_id, c.artifact_kind, c.target_object,
         c.value, c.unit, c.polarity, c.local_version, c.event_scope, c.event_identity, c.line, c.active)
        for c in expected.claims
    }
    c2 = {
        (c.uid, c.claim_kind, c.scope_id, c.artifact_id, c.artifact_kind, c.target_object,
         c.value, c.unit, c.polarity, c.local_version, c.event_scope, c.event_identity, c.line, c.active)
        for c in parsed.claims
    }
    e1 = {
        (e.edge_id, e.edge_kind, e.scope_id, e.target_object, e.winner_ref, e.loser_ref,
         e.polarity, e.condition, e.event_scope, e.event_identity, e.evidence_line, e.edge_source, e.uncertainty, e.eligible)
        for e in expected.precedence_edges
    }
    e2 = {
        (e.edge_id, e.edge_kind, e.scope_id, e.target_object, e.winner_ref, e.loser_ref,
         e.polarity, e.condition, e.event_scope, e.event_identity, e.evidence_line, e.edge_source, e.uncertainty, e.eligible)
        for e in parsed.precedence_edges
    }
    j1 = {(j.coupling_id, j.scope_id, tuple(j.target_keys), j.shared_attribute, j.evidence_line) for j in expected.joint_couplings}
    j2 = {(j.coupling_id, j.scope_id, tuple(j.target_keys), j.shared_attribute, j.evidence_line) for j in parsed.joint_couplings}
    return c1 == c2 and e1 == e2 and j1 == j2
