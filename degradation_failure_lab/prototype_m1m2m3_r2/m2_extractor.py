"""R2 M2: Object-Scoped, Polarity-Aware Eligibility, Status, Threshold & Override Extractor.

Key R2 upgrades over R1:
  1. Status polarity parsing: distinguishes 'Draft files are eligible' (ALLOWED) vs 'Draft files must be rejected' (EXCLUDED),
     and detects STATUS_POLICY_CONFLICT when the same status is both allowed and excluded without precedence.
  2. Object-scoped numeric thresholds: attaches each threshold to its normalized subject/object noun phrase
     ('invoice' vs 'support ticket' vs 'main wall') so distinct objects with the same unit NEVER trigger false conflicts!
  3. Evidence-grounded supersession policy: emits ELIGIBILITY_BEFORE_SUPERSEDE ONLY when evidence links supersession to
     eligibility/valid status; otherwise emits UNSPECIFIED (never forces one global order onto all supersession scenes).
  4. Can run completely independently of M1 (empty anchors/facts) for pure m2_only ablation!
"""
from __future__ import annotations

from collections import defaultdict
import re
from typing import List, Optional, Tuple

from .m1_extractor import normalize_object, split_sentences
from .schema import (
    ActionFact,
    ConflictRecord,
    EntityAnchor,
    GateRule,
    OverrideRule,
    SourceSegment,
    StatusRule,
    ThresholdRule,
    UpstreamGap,
)

# Status terms and predicate polarity cues (evaluated strictly per sentence)
RE_STATUS_WORD = re.compile(
    r"\b(draft|preliminary|corrupt|provisional|revoked|cancelled|non-final|non-authoritative|invalid|unauthorized)\b",
    re.I,
)
RE_STATUS_EXCLUDE_CUE = re.compile(
    r"\b(?:ignor(?:e|ed|es|ing)|exclud(?:e|ed|es|ing)|reject(?:ed|s|ing)?|discard(?:ed|s|ing)?|"
    r"disqualif(?:y|ied|ies)|do\s+not\s+(?:use|rely\s+on)|must\s+not\s+be\s+used|cannot\s+be\s+used|"
    r"may\s+not\s+be\s+used|not\s+eligible|ineligible|prohibited|forbidden|never\s+use|invalid|drop(?:ped|s)?|disallowed)\b",
    re.I,
)
RE_STATUS_ALLOW_CUE = re.compile(
    r"\b(?:are\s+eligible|is\s+eligible|eligible\s+for|allowed|permitted|accepted|valid\s+for|may\s+be\s+used|can\s+be\s+used)\b",
    re.I,
)
RE_STATUS_NEG_BEFORE_ALLOW = re.compile(
    r"\b(?:not|never|no|neither|nor|cannot|can\s+not|must\s+not|may\s+not)\s+(?:be\s+)?(?:eligible|allowed|permitted|accepted|valid|used)\b",
    re.I,
)

# Thresholds with object-context extraction
RE_THRESHOLD_WITH_CONTEXT = re.compile(
    r"(?:(?:exceed(?:s|ed)?|over|more\s+than|greater\s+than|>|>=|"
    r"max(?:imum)?\s+(?:allowed|permitted)\s+age[^.\n:]{0,60}?:|"
    r"max(?:imum)?(?:\s+allowed|\s+permitted)?\s+age(?:\s+of)?|"
    r"threshold[^.\n:]{0,45}?:|older\s+than)\s*)(\d+(?:\.\d+)?)\s*(days?|hours?|minutes?)",
    re.I,
)
RE_OBJECT_FOR_PATTERN = re.compile(
    r"\bfor\s+(?:the\s+|an?\s+|any\s+)?([A-Za-z][A-Za-z0-9\- ]{1,35}?)(?=\s*(?::|at\s+|before\s+|is\s+|are\s+|exceed|over|more|greater|older|must|may|should|$))",
    re.I,
)
RE_OBJECT_BEFORE_OVER = re.compile(
    r"\b(?:an?|the|any|each|every)\s+([A-Za-z][A-Za-z0-9\- ]{1,35}?)\s+(?:exceed(?:s|ed)?|over|more\s+than|greater\s+than|older\s+than|aged)\b",
    re.I,
)
RE_VERSION_TAG = re.compile(r"\b(?:v|version\s*)\d+(?:\.\d+)*\b", re.I)

