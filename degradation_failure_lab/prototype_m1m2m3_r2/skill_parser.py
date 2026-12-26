"""R2 Arm-Blind Round-Trip Skill Parser (reads ONLY rendered SKILL.md texts, NO side-channel JSON!).

If a SkillBank has no structured Markdown rule section (e.g. unmodified original prose),
returns RuleBundleIR(consumable=False, non_consumable_reason='UNSTRUCTURED_PROSE_ONLY_REQUIRES_REAL_MODEL').
"""
from __future__ import annotations

import re
from typing import Any, Dict, List

from .schema import (
    ActionFact,
    ConflictRecord,
    EntityAnchor,
    GateRule,
    OverrideRule,
    RuleBundleIR,
    StatusRule,
    ThresholdRule,
    UpstreamGap,
)

RE_RULE_LINE = re.compile(r"^- \[([A-Z_]+)\]\s+(.+)$")


def _parse_kv_fields(body: str) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for part in body.split(" | "):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def parse_rendered_skillbank(rendered_skills: Dict[str, str]) -> RuleBundleIR:
    """Strictly parse structured evidence & rules back from rendered SKILL.md texts alone."""
    found_section = False
    source_sha = None
    anchors: List[EntityAnchor] = []
    actions: List[ActionFact] = []
    statuses: List[StatusRule] = []
    thresholds: List[ThresholdRule] = []
    overrides: List[OverrideRule] = []
    gates: List[GateRule] = []
    conflicts: List[ConflictRecord] = []
    gaps: List[UpstreamGap] = []

    seen_a, seen_f, seen_s, seen_t, seen_o, seen_g, seen_c, seen_gp = (set() for _ in range(8))

    for sid in sorted(rendered_skills.keys()):
        text = rendered_skills[sid]
        in_block = False
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if line == "## [Structured Evidence & Rules]":
                in_block = True
                found_section = True
                continue
            if line == "## [/Structured Evidence & Rules]":
                in_block = False
                continue
            if not in_block:
                continue

            m = RE_RULE_LINE.match(line)
            if not m:
                continue
            tag, body = m.group(1), m.group(2)
            kv = _parse_kv_fields(body)

            if tag == "META":
                source_sha = kv.get("source_sha256")
            elif tag == "ANCHOR":
                key = (kv.get("id"), kv.get("text"))
                if key not in seen_a:
                    seen_a.add(key)
                    anchors.append(EntityAnchor(
                        anchor_id=kv.get("id", ""),
                        text=kv.get("text", ""),
                        category=kv.get("category", ""),
                        binding_level=kv.get("binding", "UNSPECIFIED"),
                        line=int(kv.get("line", "0")),
                        quote=kv.get("text", ""),
                        section_kind=kv.get("section", ""),
                    ))
            elif tag == "ACTION":
                key = (kv.get("id"), kv.get("slot"), kv.get("target"), kv.get("object_norm"))
                if key not in seen_f:
                    seen_f.add(key)
                    actions.append(ActionFact(
                        fact_id=kv.get("id", ""),
                        action_kind=kv.get("kind", ""),
                        role_slot=kv.get("slot", ""),
                        actor="agent",
                        object_text=kv.get("object_norm", ""),
                        object_norm=kv.get("object_norm", ""),
                        target_entity=kv.get("target", ""),
                        direction=kv.get("direction", ""),
                        polarity=kv.get("polarity", "UNSPECIFIED"),
                        exclusivity=kv.get("exclusivity", "UNSPECIFIED"),
                        line=int(kv.get("line", "0")),
                        quote="",
                        section_kind=kv.get("section", ""),
                        provenance=kv.get("provenance", "UPSTREAM_SOURCE"),
                    ))
            elif tag == "STATUS":
                key = (kv.get("id"), kv.get("status"), kv.get("polarity"))
                if key not in seen_s:
                    seen_s.add(key)
                    statuses.append(StatusRule(
                        rule_id=kv.get("id", ""),
                        status_value=kv.get("status", ""),
                        polarity=kv.get("polarity", ""),
                        scope_object=kv.get("scope", "generic_record"),
                        line=int(kv.get("line", "0")),
                        quote="",
                        section_kind=kv.get("section", ""),
                        provenance=kv.get("provenance", "UPSTREAM_SOURCE"),
                    ))
            elif tag == "THRESHOLD":
                key = (kv.get("id"), kv.get("object_norm"), kv.get("value"), kv.get("unit"))
                if key not in seen_t:
                    seen_t.add(key)
                    vtag = kv.get("version")
                    thresholds.append(ThresholdRule(
                        rule_id=kv.get("id", ""),
                        object_norm=kv.get("object_norm", ""),
                        operator=kv.get("op", "GT"),
                        value=float(kv.get("value", "0")),
                        unit=kv.get("unit", ""),
                        version_tag=None if vtag in (None, "", "none") else vtag,
                        line=int(kv.get("line", "0")),
                        quote="",
                        section_kind=kv.get("section", ""),
                        provenance=kv.get("provenance", "UPSTREAM_SOURCE"),
                    ))
            elif tag == "OVERRIDE":
                key = (kv.get("id"), kv.get("policy"), kv.get("line"))
                if key not in seen_o:
                    seen_o.add(key)
                    overrides.append(OverrideRule(
                        rule_id=kv.get("id", ""),
                        policy_kind=kv.get("policy", "UNSPECIFIED"),
                        precondition_required=(kv.get("precondition_required", "false").lower() == "true"),
                        summary=kv.get("policy", ""),
                        line=int(kv.get("line", "0")),
                        quote="",
                        section_kind=kv.get("section", ""),
                        provenance=kv.get("provenance", "UPSTREAM_SOURCE"),
                    ))
            elif tag == "GATE":
                key = (kv.get("id"), kv.get("kind"), kv.get("line"))
                if key not in seen_g:
                    seen_g.add(key)
                    fb_raw = kv.get("fallbacks", "none")
                    fbs = [] if fb_raw in ("", "none") else [x.strip() for x in fb_raw.split(",") if x.strip()]
                    gates.append(GateRule(
                        rule_id=kv.get("id", ""),
                        rule_kind=kv.get("kind", ""),
                        summary=kv.get("kind", ""),
                        fallback_artifact_types=fbs,
                        line=int(kv.get("line", "0")),
                        quote="",
                        section_kind=kv.get("section", ""),
                        provenance=kv.get("provenance", "UPSTREAM_SOURCE"),
                    ))
            elif tag == "CONFLICT":
                key = (kv.get("id"), kv.get("kind"), kv.get("target_key"))
                if key not in seen_c:
                    seen_c.add(key)
                    vals = [x.strip() for x in kv.get("values", "").split(",") if x.strip()]
                    lns = [int(x) for x in kv.get("lines", "").split(",") if x.strip().isdigit()]
                    conflicts.append(ConflictRecord(
                        conflict_id=kv.get("id", ""),
                        conflict_kind=kv.get("kind", ""),
                        target_key=kv.get("target_key", ""),
                        competing_values=vals,
                        evidence_lines=lns,
                        resolution_status=kv.get("status", "CONFLICT"),
                    ))
            elif tag == "GAP":
                key = (kv.get("id"), kv.get("category"))
                if key not in seen_gp:
                    seen_gp.add(key)
                    lns = [int(x) for x in kv.get("lines", "").split(",") if x.strip().isdigit()]
                    gaps.append(UpstreamGap(
                        gap_id=kv.get("id", ""),
                        category=kv.get("category", ""),
                        description=kv.get("desc", ""),
                        why_unrecoverable_upstream="",
                        evidence_lines=lns,
                    ))

    if not found_section:
        return RuleBundleIR(
            consumable=False,
            non_consumable_reason="UNSTRUCTURED_PROSE_ONLY_REQUIRES_REAL_MODEL",
        )

    return RuleBundleIR(
        consumable=True,
        source_sha256=source_sha,
        anchors=anchors,
        action_facts=actions,
        status_rules=statuses,
        threshold_rules=thresholds,
        override_rules=overrides,
        gate_rules=gates,
        conflicts=conflicts,
        upstream_gaps=gaps,
    )


