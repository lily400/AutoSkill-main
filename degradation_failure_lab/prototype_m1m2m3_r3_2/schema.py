"""R3.2 Arm-Blind Schemas for Scoped Claims, Structured Event Identity, Candidate Relations & Verification."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from hashlib import sha256
import json
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class ScopedClaim:
    uid: str
    claim_kind: str  # THRESHOLD | PERCENT_CAP | DATA_FIELD | TABLE_VALUE | EVENT_ENTRY | DECISION_RECORD | POLICY_RULE | ROLE_ACTION | STATUS_POLICY | PHRASE_ANCHOR | ITEM_TITLE | EXAMPLE_INSTANCE
    scope_id: str  # GLOBAL | Q1 | Q2 | ...
    artifact_id: str  # SYSTEM_CONTEXT | artifact-1 | ...
    artifact_kind: str  # NORMATIVE_POLICY | DATA_PACKET | EVENT_LOG | DECISION_PACKAGE | HOTFIX_PATCH | DATA_REPORT | TRANSCRIPT | USER_QUESTION | NOISE_OTHER
    target_object: str  # normalized entity/field/metric key
    action_or_op: str  # GT | MAX_PCT | KV | TABLE_KV | LOG_STATUS | PACKAGE | RULE | RECEIVE_FROM | ISSUE | PROVIDE_TO | INITIATE | STATUS | PHRASE | TITLE | INSTANCE
    role_slot: str  # provider | recipient | initiator | none
    value: str
    unit: str  # day | hour | minute | percent | meter | timestamp | status | none
    polarity: str  # REQUIRED | ALLOWED | FORBIDDEN | EXCLUDED | EXCEPTION | EXAMPLE_ONLY | UNSPECIFIED
    exclusivity: str  # EXPLICIT_ONLY | UNSPECIFIED
    local_version: Optional[str]
    version_source: str  # ARTIFACT_HEADER | RULE_LINE | EXPLICIT_REF | NONE
    event_scope: Optional[str]  # local attempt/timestamp token (e.g. 'attempt 2' or '2025-07-12 09:11')
    event_identity: Optional[str]  # canonical structured identity (e.g. 'athlete=...|attempt=...|context=...')
    line: int
    header_line: int
    quote: str
    active: bool = True
    provenance: str = "UPSTREAM_SOURCE"


@dataclass(frozen=True)
class RelationCandidate:
    """Unified relation candidate emitted by Extractor A, B, or C BEFORE shared verification."""
    candidate_id: str
    edge_kind: str  # POLICY_OVERRIDE | DATA_UPDATE | LOG_STATUS_UPDATE | RECORD_SUPERSESSION | TABLE_OVERRIDE | POLICY_EXCEPTION_OVERRIDE | DRAFT_INVALIDATION
    scope_id: str
    target_object: str
    winner_ref: str
    loser_ref: str
    polarity: str  # AFFIRMATIVE | DENIED
    condition: Optional[str]
    event_scope: Optional[str]
    event_identity: Optional[str]
    evidence_quote: str
    evidence_line: int
    extractor_source: str  # EXTRACTOR_A_R31 | EXTRACTOR_B_GENERAL | EXTRACTOR_C_GEMINI_ASSISTED | MANUAL_FIXTURE
    uncertainty: str = "NONE"  # NONE | PARTIAL_SCOPE | MISSING_FIELDS | INSUFFICIENT_EVENT_IDENTITY | AMBIGUOUS_REFERENCE
    eligible: bool = True
    winner_value_hint: Optional[str] = None
    loser_value_hint: Optional[str] = None


@dataclass(frozen=True)
class VerificationRecord:
    candidate_id: str
    accepted: bool
    reason: str  # OK | EMPTY_EVIDENCE | UNGROUNDED_EVIDENCE | NEGATION_MISMATCH | NO_RELATION_CUE | DIRECTION_REVERSED | SCOPE_MISMATCH | TARGET_OBJECT_MISMATCH | EVENT_IDENTITY_MISMATCH | INSUFFICIENT_EVENT_IDENTITY | SELF_LOOP | MISSING_CONDITION_FROM_EVIDENCE | UNGROUNDED_CONDITION | TEMPORAL_ORDER_VIOLATION | FATAL_UNCERTAINTY
    checks_passed: List[str]
    checks_failed: List[str]
    extractor_source: str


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
    event_scope: Optional[str]
    event_identity: Optional[str]
    evidence_quote: str
    evidence_line: int
    edge_source: str  # EXTRACTOR_A_R31 | EXTRACTOR_B_GENERAL | EXTRACTOR_C_GEMINI_ASSISTED | MANUAL_FIXTURE
    uncertainty: str = "NONE"
    eligible: bool = True


@dataclass(frozen=True)
class JointCouplingEdge:
    coupling_id: str
    scope_id: str
    target_keys: List[str]
    shared_attribute: str  # 'local_version'
    evidence_quote: str
    evidence_line: int
    edge_source: str


@dataclass
class R32BundleIR:
    """Anonymized, content-addressed R3.2 IR. ZERO arm/config/task_id fields."""
    schema_version: str = "r3.2"
    consumable: bool = True
    non_consumable_reason: Optional[str] = None
    source_sha256: Optional[str] = None
    claims: List[ScopedClaim] = field(default_factory=list)
    precedence_edges: List[PrecedenceEdge] = field(default_factory=list)
    joint_couplings: List[JointCouplingEdge] = field(default_factory=list)
    verification_log: List[VerificationRecord] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def canonical_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    def content_sha256(self) -> str:
        return sha256(self.canonical_json().encode("utf-8")).hexdigest()