# Supersession & gating patterns
RE_SUPERSEDE = re.compile(
    r"\b(?:supersed(?:e|es|ed|ing)|overrid(?:e|es|den|ing)|replac(?:e|es|ed|ing))\b",
    re.I,
)
RE_SUPERSEDE_ELIG_GUARD = re.compile(
    r"\b(?:if\s+an?\s+(?:eligible|valid|official|authoritative)|only\s+(?:an?\s+)?(?:eligible|valid|official|authoritative)[^.\n]{0,40}(?:supersed|overrid|replac)|"
    r"(?:draft|preliminary|corrupt|revoked|ineligible|invalid|non-authoritative)[^.\n]{0,45}(?:cannot|must\s+not|may\s+not|never)\s+(?:supersed|overrid|replac))\b",
    re.I,
)
RE_PRECONDITION = re.compile(
    r"\b(?:must\s+not\s+[^.\n]{3,80}\s+until|proceed\s+only\s+if|only\s+if|only\s+when|must\s+always\s+be\s+included|first\s+obligation\s+is\s+to|requires?[^.\n]{3,60}before)\b",
    re.I,
)
RE_FALLBACK = re.compile(
    r"\b(?:either\s+[^.\n]{5,110}\s+or\s+(?:from\s+|via\s+)?[^.\n]{5,110}|alternatively|fallback|unless\s+[^.\n]{5,90})\b",
    re.I,
)
RE_FALLBACK_ARTIFACT = re.compile(
    r"\b(?:from|via)\s+(?:an?\s+)?(?:valid|approved|official)?\s*`?([a-z][a-z0-9_]{2,40})`?\s+artifact\b",
    re.I,
)
RE_HALT_ON_CONFLICT = re.compile(
    r"\b(?:contradict(?:ory|ion)?|conflict(?:ing)?|inconsisten(?:t|cy)|mismatch)\b[^.\n]{0,100}\b(?:halt|alert|block|stop|reject|fail)\b",
    re.I,
)


def _extract_threshold_object(sentence: str) -> str:
    """Extract normalized target object for a numeric threshold strictly from the same sentence."""
    m_for = RE_OBJECT_FOR_PATTERN.search(sentence)
    if m_for:
        return normalize_object(m_for.group(1))
    m_bef = RE_OBJECT_BEFORE_OVER.search(sentence)
    if m_bef:
        return normalize_object(m_bef.group(1))
    # Fallback: take noun phrase immediately before 'exceeds/over/older than'
    m_gen = re.search(r"([A-Za-z][A-Za-z\-]+(?:\s+[A-Za-z][A-Za-z\-]+){0,2})\s+(?:over|exceed|older\s+than|>|>=)", sentence, re.I)
    if m_gen:
        cand = normalize_object(m_gen.group(1))
        if cand and cand not in ("age", "threshold", "allowed", "maximum", "max", "must", "may"):
            return cand
    return "unspecified_object"


