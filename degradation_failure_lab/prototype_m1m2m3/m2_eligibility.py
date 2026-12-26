"""M2: Zero-hardcoding Eligibility Preconditions, Exclusions, Dependency Ordering & Override Module.

Identifies:
1. Gating preconditions & alternative fallback paths (e.g. 'must not ... until', 'proceed only if', 'either ... or ...').
2. Status/source exclusions ('draft', 'preliminary', 'corrupt', 'provisional', 'revoked', 'non-authoritative').
3. Supersession / override / precedence ordering and the FILTER_BEFORE_SUPERSEDE invariant.
4. Multi-version / numeric threshold conflicts (marks AMBIGUOUS_REQUIRES_PRECEDENCE, never picks first/last).
5. Honest upstream-unrecoverable gaps (e.g. when source mentions a provider without stating exclusivity).
"""
from __future__ import annotations

from collections import defaultdict
import re
from typing import List, Tuple

from .schema import ActionFact, EligibilityRule, EntityAnchor, SourceSegment, UpstreamGap

RE_PRECONDITION = re.compile(
    r"\b(?:must not\s+[^.\n]{3,80}\s+until|proceed only if|only if|only when|must always be included|first obligation is to|requires?[^.\n]{3,60}before)\b",
    re.I,
)
RE_FALLBACK = re.compile(
    r"\b(?:either\s+[^.\n]{5,90}\s+or\s+(?:from\s+)?[^.\n]{5,90}|alternatively|fallback|unless\s+[^.\n]{5,90})\b",
    re.I,
)
RE_EXCLUSION = re.compile(
    r"\b(?:ignore|exclude|reject|must not be used|never changes rules|non[- ]authoritative|non[- ]final|draft|preliminary|corrupt|provisional|revoked|cancelled|banned|no\s+[a-z]{3,20}\s+and\s+no\s+[a-z]{3,20})\b",
    re.I,
)
RE_EXCLUSION_TOKENS = re.compile(
    r"\b(draft|preliminary|corrupt|provisional|revoked|cancelled|non-final|non-authoritative|superseded|invalid|unauthorized)\b",
    re.I,
)
RE_SUPERSEDE = re.compile(
    r"\b(?:supersed(?:e|es|ed|ing)|overrid(?:e|es|den|ing)|replac(?:e|es|ed|ing)|precedence|newer version|version\s+v?\d)\b",
    re.I,
)
RE_THRESHOLD_DAYS = re.compile(
    r"(?:(?:exceed(?:s|ed)?|over|more than|greater than|>|>=|max(?:imum)?(?:\s+allowed)?\s+age(?:\s+of)?|threshold[^.\n]{0,40}?:)\s*)(\d{1,4})\s*(days?|hours?|minutes?)",
    re.I,
)
RE_VERSION_TAG = re.compile(r"\b(?:v|version\s*)\d+(?:\.\d+)*\b", re.I)
RE_HALT_ON_CONFLICT = re.compile(
    r"\b(?:contradict(?:ory|ion)?|conflict(?:ing)?|inconsisten(?:t|cy)|mismatch)\b[^.\n]{0,100}\b(?:halt|alert|block|stop|reject|fail)\b",
    re.I,
)


