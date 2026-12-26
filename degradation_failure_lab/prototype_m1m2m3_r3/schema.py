"""R3 Arm-Blind Schemas for Scoped Evidence Graph, Typed Precedence Graph & Joint Consistency.

Hard invariants:
  - NO arm name, NO config label, NO task ID fields inside R3BundleIR.
  - Every claim carries explicit scope, artifact boundary, artifact_kind, local_version,
    version_source, line, header_line, and provenance.
  - Precedence edges are strictly typed (POLICY_OVERRIDE | RECORD_SUPERSESSION | PRECONDITION_ORDER | ERROR_CODE_PRIORITY)
    and explicitly tagged AUTO_EXTRACTED vs CONTRACT_EXTRACTED vs MANUAL_FIXTURE.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from hashlib import sha256
import json
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class ScopedClaim:
    uid: str
    claim_kind: str  # THRESHOLD | ROLE_ACTION | STATUS_POLICY | OVERRIDE_POLICY | GATE_POLICY | PHRASE_ANCHOR | ITEM_TITLE | EXAMPLE_INSTANCE
    scope_id: str  # GLOBAL | Q1 | Q4 | Q7 | Q8 | Q9 | SCENARIO_*
    artifact_id: str  # SYSTEM_CONTEXT | A1 | 2 | 3 | 4 | ...
    artifact_kind: str  # NORMATIVE_POLICY | DATA_REPORT | HOTFIX_PATCH | TRANSCRIPT | USER_QUESTION | NOISE_OTHER
    target_object: str  # normalized object name, e.g. 'main wall', 'travel permit', 'generic_record'
    action_or_op: str  # GT | GTE | RECEIVE_FROM | ISSUE | PROVIDE_TO | INITIATE | STATUS | GATE | FALLBACK | PHRASE | TITLE | INSTANCE
    role_slot: str  # provider | recipient | initiator | none
    value: str  # stringified numeric threshold, role name, status name, phrase text, etc.
    unit: str  # day | hour | minute | none
    polarity: str  # REQUIRED | ALLOWED | FORBIDDEN | EXCLUDED | EXAMPLE_ONLY | UNSPECIFIED
    exclusivity: str  # EXPLICIT_ONLY | UNSPECIFIED
    local_version: Optional[str]  # strictly local to artifact (or EXPLICIT_REF), NEVER leaked across artifacts
    version_source: str  # ARTIFACT_HEADER | RULE_LINE | EXPLICIT_REF | NONE
    line: int
    header_line: int
    quote: str
    header_text: str = ""
    speaker_role: Optional[str] = None
    active: bool = True  # False if withdrawn/deprecated/inactive
    provenance: str = "UPSTREAM_SOURCE"  # UPSTREAM_SOURCE | DOWNSTREAM_PUBLIC_CONTRACT


@dataclass(frozen=True)
class PrecedenceEdge:
    edge_id: str
    edge_kind: str  # POLICY_OVERRIDE | RECORD_SUPERSESSION | PRECONDITION_ORDER | ERROR_CODE_PRIORITY
    scope_id: str
    winner_ref: str  # claim uid OR version tag (e.g. 'v4.2') OR artifact ref (e.g. 'Artifact A1')
    loser_ref: str
    evidence_quote: str
    evidence_line: int
    edge_source: str  # AUTO_EXTRACTED | CONTRACT_EXTRACTED | MANUAL_FIXTURE
    eligible: bool = True


@dataclass(frozen=True)
class JointCouplingEdge:
    coupling_id: str
    scope_id: str
    target_keys: List[str]  # e.g. ['approval_limit:day', 'escalation_window:day'] or ['field_a', 'field_b']
    shared_attribute: str  # e.g. 'local_version'
    evidence_quote: str
    evidence_line: int
    edge_source: str  # AUTO_EXTRACTED | MANUAL_FIXTURE


@dataclass(frozen=True)
class UpstreamGap:
    gap_id: str
    category: str
    scope_id: str
    description: str
    evidence_lines: List[int] = field(default_factory=list)


@dataclass
class R3BundleIR:
    """Anonymized, content-addressed R3 IR. Contains ZERO arm/config/task_id labels."""
    schema_version: str = "r3.0"
    consumable: bool = True
    non_consumable_reason: Optional[str] = None
    source_sha256: Optional[str] = None
    claims: List[ScopedClaim] = field(default_factory=list)
    precedence_edges: List[PrecedenceEdge] = field(default_factory=list)
    joint_couplings: List[JointCouplingEdge] = field(default_factory=list)
    upstream_gaps: List[UpstreamGap] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def canonical_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    def content_sha256(self) -> str:
        return sha256(self.canonical_json().encode("utf-8")).hexdigest()

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "R3BundleIR":
        return cls(
            schema_version=data.get("schema_version", "r3.0"),
            consumable=bool(data.get("consumable", True)),
            non_consumable_reason=data.get("non_consumable_reason"),
            source_sha256=data.get("source_sha256"),
            claims=[ScopedClaim(**x) for x in data.get("claims", [])],
            precedence_edges=[PrecedenceEdge(**x) for x in data.get("precedence_edges", [])],
            joint_couplings=[JointCouplingEdge(**x) for x in data.get("joint_couplings", [])],
            upstream_gaps=[UpstreamGap(**x) for x in data.get("upstream_gaps", [])],
        )