def run_m2(
    segments: List[SourceSegment],
    anchors: Optional[List[EntityAnchor]] = None,
    facts: Optional[List[ActionFact]] = None,
) -> Tuple[List[StatusRule], List[ThresholdRule], List[OverrideRule], List[GateRule], List[ConflictRecord], List[UpstreamGap]]:
    """Run R2 M2 extraction. Works standalone (anchors=None, facts=None) for clean m2_only ablation."""
    anchors = anchors or []
    facts = facts or []

    status_rules: List[StatusRule] = []
    threshold_rules: List[ThresholdRule] = []
    override_rules: List[OverrideRule] = []
    gate_rules: List[GateRule] = []
    conflicts: List[ConflictRecord] = []
    gaps: List[UpstreamGap] = []

    seen_status = set()
    seen_thresh = set()
    seen_override = set()
    seen_gate = set()

    current_version: Optional[str] = None
    has_explicit_supersede = False

    for seg in segments:
        line = seg.text
        ln = seg.line_start
        sec = seg.section_kind

        # Track version tags on artifact/section headers
        vm = RE_VERSION_TAG.search(line)
        if vm and (sec in ("NORMATIVE_CONTEXT", "ARTIFACT_SECTION") or line.startswith(("Artifact", "#", "-"))):
            current_version = vm.group(0).lower().replace("version", "v").replace(" ", "")

        if sec not in ("NORMATIVE_CONTEXT", "ARTIFACT_SECTION"):
            continue

        for sent in split_sentences(line):
            sent_vm = RE_VERSION_TAG.search(sent)
            vtag = (sent_vm.group(0).lower().replace("version", "v").replace(" ", "")) if sent_vm else current_version

            # 1. Polarity-aware status rules (never equate mention of 'draft' with exclusion!)
            status_hits = sorted({m.group(1).lower() for m in RE_STATUS_WORD.finditer(sent)})
            if status_hits:
                is_neg_allow = bool(RE_STATUS_NEG_BEFORE_ALLOW.search(sent))
                is_excl = is_neg_allow or bool(RE_STATUS_EXCLUDE_CUE.search(sent))
                is_allow = (not is_neg_allow) and bool(RE_STATUS_ALLOW_CUE.search(sent))
                pol: Optional[str] = None
                if is_excl and not is_allow:
                    pol = "EXCLUDED"
                elif is_allow and not is_excl:
                    pol = "ALLOWED"
                if pol is not None:
                    for sv in status_hits:
                        key = (sv, pol, ln)
                        if key not in seen_status:
                            seen_status.add(key)
                            status_rules.append(
                                StatusRule(
                                    rule_id=f"STAT-{len(status_rules)+1:03d}",
                                    status_value=sv,
                                    polarity=pol,
                                    scope_object="generic_record",
                                    line=ln,
                                    quote=sent[:220],
                                    section_kind=sec,
                                )
                            )

            # 2. Object-scoped numeric thresholds
            for tm in RE_THRESHOLD_WITH_CONTEXT.finditer(sent):
                val = float(tm.group(1))
                unit = tm.group(2).lower().rstrip("s")
                obj_norm = _extract_threshold_object(sent)
                key = (obj_norm, val, unit, vtag, ln)
                if key not in seen_thresh:
                    seen_thresh.add(key)
                    threshold_rules.append(
                        ThresholdRule(
                            rule_id=f"THR-{len(threshold_rules)+1:03d}",
                            object_norm=obj_norm,
                            operator="GT",
                            value=val,
                            unit=unit,
                            version_tag=vtag,
                            line=ln,
                            quote=sent[:220],
                            section_kind=sec,
                        )
                    )

            # 3. Evidence-grounded supersession / override rules (NO blind global default order!)
            if RE_SUPERSEDE.search(sent):
                has_explicit_supersede = True
                has_guard = bool(RE_SUPERSEDE_ELIG_GUARD.search(sent))
                pkind = "ELIGIBILITY_BEFORE_SUPERSEDE" if has_guard else "UNSPECIFIED"
                summary = (
                    "Eligible/valid precondition explicitly required before supersession"
                    if has_guard
                    else "Supersession mentioned without explicit eligibility precondition or precedence"
                )
                key = (pkind, ln)
                if key not in seen_override:
                    seen_override.add(key)
                    override_rules.append(
                        OverrideRule(
                            rule_id=f"OVR-{len(override_rules)+1:03d}",
                            policy_kind=pkind,
                            precondition_required=has_guard,
                            summary=summary,
                            line=ln,
                            quote=sent[:220],
                            section_kind=sec,
                        )
                    )

            # 4. Precondition gates, fallback paths, hard prohibitions
            if RE_PRECONDITION.search(sent):
                key = ("PRECONDITION_GATE", ln)
                if key not in seen_gate:
                    seen_gate.add(key)
                    gate_rules.append(
                        GateRule(
                            rule_id=f"GATE-{len(gate_rules)+1:03d}",
                            rule_kind="PRECONDITION_GATE",
                            summary="Precondition gating requirement in normative source",
                            fallback_artifact_types=[],
                            line=ln, quote=sent[:220], section_kind=sec,
                        )
                    )

            if RE_FALLBACK.search(sent):
                fb_arts = sorted({m.group(1) for m in RE_FALLBACK_ARTIFACT.finditer(sent)})
                key = ("FALLBACK_PATH", ln)
                if key not in seen_gate:
                    seen_gate.add(key)
                    gate_rules.append(
                        GateRule(
                            rule_id=f"GATE-{len(gate_rules)+1:03d}",
                            rule_kind="FALLBACK_PATH",
                            summary="Alternative/fallback satisfaction path in normative source",
                            fallback_artifact_types=fb_arts,
                            line=ln, quote=sent[:220], section_kind=sec,
                        )
                    )

            if RE_HALT_ON_CONFLICT.search(sent):
                key = ("HARD_PROHIBITION", ln)
                if key not in seen_gate:
                    seen_gate.add(key)
                    gate_rules.append(
                        GateRule(
                            rule_id=f"GATE-{len(gate_rules)+1:03d}",
                            rule_kind="HARD_PROHIBITION",
                            summary="Contradiction/conflict halts execution",
                            fallback_artifact_types=[],
                            line=ln, quote=sent[:220], section_kind=sec,
                        )
                    )

    # 5. Conflict Detection (strictly within overlapping object/scope!)
    # 5a. Status polarity conflict (same status both ALLOWED and EXCLUDED)
    st_by_val = defaultdict(list)
    for sr in status_rules:
        st_by_val[sr.status_value].append(sr)
    for sv, srs in sorted(st_by_val.items()):
        pols = sorted({r.polarity for r in srs})
        if len(pols) >= 2:
            conflicts.append(
                ConflictRecord(
                    conflict_id=f"CONF-M2-{len(conflicts)+1:03d}",
                    conflict_kind="STATUS_POLICY_CONFLICT",
                    target_key=f"status:{sv}",
                    competing_values=pols,
                    evidence_lines=sorted({r.line for r in srs}),
                    resolution_status="CONFLICT",
                    summary=f"Status '{sv}' has contradictory rules {pols} without precedence.",
                )
            )

    # 5b. Object-scoped threshold conflict (SAME object_norm + SAME unit, distinct values!)
    thr_by_obj_unit = defaultdict(list)
    for tr in threshold_rules:
        thr_by_obj_unit[(tr.object_norm, tr.unit)].append(tr)
    for (obj_norm, unit), trs in sorted(thr_by_obj_unit.items()):
        distinct_vals = sorted({r.value for r in trs})
        if len(distinct_vals) >= 2:
            conflicts.append(
                ConflictRecord(
                    conflict_id=f"CONF-M2-{len(conflicts)+1:03d}",
                    conflict_kind="THRESHOLD_CONFLICT",
                    target_key=f"{obj_norm}:{unit}",
                    competing_values=[str(v) for v in distinct_vals],
                    evidence_lines=sorted({r.line for r in trs}),
                    resolution_status="CONFLICT",
                    summary=f"Distinct {unit} thresholds {distinct_vals} apply to same object '{obj_norm}' without explicit governing precedence.",
                )
            )

    # 6. Honest Upstream Gaps (when M1 facts/anchors are provided)
    unspec_providers = [
        f for f in facts
        if f.role_slot == "provider" and f.polarity != "FORBIDDEN" and f.exclusivity == "UNSPECIFIED"
    ]
    if unspec_providers:
        gaps.append(
            UpstreamGap(
                gap_id=f"GAP-{len(gaps)+1:03d}",
                category="PROVIDER_EXCLUSIVITY_UNSPECIFIED",
                description=f"Source mentions receiving from {sorted({f.target_entity for f in unspec_providers})} without an explicit exclusivity clause.",
                why_unrecoverable_upstream="Cannot infer 'only this role is eligible' from 'receive X from Y' alone.",
                evidence_lines=sorted({f.line for f in unspec_providers}),
            )
        )

    if not has_explicit_supersede:
        gaps.append(
            UpstreamGap(
                gap_id=f"GAP-{len(gaps)+1:03d}",
                category="SUPERSESSION_NOT_IN_SOURCE",
                description="No explicit supersession rule found in normative source sections.",
                why_unrecoverable_upstream="Supersession eligibility ordering must come from explicit source rule or downstream public contract.",
                evidence_lines=[],
            )
        )

    ex_phrases = [a for a in anchors if a.category == "EXAMPLE_PHRASE" and a.binding_level == "EXAMPLE_ONLY"]
    if ex_phrases:
        gaps.append(
            UpstreamGap(
                gap_id=f"GAP-{len(gaps)+1:03d}",
                category="EXAMPLE_VS_VERBATIM_UNSPECIFIED",
                description=f"Found {len(ex_phrases)} exemplar phrase(s) introduced by example cues.",
                why_unrecoverable_upstream="Upstream source treats phrase as example only; verbatim obligation requires downstream contract.",
                evidence_lines=[a.line for a in ex_phrases],
            )
        )

    ex_insts = [a for a in anchors if a.category == "EXAMPLE_INSTANCE" and a.binding_level == "EXAMPLE_ONLY"]
    if ex_insts:
        gaps.append(
            UpstreamGap(
                gap_id=f"GAP-{len(gaps)+1:03d}",
                category="EXAMPLE_PERSON_NAMES_NONBINDING",
                description=f"Detected {len(ex_insts)} non-binding example person name(s).",
                why_unrecoverable_upstream="Transcript/intro person names are examples, never gating constraints.",
                evidence_lines=[a.line for a in ex_insts[:6]],
            )
        )

    return status_rules, threshold_rules, override_rules, gate_rules, conflicts, gaps