def verify_roundtrip_fidelity(expected_ir: RuleBundleIR, parsed_ir: RuleBundleIR) -> Dict[str, Any]:
    """Compare semantic sets between generator IR and Markdown-round-tripped Skill IR."""
    if not expected_ir.consumable:
        return {
            "consumable": parsed_ir.consumable,
            "fidelity_ok": (not parsed_ir.consumable),
            "note": "Unstructured prose bank properly flagged NOT_CONSUMABLE.",
        }

    checks = {
        "anchors": {(a.text, a.category, a.binding_level, a.line) for a in expected_ir.anchors}
        == {(a.text, a.category, a.binding_level, a.line) for a in parsed_ir.anchors},
        "actions": {(f.action_kind, f.role_slot, f.target_entity, f.polarity, f.exclusivity, f.object_norm, f.line) for f in expected_ir.action_facts}
        == {(f.action_kind, f.role_slot, f.target_entity, f.polarity, f.exclusivity, f.object_norm, f.line) for f in parsed_ir.action_facts},
        "status_rules": {(r.status_value, r.polarity, r.line) for r in expected_ir.status_rules}
        == {(r.status_value, r.polarity, r.line) for r in parsed_ir.status_rules},
        "threshold_rules": {(r.object_norm, r.value, r.unit, r.line) for r in expected_ir.threshold_rules}
        == {(r.object_norm, r.value, r.unit, r.line) for r in parsed_ir.threshold_rules},
        "override_rules": {(r.policy_kind, r.precondition_required, r.line) for r in expected_ir.override_rules}
        == {(r.policy_kind, r.precondition_required, r.line) for r in parsed_ir.override_rules},
        "gate_rules": {(r.rule_kind, tuple(r.fallback_artifact_types), r.line) for r in expected_ir.gate_rules}
        == {(r.rule_kind, tuple(r.fallback_artifact_types), r.line) for r in parsed_ir.gate_rules},
        "conflicts": {(c.conflict_kind, c.target_key, tuple(c.competing_values)) for c in expected_ir.conflicts}
        == {(c.conflict_kind, c.target_key, tuple(c.competing_values)) for c in parsed_ir.conflicts},
        "upstream_gaps": {(g.category, tuple(g.evidence_lines)) for g in expected_ir.upstream_gaps}
        == {(g.category, tuple(g.evidence_lines)) for g in parsed_ir.upstream_gaps},
    }
    return {
        "consumable": parsed_ir.consumable,
        "fidelity_ok": all(checks.values()),
        "field_checks": checks,
    }
