"""Auditable intermediate representation (IR) schemas for M1 (Anchors/Actions) and M2 (Eligibility/Override)."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class SourceSegment:
    line_start: int
    line_end: int
    section_kind: str  # NORMATIVE_CONTEXT | USER_QUESTIONS | CONVERSATION_TRANSCRIPT | ARTIFACT_SECTION
    heading: str
    speaker_role: Optional[str] = None
    speaker_instance: Optional[str] = None
    text: str = ""


@dataclass
class EntityAnchor:
    anchor_id: str
    text: str
    category: str  # ROLE | EXAMPLE_INSTANCE | EXAMPLE_PHRASE | LITERAL_PHRASE | ITEM_TITLE | SUBSTITUTION_TERM
    binding_level: str  # NORMATIVE | EXAMPLE_ONLY | UNSPECIFIED
    line: int
    quote: str
    section_kind: str
    notes: str = ""


@dataclass
class ActionFact:
    fact_id: str
    action_kind: str  # RECEIVE_FROM | PROVIDE_TO | INITIATE | ISSUE | PROHIBIT | REQUIRE | SWAP
    role_slot: str  # provider | recipient | initiator | actor | target | none
    actor: str
    object_text: str
    target_entity: Optional[str]
    direction: str  # INBOUND | OUTBOUND | INTERNAL
    modality: str  # REQUIRED | FORBIDDEN | PERMITTED | EXAMPLE | UNSPECIFIED
    exclusivity: str  # EXPLICIT_ONLY | UNSPECIFIED
    line: int
    quote: str
    section_kind: str
    scope: Optional[str] = None
    provenance: str = "UPSTREAM_SOURCE"


@dataclass
class ChineseEnglishTermGap:
    zh_term: str
    skill_occurrences: int
    skill_ids: List[str]
    adjacent_en_verified: bool
    status: str  # VERIFIED_COOCCURRENCE | UNVERIFIED_TRANSLATION_NEEDS_REVIEW


@dataclass
class EligibilityRule:
    rule_id: str
    rule_kind: str  # PRECONDITION_GATE | FALLBACK_PATH | STATUS_EXCLUSION | SUPERSESSION_ORDER | PRECEDENCE_CONFLICT | HARD_PROHIBITION
    summary: str
    preconditions: List[str]
    excluded_values: List[str]
    dependency_order: List[str]  # e.g. ["ELIGIBILITY_FILTER", "SUPERSEDE_EVALUATION"]
    resolution_status: str  # DETERMINISTIC | AMBIGUOUS_REQUIRES_PRECEDENCE | UPSTREAM_UNSPECIFIED
    line: int
    quote: str
    section_kind: str
    provenance: str = "UPSTREAM_SOURCE"


@dataclass
class UpstreamGap:
    gap_id: str
    category: str
    description: str
    why_unrecoverable_upstream: str
    evidence_lines: List[int] = field(default_factory=list)


@dataclass
class UpstreamIR:
    source_label: str
    source_sha256: str
    segments_count: int
    anchors: List[EntityAnchor] = field(default_factory=list)
    action_facts: List[ActionFact] = field(default_factory=list)
    eligibility_rules: List[EligibilityRule] = field(default_factory=list)
    upstream_gaps: List[UpstreamGap] = field(default_factory=list)
    missing_verbatim_in_skills: List[Dict[str, Any]] = field(default_factory=list)
    zh_en_term_gaps: List[ChineseEnglishTermGap] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
