"""R2 Auditable, Arm-Blind Intermediate Representation (IR) Schemas.

Design invariant:
  - NO arm name, NO config name, NO task ID fields inside RuleBundleIR or ParsedSkillArtifact.
  - Every rule explicitly carries object/scope, polarity, evidence line, quote, and provenance.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from hashlib import sha256
import json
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
    action_kind: str  # RECEIVE_FROM | PROVIDE_TO | INITIATE | ISSUE
    role_slot: str  # provider | recipient | initiator
    actor: str
    object_text: str
    object_norm: str
    target_entity: str
    direction: str  # INBOUND | OUTBOUND | INTERNAL
    polarity: str  # REQUIRED | ALLOWED | FORBIDDEN | UNSPECIFIED
    exclusivity: str  # EXPLICIT_ONLY | UNSPECIFIED
    line: int
    quote: str
    section_kind: str
    provenance: str = "UPSTREAM_SOURCE"


@dataclass
class StatusRule:
    rule_id: str
    status_value: str  # draft | preliminary | corrupt | provisional | revoked | ...
    polarity: str  # EXCLUDED | ALLOWED
    scope_object: str  # normalized object or "generic_record"
    line: int
    quote: str
    section_kind: str
    provenance: str = "UPSTREAM_SOURCE"


@dataclass
class ThresholdRule:
    rule_id: str
    object_norm: str  # e.g. "invoice", "support ticket", "main wall"
    operator: str  # GT | GTE | MAX
    value: float
    unit: str  # day | hour | minute
    version_tag: Optional[str]
    line: int
    quote: str
    section_kind: str
    provenance: str = "UPSTREAM_SOURCE"


@dataclass
class OverrideRule:
    rule_id: str
    policy_kind: str  # ELIGIBILITY_BEFORE_SUPERSEDE | EXPLICIT_PRECEDENCE | UNSPECIFIED
    precondition_required: bool
    summary: str
    line: int
    quote: str
    section_kind: str
    provenance: str = "UPSTREAM_SOURCE"


@dataclass
class GateRule:
    rule_id: str
    rule_kind: str  # PRECONDITION_GATE | FALLBACK_PATH | HARD_PROHIBITION
    summary: str
    fallback_artifact_types: List[str] = field(default_factory=list)
    line: int = 0
    quote: str = ""
    section_kind: str = "NORMATIVE_CONTEXT"
    provenance: str = "UPSTREAM_SOURCE"


@dataclass
class ConflictRecord:
    conflict_id: str
    conflict_kind: str  # COMPETING_EXCLUSIVE_ISSUERS | STATUS_POLICY_CONFLICT | THRESHOLD_CONFLICT
    target_key: str
    competing_values: List[str]
    evidence_lines: List[int]
    resolution_status: str = "CONFLICT"
    summary: str = ""


@dataclass
class UpstreamGap:
    gap_id: str
    category: str
    description: str
    why_unrecoverable_upstream: str
    evidence_lines: List[int] = field(default_factory=list)


@dataclass
class ChineseEnglishTermGap:
    zh_term: str
    skill_occurrences: int
    skill_ids: List[str]
    adjacent_en_verified: bool
    status: str  # VERIFIED_COOCCURRENCE | UNVERIFIED_TRANSLATION_NEEDS_REVIEW


@dataclass
class RuleBundleIR:
    """Anonymized, content-addressed IR. Contains NO arm/config/task_id labels."""
    schema_version: str = "r2.0"
    consumable: bool = True
    non_consumable_reason: Optional[str] = None
    source_sha256: Optional[str] = None
    anchors: List[EntityAnchor] = field(default_factory=list)
    action_facts: List[ActionFact] = field(default_factory=list)
    status_rules: List[StatusRule] = field(default_factory=list)
    threshold_rules: List[ThresholdRule] = field(default_factory=list)
    override_rules: List[OverrideRule] = field(default_factory=list)
    gate_rules: List[GateRule] = field(default_factory=list)
    conflicts: List[ConflictRecord] = field(default_factory=list)
    upstream_gaps: List[UpstreamGap] = field(default_factory=list)
    missing_verbatim_in_skills: List[Dict[str, Any]] = field(default_factory=list)
    zh_en_term_gaps: List[ChineseEnglishTermGap] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def canonical_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    def content_sha256(self) -> str:
        return sha256(self.canonical_json().encode("utf-8")).hexdigest()

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RuleBundleIR":
        return cls(
            schema_version=data.get("schema_version", "r2.0"),
            consumable=bool(data.get("consumable", True)),
            non_consumable_reason=data.get("non_consumable_reason"),
            source_sha256=data.get("source_sha256"),
            anchors=[EntityAnchor(**x) for x in data.get("anchors", [])],
            action_facts=[ActionFact(**x) for x in data.get("action_facts", [])],
            status_rules=[StatusRule(**x) for x in data.get("status_rules", [])],
            threshold_rules=[ThresholdRule(**x) for x in data.get("threshold_rules", [])],
            override_rules=[OverrideRule(**x) for x in data.get("override_rules", [])],
            gate_rules=[GateRule(**x) for x in data.get("gate_rules", [])],
            conflicts=[ConflictRecord(**x) for x in data.get("conflicts", [])],
            upstream_gaps=[UpstreamGap(**x) for x in data.get("upstream_gaps", [])],
            missing_verbatim_in_skills=list(data.get("missing_verbatim_in_skills", [])),
            zh_en_term_gaps=[ChineseEnglishTermGap(**x) for x in data.get("zh_en_term_gaps", [])],
        )