def run_m2(
    segments: List[SourceSegment],
    anchors: List[EntityAnchor],
    facts: List[ActionFact],
) -> Tuple[List[EligibilityRule], List[UpstreamGap]]:
    """Extract eligibility preconditions, exclusions, override order, conflicts, and honest upstream gaps."""
    rules: List[EligibilityRule] = []
    gaps: List[UpstreamGap] = []
    seen = set()

    def add_rule(
        kind: str,
        summary: str,
        preconditions: List[str],
        excluded_values: List[str],
        dependency_order: List[str],
        resolution_status: str,
        line: int,
        quote: str,
        sec: str,
    ):
        key = (kind, line, summary[:60])
        if key in seen:
            return
        seen.add(key)
        rules.append(
            EligibilityRule(
                rule_id=f"ELIG-{len(rules)+1:03d}",
                rule_kind=kind, summary=summary, preconditions=preconditions,
                excluded_values=excluded_values, dependency_order=dependency_order,
                resolution_status=resolution_status, line=line, quote=quote[:220], section_kind=sec,
            )
        )

    has_eligibility_filter = False
    has_supersession = False
    supersession_lines: List[int] = []
    threshold_observations = defaultdict(list)  # unit -> [(value, line, section, quote)]
    version_mentions = set()

    for seg in segments:
        line = seg.text
        ln = seg.line_start
        sec = seg.section_kind

        for vm in RE_VERSION_TAG.findall(line):
            version_mentions.add(vm.lower())

        for tm in RE_THRESHOLD_DAYS.finditer(line):
            val, unit = int(tm.group(1)), tm.group(2).lower().rstrip("s")
            threshold_observations[unit].append((val, ln, sec, line[:160]))

        # Only build normative rules from NORMATIVE_CONTEXT or ARTIFACT_SECTION (never casual transcript chatter!)
        if sec not in ("NORMATIVE_CONTEXT", "ARTIFACT_SECTION"):
            continue

        if RE_PRECONDITION.search(line):
            has_eligibility_filter = True
            add_rule(
                "PRECONDITION_GATE",
                "Precondition / gating requirement detected in source",
                preconditions=[line[:180]],
                excluded_values=[],
                dependency_order=["PRECONDITION_GATE", "DOWNSTREAM_DECISION"],
                resolution_status="DETERMINISTIC",
                line=ln, quote=line, sec=sec,
            )

        if RE_FALLBACK.search(line):
            add_rule(
                "FALLBACK_PATH",
                "Alternative / fallback satisfaction path detected",
                preconditions=[line[:180]],
                excluded_values=[],
                dependency_order=["PRIMARY_OR_FALLBACK_GATE", "DOWNSTREAM_DECISION"],
                resolution_status="DETERMINISTIC",
                line=ln, quote=line, sec=sec,
            )

        excl_hits = sorted({m.group(1).lower() for m in RE_EXCLUSION_TOKENS.finditer(line)})
        if excl_hits or RE_EXCLUSION.search(line):
            has_eligibility_filter = True
            add_rule(
                "STATUS_EXCLUSION",
                f"Exclusion / invalidity constraint ({', '.join(excl_hits) if excl_hits else 'prohibition'})",
                preconditions=[],
                excluded_values=excl_hits,
                dependency_order=["ELIGIBILITY_FILTER", "CANDIDATE_SELECTION"],
                resolution_status="DETERMINISTIC",
                line=ln, quote=line, sec=sec,
            )

        if RE_HALT_ON_CONFLICT.search(line):
            add_rule(
                "HARD_PROHIBITION",
                "Conflict / contradiction halts execution",
                preconditions=[line[:180]],
                excluded_values=["contradictory_input"],
                dependency_order=["PRECONDITION_GATE", "CONFLICT_CHECK", "DECISION_OUTPUT"],
                resolution_status="DETERMINISTIC",
                line=ln, quote=line, sec=sec,
            )

        if RE_SUPERSEDE.search(line):
            has_supersession = True
            supersession_lines.append(ln)
            add_rule(
                "SUPERSESSION_ORDER",
                "Supersession / override relation detected; must verify eligibility BEFORE applying supersession",
                preconditions=["Candidate record must pass source/status/completeness eligibility before superseding prior records"],
                excluded_values=excl_hits,
                dependency_order=["ELIGIBILITY_FILTER", "SUPERSEDE_EVALUATION", "FINAL_SELECTION"],
                resolution_status="DETERMINISTIC" if has_eligibility_filter else "UPSTREAM_UNSPECIFIED",
                line=ln, quote=line, sec=sec,
            )

    # Check multi-threshold / multi-version ambiguity across the document
    for unit, obs in threshold_observations.items():
        distinct_vals = sorted({v for v, _, _, _ in obs})
        if len(distinct_vals) >= 2:
            sample_lines = sorted({l for _, l, _, _ in obs})[:8]
            add_rule(
                "PRECEDENCE_CONFLICT",
                f"Multiple distinct numeric {unit} thresholds observed ({distinct_vals}) across lines {sample_lines}; do NOT unify globally without explicit version/scope precedence",
                preconditions=[f"Observed {unit} values: {distinct_vals}", f"Versions mentioned: {sorted(version_mentions)[:6]}"],
                excluded_values=[],
                dependency_order=["RESOLVE_GOVERNING_VERSION_AND_SCOPE", "APPLY_THRESHOLD"],
                resolution_status="AMBIGUOUS_REQUIRES_PRECEDENCE",
                line=sample_lines[0],
                quote=f"Distinct {unit} thresholds {distinct_vals} across lines {sample_lines}",
                sec="DOCUMENT_GLOBAL",
            )

    # Honest Upstream Gap Analysis (never hallucinate exclusivity or verbatim obligations from source alone!)
    # Gap 1: Provider facts with exclusivity == UNSPECIFIED
    unspec_providers = [f for f in facts if f.role_slot == "provider" and f.exclusivity == "UNSPECIFIED"]
    if unspec_providers:
        gaps.append(
            UpstreamGap(
                gap_id=f"GAP-{len(gaps)+1:03d}",
                category="PROVIDER_EXCLUSIVITY_UNSPECIFIED",
                description=f"Source states receiving material from {sorted({f.target_entity for f in unspec_providers})} without an explicit 'only/exclusively' clause.",
                why_unrecoverable_upstream="Cannot logically infer 'ONLY this role is eligible' from 'receive X from role' alone; requires explicit exclusivity rule in source or downstream public contract.",
                evidence_lines=[f.line for f in unspec_providers],
            )
        )

    # Gap 2: Supersession not explicitly governed in source alone
    if not has_supersession:
        gaps.append(
            UpstreamGap(
                gap_id=f"GAP-{len(gaps)+1:03d}",
                category="SUPERSESSION_NOT_IN_SOURCE",
                description="No explicit supersession/replacement rule found in normative source sections.",
                why_unrecoverable_upstream="If downstream task uses superseding updates, the eligibility-before-supersession contract must come from the downstream public specification.",
                evidence_lines=[],
            )
        )

    # Gap 3: Example-only phrases / instances that MUST NOT be auto-promoted to mandatory constraints upstream
    example_phrases = [a for a in anchors if a.category == "EXAMPLE_PHRASE" and a.binding_level == "EXAMPLE_ONLY"]
    if example_phrases:
        gaps.append(
            UpstreamGap(
                gap_id=f"GAP-{len(gaps)+1:03d}",
                category="EXAMPLE_VS_VERBATIM_UNSPECIFIED",
                description=f"Found {len(example_phrases)} exemplar phrase(s) introduced by 'such as'/'for example'.",
                why_unrecoverable_upstream="Source presents these as examples, not verbatim mandates; downstream public contract must decide whether exact verbatim match is required.",
                evidence_lines=[a.line for a in example_phrases],
            )
        )

    example_instances = [a for a in anchors if a.category == "EXAMPLE_INSTANCE" and a.binding_level == "EXAMPLE_ONLY"]
    if example_instances:
        gaps.append(
            UpstreamGap(
                gap_id=f"GAP-{len(gaps)+1:03d}",
                category="EXAMPLE_PERSON_NAMES_NONBINDING",
                description=f"Detected {len(example_instances)} transcript/narrative example person name(s): {[a.text for a in example_instances[:6]]}.",
                why_unrecoverable_upstream="Person names in dialogue headers/intros are illustrative instances, NOT authorization constraints; only normative roles should govern gating.",
                evidence_lines=[a.line for a in example_instances[:6]],
            )
        )

    # Gap 4: Item titles without explicit exact-vs-keyword matching rule in source
    item_titles = [a for a in anchors if a.category == "ITEM_TITLE"]
    if item_titles:
        gaps.append(
            UpstreamGap(
                gap_id=f"GAP-{len(gaps)+1:03d}",
                category="TITLE_MATCH_STRICTNESS_UNSPECIFIED",
                description=f"Found {len(item_titles)} standalone item title(s) in user questions.",
                why_unrecoverable_upstream="Source does not specify which titles require exact verbatim match vs keyword match; preserve verbatim titles and defer strictness to downstream public contract.",
                evidence_lines=[a.line for a in item_titles[:6]],
            )
        )

    return rules, gaps
