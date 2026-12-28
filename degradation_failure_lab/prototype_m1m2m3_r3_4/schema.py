"""R3.4 Unified Structured IR Schema (Format Version r3.4-v1).

Strictly source-grounded, task-agnostic data structures for:
  - Pluggable document extraction (rule-based now, LLM-ready via BaseExtractor)
  - Deterministic dual-readable Markdown compilation (zero hidden JSON sidecars)
  - Independent disk read-back verification & budget drop auditing
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from hashlib import sha256
import json
from typing import Any, Dict, List, Optional, Tuple

FORMAT_VERSION = "r3.4-v1"


def sha256_text(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class SourceDocInput:
    doc_id: str
    filename: str
    text: str
    sha256: str = ""

    def __post_init__(self) -> None:
        if not self.sha256:
            object.__setattr__(self, "sha256", sha256_text(self.text))


@dataclass(frozen=True)
class DocumentParseReport:
    doc_id: str
    filename: str
    sha256: str
    line_count: int
    unclosed_code_fence: bool
    fence_lines: Tuple[int, ...] = ()
    cross_doc_refs: Tuple[str, ...] = ()
    heading_anchors: Tuple[str, ...] = ()


@dataclass(frozen=True)
class FactItem:
    """Descriptive fact: timestamp, status, numeric measurement, version, event, etc."""
    id: str
    kind: str  # DATA_FIELD | TABLE_VALUE | EVENT_ENTRY | DECISION_RECORD | TIMESTAMP_FACT | METADATA_FACT
    doc_id: str
    source_loc: str  # e.g. "<doc_id>:L389"
    scope_id: str
    artifact_id: str
    subject: str
    object: str
    value: str
    unit: str = "none"
    timezone: str = ""
    event_scope: str = ""
    event_identity: str = ""
    version: str = ""
    status: str = "ACTIVE"  # ACTIVE | DRAFT | SUPERSEDED | INELIGIBLE
    active: bool = True
    raw_excerpt: str = ""


@dataclass(frozen=True)
class NormativeRule:
    """Executable normative rule with explicit subject/action/object/direction/modality/bounds/conditions."""
    id: str
    kind: str  # THRESHOLD | PERCENT_CAP | ROLE_ACTION | STATUS_POLICY | CAPABILITY_RULE | POLICY_RULE | SUBSTITUTION_RULE
    doc_id: str
    source_loc: str
    scope_id: str
    artifact_id: str
    subject: str
    action: str
    object: str
    direction: str = "NONE"  # INCOMING_PROVIDER | OUTGOING_RECIPIENT | INITIATES | APPLIES_TO | NONE
    modality: str = "REQUIRED"  # REQUIRED | FORBIDDEN | PERMITTED | EXCLUDED | ALLOWED
    value: str = ""
    unit: str = "none"
    comparator: str = ""  # <= | < | >= | > | == | != | ""
    bounds: str = ""
    condition: str = ""
    condition_mode: str = "NONE"  # NONE | IF | UNLESS
    exception: str = ""
    event_identity: str = ""
    version: str = ""
    validity: str = "ACTIVE"  # ACTIVE | DEPRECATED | WITHDRAWN
    exclusivity: str = "UNSPECIFIED"  # EXPLICIT_ONLY | UNSPECIFIED
    active: bool = True
    raw_excerpt: str = ""


@dataclass(frozen=True)
class VerbatimAnchor:
    """Exact verbatim literal preserving case, whitespace, newlines, and code symbols."""
    id: str
    kind: str  # VERBATIM_LITERAL | ITEM_TITLE
    doc_id: str
    source_loc: str
    scope_id: str
    modality: str  # REQUIRED | FORBIDDEN | PERMITTED | REFERENCE
    label: str
    exact_text: str
    verification_status: str = "VERIFIED_UNIQUE"  # VERIFIED_UNIQUE | PENDING_VERIFICATION_MULTIPLE_CANDIDATES
    raw_excerpt: str = ""


@dataclass(frozen=True)
class PrecedenceRelation:
    """Scoped precedence/override edge with resolvable endpoints inside the same published bank."""
    id: str
    kind: str  # POLICY_OVERRIDE | DATA_UPDATE | TABLE_OVERRIDE | DRAFT_INVALIDATION | LOG_STATUS_UPDATE | RECORD_SUPERSESSION | POLICY_EXCEPTION_OVERRIDE
    doc_id: str
    source_loc: str
    scope_id: str
    target_object: str
    winner_id: str
    winner_value: str
    winner_unit: str
    loser_id: str
    loser_value: str
    loser_unit: str
    polarity: str = "AFFIRMATIVE"  # AFFIRMATIVE | DENIED
    condition: str = ""
    condition_mode: str = "NONE"  # NONE | IF | UNLESS
    exception: str = ""
    event_scope: str = ""
    event_identity: str = ""
    version: str = ""
    uncertainty: str = "NONE"
    eligible: bool = True
    raw_excerpt: str = ""


@dataclass(frozen=True)
class JointConstraint:
    """Explicit source-stated shared basis / joint-version coupling constraint."""
    id: str
    kind: str  # SHARED_POLICY_VERSION | SHARED_BASIS
    doc_id: str
    source_loc: str
    scope_id: str
    target_keys: Tuple[str, ...]
    shared_attribute: str
    raw_excerpt: str = ""


@dataclass(frozen=True)
class ExampleItem:
    """Non-normative document example or code snippet (NEVER promoted to global policy)."""
    id: str
    kind: str  # CODE_EXAMPLE | PROSE_EXAMPLE | EXAMPLE_INSTANCE
    doc_id: str
    source_loc: str
    scope_id: str
    language: str = ""
    truncated: bool = False
    content: str = ""


@dataclass(frozen=True)
class UnresolvedItem:
    """Explicitly unresolvable, conflicting, ambiguous, or multi-candidate item."""
    id: str
    kind: str  # CONFLICT | AMBIGUOUS_EVENT | UNDECIDED | MULTIPLE_CANDIDATES | DANGLING_REFERENCE
    doc_id: str
    source_loc: str
    scope_id: str
    status: str  # CONFLICT | AMBIGUOUS_EVENT | UNDECIDED | MULTIPLE_CANDIDATES
    reason: str
    candidate_ids: Tuple[str, ...] = ()
    raw_excerpt: str = ""


@dataclass
class StructuredDocIR:
    """Unified extractor output consumed by the deterministic R3.4 compiler."""
    format_version: str = FORMAT_VERSION
    extractor_name: str = "GenericRuleExtractor-r3.4"
    source_bundle_id: str = ""
    source_bundle_sha256: str = ""
    docs: List[DocumentParseReport] = field(default_factory=list)
    facts: List[FactItem] = field(default_factory=list)
    rules: List[NormativeRule] = field(default_factory=list)
    anchors: List[VerbatimAnchor] = field(default_factory=list)
    precedence: List[PrecedenceRelation] = field(default_factory=list)
    joint_constraints: List[JointConstraint] = field(default_factory=list)
    examples: List[ExampleItem] = field(default_factory=list)
    unresolved: List[UnresolvedItem] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def canonical_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    def content_sha256(self) -> str:
        return sha256_text(self.canonical_json())


@dataclass(frozen=True)
class BudgetDropRecord:
    entry_id: str
    section: str
    reason: str
    doc_id: str
    source_loc: str
    token_cost: int
    conflict_related: bool = False


@dataclass
class CompileOptions:
    skill_id: str = "r34-source-faithful-rules"
    description: str = (
        "Source-faithful structured facts, normative rules, verbatim anchors, "
        "scoped precedence, isolated examples, and unresolved items."
    )
    enable_multihop: bool = True
    enable_joint_constraints: bool = True
    token_budget: Optional[int] = None
    block_on_conflict: bool = True
    old_bank_dir: Optional[str] = None
    include_examples: bool = True


@dataclass
class OldBankAuditRecord:
    old_bank_used: bool
    old_skill_count: int = 0
    old_bank_tokens: int = 0
    matching_supported_items: int = 0
    conflicting_old_items: List[Dict[str, Any]] = field(default_factory=list)
    novel_ungrounded_old_items: List[Dict[str, Any]] = field(default_factory=list)
    adopted_contributions: List[Dict[str, Any]] = field(default_factory=list)
    extra_token_cost: int = 0


@dataclass
class CompileResult:
    published_dir: str
    skill_rel_path: str
    format_version: str
    source_bundle_id: str
    source_bundle_sha256: str
    blocked: bool
    block_reasons: List[str]
    dangling_refs: List[Dict[str, Any]]
    homonym_warnings: List[Dict[str, Any]]
    budget_drops: List[BudgetDropRecord]
    old_bank_audit: OldBankAuditRecord
    total_tokens: int
    tokenizer_backend: str
    skill_sha256: str
    ir_counts: Dict[str, int]
    rendered_counts: Dict[str, int]
