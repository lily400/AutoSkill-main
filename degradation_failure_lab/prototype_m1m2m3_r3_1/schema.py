"""R3.1 Arm-Blind Schemas for Real-Document Typed Claims, Conditional/Polarized Edges & Joint Coupling."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from hashlib import sha256
import json
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class ScopedClaim:
    uid: str
    claim_kind: str  # THRESHOLD | PERCENT_CAP | DATA_FIELD | EVENT_ENTRY | DECISION_RECORD | ROLE_ACTION | STATUS_POLICY | PHRASE_ANCHOR | ITEM_TITLE | EXAMPLE_INSTANCE
    scope_id: str  # GLOBAL | Q1 | Q2 | ...
    artifact_id: str  # SYSTEM_CONTEXT | artifact-1 | ...
    artifact_kind: str  # NORMATIVE_POLICY | DATA_PACKET | EVENT_LOG | DECISION_PACKAGE | HOTFIX_PATCH | DATA_REPORT | TRANSCRIPT | USER_QUESTION | NOISE_OTHER
    target_object: str  # normalized entity/field/metric key
    action_or_op: str  # GT | MAX_PCT | KV | LOG_STATUS | PACKAGE | RECEIVE_FROM | ISSUE | PROVIDE_TO | INITIATE | STATUS | PHRASE | TITLE | INSTANCE
    role_slot: str  # provider | recipient | initiator | none
    value: str
    unit: str  # day | hour | minute | percent | status | none
    polarity: str  # REQUIRED | ALLOWED | FORBIDDEN | EXCLUDED | EXAMPLE_ONLY | UNSPECIFIED
    exclusivity: str  # EXPLICIT_ONLY | UNSPECIFIED
    local_version: Optional[str]
    version_source: str  # ARTIFACT_HEADER | RULE_LINE | EXPLICIT_REF | NONE
    event_scope: Optional[str]  # e.g. timestamp or normalized event/attempt key (keeps same-attempt replacement isolated!)
    line: int
    header_line: int
    quote: str
    active: bool = True
    provenance: str = "UPSTREAM_SOURCE"


@dataclass(frozen=True)
class PrecedenceEdge:
    edge_id: str
    edge_kind: str  # POLICY_OVERRIDE | DATA_UPDATE | LOG_STATUS_UPDATE | RECORD_SUPERSESSION
    scope_id: str
    target_object: str  # explicit object/rule family scope (or 'any' for doc-level version edges)
    winner_ref: str
    loser_ref: str
    polarity: str  # AFFIRMATIVE | DENIED
    condition: Optional[str]  # None if unconditional, else normalized condition text
    event_scope: Optional[str]  # optional event/attempt scope binding
    evidence_quote: str
    evidence_line: int
    edge_source: str  # AUTO_EXTRACTED | CONTRACT_EXTRACTED | MANUAL_FIXTURE
    eligible: bool = True


@dataclass(frozen=True)
class JointCouplingEdge:
    coupling_id: str
    scope_id: str
    target_keys: List[str]
    shared_attribute: str  # 'local_version'
    evidence_quote: str
    evidence_line: int
    edge_source: str  # AUTO_EXTRACTED | MANUAL_FIXTURE


@dataclass
class R31BundleIR:
    """Anonymized, content-addressed R3.1 IR. ZERO arm/config/task_id fields."""
    schema_version: str = "r3.1"
    consumable: bool = True
    non_consumable_reason: Optional[str] = None
    source_sha256: Optional[str] = None
    claims: List[ScopedClaim] = field(default_factory=list)
    precedence_edges: List[PrecedenceEdge] = field(default_factory=list)
    joint_couplings: List[JointCouplingEdge] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def canonical_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    def content_sha256(self) -> str:
        return sha256(self.canonical_json().encode("utf-8")).hexdigest()
