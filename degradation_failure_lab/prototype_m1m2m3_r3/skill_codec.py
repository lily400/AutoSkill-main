"""R3 Lossless Human-Readable Skill Markdown Codec & Round-Trip Parser (ZERO side-channel JSON).

Every evaluation reads ONLY actual written SKILL.md texts through parse_r3_skillbank().
Unstructured prose SkillBanks (original A-group) cleanly return consumable=False -> NOT_CONSUMABLE.
"""
from __future__ import annotations

from hashlib import sha256
import re
from typing import Any, Dict, List, Optional, Tuple

from .schema import JointCouplingEdge, PrecedenceEdge, R3BundleIR, ScopedClaim, UpstreamGap
from .scoped_parser import parse_document_to_r3_ir

RE_R3_LINE = re.compile(r"^- \[([A-Z_]+)\]\s+(.+)$")


def _esc(val: Optional[str]) -> str:
    if val is None:
        return "none"
    return str(val).replace("\n", " ").replace("|", "/").strip() or "none"


def _unesc(val: str) -> Optional[str]:
    v = val.strip()
    return None if v in ("", "none") else v


def render_r3_markdown_block(ir: R3BundleIR) -> str:
    """Serialize R3BundleIR into auditable Markdown lines with ZERO arm/task labels."""
    lines = ["", "## [Structured Scoped Rules & Evidence Graph]"]
    if ir.source_sha256:
        lines.append(f"- [META] source_sha256={ir.source_sha256[:16]}")

    for c in ir.claims:
        lines.append(
            f"- [CLAIM] uid={_esc(c.uid)} | kind={_esc(c.claim_kind)} | scope={_esc(c.scope_id)} "
            f"| artifact={_esc(c.artifact_id)} | artifact_kind={_esc(c.artifact_kind)} "
            f"| target={_esc(c.target_object)} | op={_esc(c.action_or_op)} | slot={_esc(c.role_slot)} "
            f"| value={_esc(c.value)} | unit={_esc(c.unit)} | polarity={_esc(c.polarity)} "
            f"| exclusivity={_esc(c.exclusivity)} | version={_esc(c.local_version)} "
            f"| version_source={_esc(c.version_source)} | line={c.line} | header_line={c.header_line} "
            f"| active={str(c.active).lower()} | provenance={_esc(c.provenance)} | speaker={_esc(c.speaker_role)}"
        )

    for e in ir.precedence_edges:
        lines.append(
            f"- [EDGE] id={_esc(e.edge_id)} | kind={_esc(e.edge_kind)} | scope={_esc(e.scope_id)} "
            f"| winner={_esc(e.winner_ref)} | loser={_esc(e.loser_ref)} | line={e.evidence_line} "
            f"| source={_esc(e.edge_source)} | eligible={str(e.eligible).lower()} | quote={_esc(e.evidence_quote)}"
        )

    for jc in ir.joint_couplings:
        lines.append(
            f"- [COUPLING] id={_esc(jc.coupling_id)} | scope={_esc(jc.scope_id)} "
            f"| keys={','.join(_esc(k) for k in jc.target_keys)} | shared={_esc(jc.shared_attribute)} "
            f"| line={jc.evidence_line} | source={_esc(jc.edge_source)} | quote={_esc(jc.evidence_quote)}"
        )

    for g in ir.upstream_gaps:
        lns = ",".join(str(x) for x in g.evidence_lines) if g.evidence_lines else "none"
        lines.append(
            f"- [GAP] id={_esc(g.gap_id)} | category={_esc(g.category)} | scope={_esc(g.scope_id)} "
            f"| lines={lns} | desc={_esc(g.description)}"
        )

    lines.append("## [/Structured Scoped Rules & Evidence Graph]")
    return "\n".join(lines) + "\n"


