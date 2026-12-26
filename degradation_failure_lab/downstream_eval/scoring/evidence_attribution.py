"""Evidence-driven, non-hardcoded downstream failure attribution & blind-review validator.

Design invariants:
- Never hardcode task_id / trial_id failure causes.
- Historical human attributions are stored strictly as separate annotations and never inherited
  across experiments.
- Missing evidence yields UNKNOWN rather than guessed root causes.
- Passing a task never proves Skill correctness; Skill presence/delivery never proves behavioral
  adoption; keyword matches never establish causality.
- Multi-factor causes and minimal-intervention verification records are first-class citizens.
- All evidence references carry path + SHA-256 verification.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
from pathlib import Path
from typing import Any, Iterable

VALID_DEFECT_CODES = frozenset((
    "D01", "D02", "D03", "D04", "D05", "D06", "D07", "D08", "D09", "D10", "D11", "D12", "DU",
))

VALID_FACTORS = frozenset((
    "SOURCE_DOCUMENT_GAP",
    "UPSTREAM_EXTRACTION_OR_WINDOW_LOSS",
    "SKILL_KNOWLEDGE_DEFECT",
    "SKILL_NOT_DELIVERED",
    "SKILL_NOT_ADOPTED",
    "AGENT_IMPLEMENTATION_ERROR",
    "BUDGET_EXHAUSTED",
    "OUTPUT_LENGTH_TRUNCATED",
    "SUBMISSION_MISSING",
    "INFRASTRUCTURE_OR_SCORER_FAILURE",
    "ORACLE_CONTRACT_DISCREPANCY",
    "UNKNOWN",
))


def sha256_file(path: Path | str) -> str:
    p = Path(path)
    h = hashlib.sha256()
    with p.open("rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


@dataclass(frozen=True)
class EvidencePointer:
    kind: str
    path: str
    sha256: str
    note: str = ""

    def verify(self, root: Path | None = None) -> bool:
        p = Path(self.path)
        if not p.is_absolute() and root is not None:
            p = (root / p).resolve()
        if not p.is_file():
            return False
        return sha256_file(p) == self.sha256


@dataclass
class TrialEvidenceInput:
    experiment_id: str
    task_id: str
    trial_id: str
    arm: str
    status: str  # canonical 9-state status
    cases: dict[str, bool]  # testcase -> passed
    failure_messages: dict[str, str] = field(default_factory=dict)
    skill_bank_count: int = 0
    delivered_skill_ids: list[str] = field(default_factory=list)
    skill_adoption_verified: str = "UNKNOWN"  # ADOPTED | PARTIAL | NOT_ADOPTED | UNKNOWN
    source_sufficiency: str = "UNKNOWN"       # SUFFICIENT | INSUFFICIENT | UNKNOWN
    skill_defect_verified: str = "UNKNOWN"    # PRESENT | ABSENT | UNKNOWN
    agent_impl_error_verified: str = "UNKNOWN"  # PRESENT | ABSENT | UNKNOWN
    oracle_discrepancy_verified: str = "UNKNOWN"  # PRESENT | ABSENT | UNKNOWN
    evidence_pointers: list[EvidencePointer] = field(default_factory=list)
    historical_annotation: dict[str, Any] | None = None  # strictly isolated; never drives live attribution


def attribute_trial(
    obs: TrialEvidenceInput,
    *,
    root: Path | None = None,
    verify_hashes: bool = True,
) -> dict[str, Any]:
    """Produce a dynamic, multi-factor attribution strictly from current TrialEvidenceInput."""
    verified_pointers: list[dict[str, Any]] = []
    hash_failures: list[str] = []
    for ptr in obs.evidence_pointers:
        ok = ptr.verify(root) if verify_hashes else True
        if not ok:
            hash_failures.append(ptr.path)
        verified_pointers.append({
            "kind": ptr.kind,
            "path": ptr.path,
            "sha256": ptr.sha256,
            "verified": ok,
            "note": ptr.note,
        })

    # Epistemic status flags (strictly separated; never conflate presence/delivery/adoption/causality)
    epistemic = {
        "skill_present": obs.skill_bank_count > 0,
        "skill_delivered": len(obs.delivered_skill_ids) > 0,
        "skill_behaviorally_adopted": obs.skill_adoption_verified,
        "skill_causally_verified": "UNKNOWN",
        "pass_proves_skill_correct": False,
    }

    failed_cases = sorted(k for k, v in obs.cases.items() if not v)
    passed_cases = sorted(k for k, v in obs.cases.items() if v)
    all_passed = bool(obs.cases) and not failed_cases

    # Passing trial: never emits historical failure causes AND never claims Skill is proven correct.
    if obs.status == "passed" or (all_passed and obs.status not in ("budget_exhausted", "budget_truncated", "infrastructure_failure", "scorer_error")):
        return {
            "experiment_id": obs.experiment_id,
            "task_id": obs.task_id,
            "trial_id": obs.trial_id,
            "arm": obs.arm,
            "outcome": "PASSED",
            "passed_count": len(passed_cases),
            "total_cases": len(obs.cases),
            "primary_factor": "NONE_PASSED",
            "contributing_factors": [],
            "causality_level": "NOT_APPLICABLE_PASSED",
            "epistemic_flags": epistemic,
            "failed_case_details": [],
            "evidence_pointers": verified_pointers,
            "evidence_hash_errors": hash_failures,
            "historical_annotation_isolated": obs.historical_annotation,
        }

    factors: list[str] = []

    # 1. Execution / infra / budget / truncation factors directly observed from runtime status
    if obs.status == "infrastructure_failure" or obs.status == "scorer_error":
        factors.append("INFRASTRUCTURE_OR_SCORER_FAILURE")
    if obs.status == "budget_truncated":
        factors.append("OUTPUT_LENGTH_TRUNCATED")
    if obs.status == "budget_exhausted":
        factors.append("BUDGET_EXHAUSTED")
    if obs.status == "submission_missing":
        factors.append("SUBMISSION_MISSING")

    # 2. Knowledge / delivery / adoption / implementation factors ONLY when backed by verified structured fields
    if obs.skill_bank_count > 0 and not obs.delivered_skill_ids and obs.status == "task_failure":
        factors.append("SKILL_NOT_DELIVERED")
    if obs.source_sufficiency == "INSUFFICIENT":
        factors.append("SOURCE_DOCUMENT_GAP")
    if obs.skill_defect_verified == "PRESENT":
        factors.append("SKILL_KNOWLEDGE_DEFECT")
    if obs.skill_adoption_verified == "NOT_ADOPTED" and len(obs.delivered_skill_ids) > 0:
        factors.append("SKILL_NOT_ADOPTED")
    if obs.agent_impl_error_verified == "PRESENT":
        factors.append("AGENT_IMPLEMENTATION_ERROR")
    if obs.oracle_discrepancy_verified == "PRESENT":
        factors.append("ORACLE_CONTRACT_DISCREPANCY")

    # Fail closed to UNKNOWN when evidence is missing or hashes failed
    if hash_failures or not factors:
        primary = "UNKNOWN"
        contributing = [f for f in factors if f != "UNKNOWN"]
        causality = "EVIDENCE_HASH_MISMATCH" if hash_failures else "INSUFFICIENT_EVIDENCE"
    else:
        primary = factors[0]
        contributing = factors[1:]
        causality = "OBSERVATIONAL_EVIDENCE_ONLY"

    case_details = []
    for cname in failed_cases:
        msg = obs.failure_messages.get(cname, "")
        case_details.append({
            "testcase": cname,
            "passed": False,
            "observed_failure_message": msg,
            # Never infer causality from keyword matching alone
            "case_factor": primary if primary in (
                "INFRASTRUCTURE_OR_SCORER_FAILURE", "OUTPUT_LENGTH_TRUNCATED", "BUDGET_EXHAUSTED", "SUBMISSION_MISSING"
            ) else "UNKNOWN",
            "requires_minimal_intervention": True,
        })

    return {
        "experiment_id": obs.experiment_id,
        "task_id": obs.task_id,
        "trial_id": obs.trial_id,
        "arm": obs.arm,
        "outcome": obs.status.upper(),
        "passed_count": len(passed_cases),
        "total_cases": len(obs.cases),
        "primary_factor": primary,
        "contributing_factors": contributing,
        "causality_level": causality,
        "epistemic_flags": epistemic,
        "failed_case_details": case_details,
        "evidence_pointers": verified_pointers,
        "evidence_hash_errors": hash_failures,
        # Strictly separated historical human note — never copied into primary_factor
        "historical_annotation_isolated": obs.historical_annotation,
    }


def verify_minimal_intervention(
    baseline: TrialEvidenceInput,
    intervened: TrialEvidenceInput,
    *,
    changed_rule_ids: list[str],
    control_variables_equal: bool,
) -> dict[str, Any]:
    """Assess whether a minimal single-rule or narrow intervention supports causal attribution."""
    if not control_variables_equal:
        return {
            "verdict": "INELIGIBLE_CONTROL_MISMATCH",
            "causal_support": "UNKNOWN",
            "changed_rule_ids": list(changed_rule_ids),
        }
    if baseline.task_id != intervened.task_id or set(baseline.cases) != set(intervened.cases):
        return {
            "verdict": "INELIGIBLE_TEST_SET_MISMATCH",
            "causal_support": "UNKNOWN",
            "changed_rule_ids": list(changed_rule_ids),
        }
    flipped_pass = sorted(k for k in baseline.cases if (not baseline.cases[k]) and intervened.cases[k])
    flipped_fail = sorted(k for k in baseline.cases if baseline.cases[k] and (not intervened.cases[k]))
    if len(changed_rule_ids) > 1:
        scope = "MULTI_RULE_BUNDLE_CONFOUNDED"
    elif flipped_pass and not flipped_fail:
        scope = "SINGLE_RULE_CAUSAL_SUPPORT"
    elif flipped_fail:
        scope = "INTERVENTION_REGRESSION_OBSERVED"
    else:
        scope = "NO_OBSERVED_CASE_CHANGE"
    return {
        "verdict": scope,
        "changed_rule_ids": list(changed_rule_ids),
        "fail_to_pass_cases": flipped_pass,
        "pass_to_fail_cases": flipped_fail,
        "baseline_passed": sum(baseline.cases.values()),
        "intervened_passed": sum(intervened.cases.values()),
        "total_cases": len(baseline.cases),
    }


def validate_blind_review_records(
    raw_model_records: Iterable[dict[str, Any]],
    human_reviews: Iterable[dict[str, Any]],
) -> dict[str, Any]:
    """Validate blind-review defect codes, candidate ID uniqueness, and raw-vs-human non-overwrite."""
    raw_by_id: dict[str, dict[str, Any]] = {}
    errors: list[str] = []

    for rec in raw_model_records:
        cid = rec.get("candidate_id")
        code = rec.get("defect_type")
        if not cid or not isinstance(cid, str):
            errors.append("Missing candidate_id in raw model record")
            continue
        if cid in raw_by_id:
            errors.append(f"Duplicate candidate_id in raw records: {cid}")
            continue
        if code not in VALID_DEFECT_CODES:
            errors.append(f"Invalid defect_type {code!r} on candidate {cid}")
        raw_by_id[cid] = dict(rec)

    human_by_id: dict[str, dict[str, Any]] = {}
    for rev in human_reviews:
        cid = rev.get("candidate_id")
        if not cid or cid not in raw_by_id:
            errors.append(f"Human review references unknown candidate_id: {cid!r}")
            continue
        if cid in human_by_id:
            errors.append(f"Duplicate human review for candidate_id: {cid}")
            continue
        if rev.get("final_defect_type") and rev["final_defect_type"] not in VALID_DEFECT_CODES:
            errors.append(f"Invalid final_defect_type {rev['final_defect_type']!r} on candidate {cid}")
        human_by_id[cid] = dict(rev)

    # Merged view ALWAYS preserves both raw_record and human_review side-by-side without mutating raw
    linked = []
    for cid, raw in sorted(raw_by_id.items()):
        linked.append({
            "candidate_id": cid,
            "raw_model_output": raw,
            "human_rejudgment": human_by_id.get(cid),
            "raw_preserved": True,
        })

    return {
        "valid": not errors,
        "errors": errors,
        "raw_count": len(raw_by_id),
        "human_review_count": len(human_by_id),
        "linked_records": linked,
    }
