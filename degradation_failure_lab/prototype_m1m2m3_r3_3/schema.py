"""R3.3 Three-Layer Schemas: Source Facts, Public Task Constraints, Runtime Inputs & 6-Stage Funnel."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from hashlib import sha256
import json
from typing import Any, Dict, List, Optional


def sha256_text(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class EvidenceIndexEntry:
    """External verifiable evidence anchor tying a claim/edge to exact source span & digest."""
    record_id: str
    record_kind: str  # CLAIM | EDGE | COUPLING | PUBLIC_CONSTRAINT
    doc_sha256: str
    scope_id: str
    line: int
    span_start: int
    span_end: int
    quote_sha256: str
    quote: str


@dataclass(frozen=True)
class ScopedClaim:
    uid: str
    claim_kind: str
    scope_id: str
    artifact_id: str
    artifact_kind: str
    target_object: str
    action_or_op: str
    role_slot: str
    value: str
    unit: str
    polarity: str
    exclusivity: str
    local_version: Optional[str]
    version_source: str
    event_scope: Optional[str]
    event_identity: Optional[str]
    line: int
    header_line: int
    quote: str
    quote_sha256: str = ""
    span_start: int = -1
    span_end: int = -1
    active: bool = True
    provenance: str = "UPSTREAM_SOURCE"


@dataclass(frozen=True)
class PublicConstraintItem:
    """Public task-level constraint kept strictly separate from upstream source facts."""
    constraint_id: str
    constraint_kind: str  # PROVIDER_EXCLUSIVITY | STATUS_POLICY | OVERRIDE_POLICY | GATING | VERBATIM_LITERAL | TITLE_MATCH
    target_object: str  # concrete object or 'any_package'
    value: str
    polarity: str  # REQUIRED | EXCLUDED | ALLOWED
    line: int
    quote: str
    quote_sha256: str
    provenance: str = "PUBLIC_CONTRACT"


@dataclass(frozen=True)
class PublicContractSpec:
    """Structured public task contract parsed independently from upstream Skill compilation."""
    contract_sha256: Optional[str] = None
    provider_exclusivity_required: bool = False
    excluded_statuses: tuple[str, ...] = ()
    allowed_statuses: tuple[str, ...] = ()
    override_policy: str = "NONE"  # NONE | ELIGIBILITY_BEFORE_SUPERSEDE | UNSPECIFIED
    gating_required: bool = False
    fallback_artifact_types: tuple[str, ...] = ()
    greeting_required_verbatim: bool = False
    exact_title_slot: Optional[str] = None
    keyword_title_slot: Optional[str] = None
    constraints: tuple[PublicConstraintItem, ...] = ()


@dataclass(frozen=True)
class RelationCandidate:
    """Unified relation candidate emitted BEFORE shared strict verification."""
    candidate_id: str
    edge_kind: str
    scope_id: str
    target_object: str
    winner_ref: str
    loser_ref: str
    polarity: str  # AFFIRMATIVE | DENIED
    condition: Optional[str]
    condition_mode: str = "NONE"  # NONE | IF | UNLESS
    event_scope: Optional[str] = None
    event_identity: Optional[str] = None
    evidence_quote: str = ""
    evidence_line: int = 0
    extractor_source: str = "EXTRACTOR_B_R33"
    uncertainty: str = "NONE"
    eligible: bool = True
    winner_value_hint: Optional[str] = None
    loser_value_hint: Optional[str] = None
    enclosing_artifact_id: Optional[str] = None
    enclosing_version: Optional[str] = None


@dataclass(frozen=True)
class CandidateFunnelRecord:
    """Explicit 6-stage candidate audit funnel: mention -> quote -> direction -> binding -> condition -> disposition."""
    candidate_id: str
    extractor_source: str
    edge_kind: str
    scope_id: str
    mentioned: bool
    quote_grounded: bool
    direction_confirmed: bool
    endpoints_bound: bool
    condition_valid: bool
    disposition: str  # EXECUTABLE_EDGE | PLACEHOLDER_CAPABILITY | DENIED_RELATION | UNBOUND_MENTION | REJECTED
    reason: str
    span_start: int = -1
    span_end: int = -1
    evidence_line: int = 0


@dataclass(frozen=True)
class PrecedenceEdge:
    edge_id: str
    edge_kind: str
    scope_id: str
    target_object: str
    winner_ref: str
    loser_ref: str
    polarity: str  # AFFIRMATIVE | DENIED
    condition: Optional[str]
    condition_mode: str  # NONE | IF | UNLESS
    event_scope: Optional[str]
    event_identity: Optional[str]
    evidence_quote: str
    quote_sha256: str
    evidence_line: int
    span_start: int
    span_end: int
    edge_source: str
    uncertainty: str = "NONE"
    binding_kind: str = "DUAL_BOUND"  # DUAL_BOUND | PLACEHOLDER_CAPABILITY | DENIED_ONLY
    eligible: bool = True


@dataclass(frozen=True)
class JointCouplingEdge:
    coupling_id: str
    scope_id: str
    target_keys: List[str]
    shared_attribute: str
    evidence_quote: str
    quote_sha256: str
    evidence_line: int
    edge_source: str


@dataclass
class R33BundleIR:
    """Anonymized, content-addressed R3.3 IR with strict separation of executable edges, denied relations & mentions."""
    schema_version: str = "r3.3"
    consumable: bool = True
    non_consumable_reason: Optional[str] = None
    source_sha256: Optional[str] = None
    claims: List[ScopedClaim] = field(default_factory=list)
    precedence_edges: List[PrecedenceEdge] = field(default_factory=list)
    denied_relations: List[PrecedenceEdge] = field(default_factory=list)
    joint_couplings: List[JointCouplingEdge] = field(default_factory=list)
    funnel_log: List[CandidateFunnelRecord] = field(default_factory=list)
    evidence_index: Dict[str, EvidenceIndexEntry] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def canonical_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    def content_sha256(self) -> str:
        return sha256(self.canonical_json().encode("utf-8")).hexdigest()