def _parse_kv(body: str) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for part in body.split(" | "):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def parse_r3_skillbank(rendered_skills: Dict[str, str]) -> R3BundleIR:
    """Strictly parse R3 claims, precedence edges & couplings back from rendered SKILL.md texts alone."""
    found = False
    src_sha = None
    claims: List[ScopedClaim] = []
    edges: List[PrecedenceEdge] = []
    couplings: List[JointCouplingEdge] = []
    gaps: List[UpstreamGap] = []
    seen_c, seen_e, seen_jc, seen_g = set(), set(), set(), set()

    for sid in sorted(rendered_skills.keys()):
        in_block = False
        for raw in rendered_skills[sid].splitlines():
            line = raw.strip()
            if line == "## [Structured Scoped Rules & Evidence Graph]":
                in_block = True
                found = True
                continue
            if line == "## [/Structured Scoped Rules & Evidence Graph]":
                in_block = False
                continue
            if not in_block:
                continue
            m = RE_R3_LINE.match(line)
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
                        uid=uid,
                        claim_kind=kv.get("kind", ""),
                        scope_id=kv.get("scope", "GLOBAL"),
                        artifact_id=kv.get("artifact", ""),
                        artifact_kind=kv.get("artifact_kind", ""),
                        target_object=kv.get("target", ""),
                        action_or_op=kv.get("op", ""),
                        role_slot=kv.get("slot", "none"),
                        value=kv.get("value", ""),
                        unit=kv.get("unit", "none"),
                        polarity=kv.get("polarity", "UNSPECIFIED"),
                        exclusivity=kv.get("exclusivity", "UNSPECIFIED"),
                        local_version=_unesc(kv.get("version", "none")),
                        version_source=kv.get("version_source", "NONE"),
                        line=int(kv.get("line", "0")),
                        header_line=int(kv.get("header_line", "0")),
                        quote="",
                        speaker_role=_unesc(kv.get("speaker", "none")),
                        active=(kv.get("active", "true").lower() == "true"),
                        provenance=kv.get("provenance", "UPSTREAM_SOURCE"),
                    ))
            elif tag == "EDGE":
                eid = kv.get("id", "")
                if eid not in seen_e:
                    seen_e.add(eid)
                    edges.append(PrecedenceEdge(
                        edge_id=eid,
                        edge_kind=kv.get("kind", ""),
                        scope_id=kv.get("scope", "GLOBAL"),
                        winner_ref=kv.get("winner", ""),
                        loser_ref=kv.get("loser", ""),
                        evidence_quote=_unesc(kv.get("quote", "none")) or "",
                        evidence_line=int(kv.get("line", "0")),
                        edge_source=kv.get("source", "AUTO_EXTRACTED"),
                        eligible=(kv.get("eligible", "true").lower() == "true"),
                    ))
            elif tag == "COUPLING":
                cid = kv.get("id", "")
                if cid not in seen_jc:
                    seen_jc.add(cid)
                    keys = [k.strip() for k in kv.get("keys", "").split(",") if k.strip()]
                    couplings.append(JointCouplingEdge(
                        coupling_id=cid,
                        scope_id=kv.get("scope", "GLOBAL"),
                        target_keys=keys,
                        shared_attribute=kv.get("shared", "local_version"),
                        evidence_quote=_unesc(kv.get("quote", "none")) or "",
                        evidence_line=int(kv.get("line", "0")),
                        edge_source=kv.get("source", "AUTO_EXTRACTED"),
                    ))
            elif tag == "GAP":
                gid = kv.get("id", "")
                if gid not in seen_g:
                    seen_g.add(gid)
                    lns = [int(x) for x in kv.get("lines", "").split(",") if x.strip().isdigit()]
                    gaps.append(UpstreamGap(
                        gap_id=gid,
                        category=kv.get("category", ""),
                        scope_id=kv.get("scope", "GLOBAL"),
                        description=kv.get("desc", ""),
                        evidence_lines=lns,
                    ))

    if not found:
        return R3BundleIR(
            consumable=False,
            non_consumable_reason="UNSTRUCTURED_PROSE_ONLY_REQUIRES_REAL_MODEL",
        )
    return R3BundleIR(
        consumable=True,
        source_sha256=src_sha,
        claims=claims,
        precedence_edges=edges,
        joint_couplings=couplings,
        upstream_gaps=gaps,
    )


def verify_r3_roundtrip_fidelity(expected_ir: R3BundleIR, parsed_ir: R3BundleIR) -> Dict[str, Any]:
    if not expected_ir.consumable:
        return {"consumable": parsed_ir.consumable, "fidelity_ok": not parsed_ir.consumable}
    c_exp = {
        (c.uid, c.claim_kind, c.scope_id, c.artifact_id, c.target_object, c.action_or_op,
         c.role_slot, c.value, c.unit, c.polarity, c.exclusivity, c.local_version,
         c.version_source, c.line, c.header_line, c.active, c.provenance)
        for c in expected_ir.claims
    }
    c_got = {
        (c.uid, c.claim_kind, c.scope_id, c.artifact_id, c.target_object, c.action_or_op,
         c.role_slot, c.value, c.unit, c.polarity, c.exclusivity, c.local_version,
         c.version_source, c.line, c.header_line, c.active, c.provenance)
        for c in parsed_ir.claims
    }
    e_exp = {(e.edge_id, e.edge_kind, e.scope_id, e.winner_ref, e.loser_ref, e.evidence_line, e.edge_source, e.eligible) for e in expected_ir.precedence_edges}
    e_got = {(e.edge_id, e.edge_kind, e.scope_id, e.winner_ref, e.loser_ref, e.evidence_line, e.edge_source, e.eligible) for e in parsed_ir.precedence_edges}
    j_exp = {(j.coupling_id, j.scope_id, tuple(j.target_keys), j.shared_attribute, j.evidence_line, j.edge_source) for j in expected_ir.joint_couplings}
    j_got = {(j.coupling_id, j.scope_id, tuple(j.target_keys), j.shared_attribute, j.evidence_line, j.edge_source) for j in parsed_ir.joint_couplings}
    checks = {"claims": c_exp == c_got, "precedence_edges": e_exp == e_got, "joint_couplings": j_exp == j_got}
    return {"consumable": True, "fidelity_ok": all(checks.values()), "checks": checks}


def generate_r3_skill_variants(
    source_text: str,
    original_skills: Dict[str, str],
) -> Dict[str, Any]:
    """Generate anonymized R3 IR & rendered SkillBanks for original / m1_only / m2_only / m1_plus_m2."""
    arm_irs = {
        "original": R3BundleIR(
            consumable=False,
            non_consumable_reason="UNSTRUCTURED_PROSE_ONLY_REQUIRES_REAL_MODEL",
            source_sha256=sha256(source_text.encode("utf-8")).hexdigest(),
        ),
        "m1_only": parse_document_to_r3_ir(source_text, include_m1=True, include_m2=False),
        "m2_only": parse_document_to_r3_ir(source_text, include_m1=False, include_m2=True),
        "m1_plus_m2": parse_document_to_r3_ir(source_text, include_m1=True, include_m2=True),
    }
    target_id = sorted(original_skills.keys())[0] if original_skills else "anon_skill"
    rendered_banks: Dict[str, Dict[str, str]] = {}
    for arm, ir in arm_irs.items():
        bank = dict(original_skills) if original_skills else {target_id: "# Skill\n"}
        if arm != "original":
            bank[target_id] = bank[target_id].rstrip("\n") + "\n" + render_r3_markdown_block(ir)
        rendered_banks[arm] = bank
    return {"target_skill_id": target_id, "arm_irs": arm_irs, "rendered_banks": rendered_banks}
