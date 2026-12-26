"""Identity-bound, contract-driven experiment statistics and pairing logic (AUD-009).

Replaces hardcoded 'ab' / 'P01-P03' / fixed-repeat aggregation with dynamic contract-aware
aggregation that supports arbitrary arms (DirectDoc, OriginalSkill, RepairedSkill,
FeedbackRepairedSkill, A/B/C/CRev/D, etc.), forbids silent duplicate overwrite, pairs strictly
by identity + test-case set, and separates scored/started/unscored/not_run denominators.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from statistics import fmean
from typing import Any, Iterable

VALID_STATUSES = frozenset((
    "passed",
    "task_failure",
    "budget_exhausted",
    "budget_truncated",
    "submission_missing",
    "infrastructure_failure",
    "scorer_error",
    "not_run",
    "unscored",
))

SCORED_STATUSES = frozenset((
    "passed",
    "task_failure",
    "budget_exhausted",
    "budget_truncated",
    "submission_missing",
))

DEFAULT_RATES_USD_PER_M = {
    "input": 0.75,
    "cached_input": 0.075,
    "output": 4.50,
}


@dataclass(frozen=True)
class TrialIdentity:
    experiment_id: str
    task_id: str
    protocol_id: str
    skillbank_hash: str
    trial_id: str
    pair_id: str
    arm: str
    model: str
    oracle_version: str

    def unique_key(self) -> tuple[str, ...]:
        return (
            self.experiment_id,
            self.task_id,
            self.protocol_id,
            self.skillbank_hash,
            self.trial_id,
            self.pair_id,
            self.arm,
            self.model,
            self.oracle_version,
        )


@dataclass
class TrialOutcome:
    identity: TrialIdentity
    status: str
    cases: dict[str, bool] = field(default_factory=dict)  # testcase_id -> passed
    requests: int = 0
    input_tokens: int = 0
    cached_tokens: int = 0
    output_tokens: int = 0
    estimated_cost_usd: float | None = None
    source_bundle_id: str = ""
    evidence_path: str = ""

    def __post_init__(self) -> None:
        if self.status not in VALID_STATUSES:
            raise ValueError(f"Unsupported trial status: {self.status}")
        if self.status == "passed" and self.cases and not all(self.cases.values()):
            raise ValueError(
                f"Inconsistent TrialOutcome {self.identity.trial_id}: status='passed' but failed cases exist"
            )


def classify_trial_status(
    *,
    started: bool,
    scored: bool,
    task_success: bool | None,
    infra_ok: bool | None,
    failure_kind: str | None = None,
    failure_category: str | None = None,
) -> str:
    """Map raw execution record fields onto the 9 canonical trial statuses."""
    if not started:
        return "not_run"
    fk = (failure_kind or "").strip()
    fc = (failure_category or "").strip()
    if fk == "scorer_error" or fc in ("scorer_timeout", "scorer_protocol_error", "scorer_integrity_error"):
        return "scorer_error"
    if fk == "infrastructure_failure" or infra_ok is False:
        return "infrastructure_failure"
    if fk == "budget_truncated":
        return "budget_truncated"
    if fk == "budget_exhausted":
        return "budget_exhausted"
    if fc == "submission_missing":
        return "submission_missing"
    if not scored:
        return "unscored"
    if task_success is True:
        return "passed"
    return "task_failure"


def estimate_cost_usd(
    input_tokens: int,
    cached_tokens: int,
    output_tokens: int,
    rates: dict[str, float] | None = None,
) -> float:
    r = rates or DEFAULT_RATES_USD_PER_M
    non_cached = max(0, input_tokens - cached_tokens)
    return (
        non_cached * r["input"]
        + cached_tokens * r["cached_input"]
        + output_tokens * r["output"]
    ) / 1_000_000.0


def index_outcomes(outcomes: Iterable[TrialOutcome]) -> dict[tuple[str, ...], TrialOutcome]:
    """Bind outcomes by unique experiment/trial identity; forbid silent duplicate overwrite."""
    indexed: dict[tuple[str, ...], TrialOutcome] = {}
    seen_exp_trial: dict[tuple[str, str, str], TrialOutcome] = {}
    for item in outcomes:
        key = item.identity.unique_key()
        if key in indexed:
            raise ValueError(f"Duplicate TrialOutcome identity detected: {key}")
        short_key = (item.identity.experiment_id, item.identity.task_id, item.identity.trial_id)
        if short_key in seen_exp_trial:
            raise ValueError(
                f"Conflicting duplicate trial_id within experiment/task: {short_key}"
            )
        indexed[key] = item
        seen_exp_trial[short_key] = item
    return indexed


def _rate(num: int, den: int) -> float | None:
    return (num / den) if den > 0 else None


def summarize_by_arm(
    outcomes: Iterable[TrialOutcome],
    *,
    rates: dict[str, float] | None = None,
) -> dict[str, dict[str, Any]]:
    """Compute PP/ITT trial success, task-any-pass, macro/micro case pass, failure & cost stats per arm."""
    indexed = index_outcomes(outcomes)
    by_arm: dict[str, list[TrialOutcome]] = defaultdict(list)
    for item in indexed.values():
        by_arm[item.identity.arm].append(item)

    report: dict[str, dict[str, Any]] = {}
    for arm, items in sorted(by_arm.items()):
        status_counts = Counter(x.status for x in items)
        started = [x for x in items if x.status != "not_run"]
        scored = [x for x in started if x.status in SCORED_STATUSES and (x.cases or x.status == "submission_missing")]
        scored_with_cases = [x for x in started if x.cases and x.status not in ("infrastructure_failure", "scorer_error", "unscored")]
        passed_trials = [x for x in started if x.status == "passed"]

        # Per-task aggregation (only over started tasks — never mix not_run into executed denominators)
        tasks_started: dict[str, list[TrialOutcome]] = defaultdict(list)
        for x in started:
            tasks_started[x.identity.task_id].append(x)

        tasks_any_pass = sum(
            1 for t_items in tasks_started.values() if any(x.status == "passed" for x in t_items)
        )

        # Task-equal-weight (Macro) case pass rate over tasks that have at least one scored case table
        task_case_rates: list[float] = []
        micro_passed = 0
        micro_total = 0
        for tid, t_items in sorted(tasks_started.items()):
            rates_for_task = []
            for x in t_items:
                if x.cases and x.status not in ("infrastructure_failure", "scorer_error", "unscored"):
                    c_pass = sum(1 for v in x.cases.values() if v)
                    c_tot = len(x.cases)
                    micro_passed += c_pass
                    micro_total += c_tot
                    rates_for_task.append(c_pass / c_tot)
            if rates_for_task:
                task_case_rates.append(fmean(rates_for_task))

        tot_req = sum(x.requests for x in started)
        tot_in = sum(x.input_tokens for x in started)
        tot_cache = sum(x.cached_tokens for x in started)
        tot_out = sum(x.output_tokens for x in started)
        tot_cost = sum(
            x.estimated_cost_usd
            if x.estimated_cost_usd is not None
            else estimate_cost_usd(x.input_tokens, x.cached_tokens, x.output_tokens, rates)
            for x in started
        )

        n_started = len(started)
        n_scored = len(scored)
        n_unscored_started = sum(
            status_counts[s] for s in ("unscored", "infrastructure_failure", "scorer_error")
        )

        report[arm] = {
            "arm": arm,
            "total_planned_trials": len(items),
            "not_run_trials": status_counts["not_run"],
            "started_trials": n_started,
            "scored_trials": n_scored,
            "scored_with_case_outcomes": len(scored_with_cases),
            "passed_trials": len(passed_trials),
            "status_counts": dict(status_counts),
            "scored_trial_success_rate": _rate(len(passed_trials), n_scored),
            "started_trial_success_rate_conservative": _rate(len(passed_trials), n_started),
            "tasks_started": len(tasks_started),
            "tasks_any_pass": tasks_any_pass,
            "per_task_any_pass_rate": _rate(tasks_any_pass, len(tasks_started)),
            "task_macro_case_pass_rate": fmean(task_case_rates) if task_case_rates else None,
            "micro_cases_passed": micro_passed,
            "micro_cases_total": micro_total,
            "micro_case_pass_rate": _rate(micro_passed, micro_total),
            "budget_exhausted_rate": _rate(status_counts["budget_exhausted"], n_started),
            "budget_truncated_rate": _rate(status_counts["budget_truncated"], n_started),
            "infra_failure_rate": _rate(status_counts["infrastructure_failure"] + status_counts["scorer_error"], n_started),
            "unscored_rate": _rate(n_unscored_started, n_started),
            "total_model_requests": tot_req,
            "input_tokens": tot_in,
            "cached_tokens": tot_cache,
            "output_tokens": tot_out,
            "estimated_cost_usd": round(tot_cost, 6),
        }
    return report


def pair_arms(
    outcomes: Iterable[TrialOutcome],
    *,
    baseline_arm: str,
    treatment_arm: str,
    require_same_experiment: bool = True,
) -> dict[str, Any]:
    """Strictly pair baseline vs treatment trials by (experiment_id?, task_id, pair_id).

    Verifies matching task, protocol, model, oracle_version, and identical testcase key set.
    Never pairs by list index or filesystem order.
    """
    indexed = index_outcomes(outcomes)
    buckets: dict[tuple[str, ...], dict[str, TrialOutcome]] = defaultdict(dict)

    for item in indexed.values():
        if item.identity.arm not in (baseline_arm, treatment_arm):
            continue
        if not item.identity.pair_id:
            raise ValueError(f"Missing pair_id for paired comparison on {item.identity.trial_id}")
        bkey = (
            (item.identity.experiment_id, item.identity.task_id, item.identity.pair_id)
            if require_same_experiment
            else (item.identity.task_id, item.identity.pair_id)
        )
        if item.identity.arm in buckets[bkey]:
            raise ValueError(f"Duplicate arm {item.identity.arm} in pair bucket {bkey}")
        buckets[bkey][item.identity.arm] = item

    matched_pairs: list[dict[str, Any]] = []
    unmatched_pairs: list[dict[str, Any]] = []
    rejected_pairs: list[dict[str, Any]] = []
    case_transitions = Counter()
    trial_transitions = Counter()
    per_task_deltas: dict[str, list[float]] = defaultdict(list)
    per_source_deltas: dict[str, list[float]] = defaultdict(list)

    for bkey in sorted(buckets):
        slot = buckets[bkey]
        a = slot.get(baseline_arm)
        b = slot.get(treatment_arm)
        if a is None or b is None:
            present = a or b
            unmatched_pairs.append({
                "bucket": bkey,
                "task_id": present.identity.task_id,
                "pair_id": present.identity.pair_id,
                "missing_arm": treatment_arm if a is not None else baseline_arm,
            })
            continue

        # Strict control-variable compatibility check
        mismatches = []
        for field_name in ("task_id", "protocol_id", "model", "oracle_version"):
            va = getattr(a.identity, field_name)
            vb = getattr(b.identity, field_name)
            if va != vb:
                mismatches.append(f"{field_name}: {va!r} != {vb!r}")
        if require_same_experiment and a.identity.experiment_id != b.identity.experiment_id:
            mismatches.append(f"experiment_id: {a.identity.experiment_id!r} != {b.identity.experiment_id!r}")
        if mismatches:
            rejected_pairs.append({
                "bucket": bkey,
                "reason": "control_mismatch",
                "mismatches": mismatches,
            })
            continue

        if a.status not in SCORED_STATUSES or b.status not in SCORED_STATUSES:
            unmatched_pairs.append({
                "bucket": bkey,
                "task_id": a.identity.task_id,
                "pair_id": a.identity.pair_id,
                "reason": f"unscored_arm ({baseline_arm}={a.status}, {treatment_arm}={b.status})",
            })
            continue

        if not a.cases or not b.cases:
            unmatched_pairs.append({
                "bucket": bkey,
                "task_id": a.identity.task_id,
                "pair_id": a.identity.pair_id,
                "reason": "missing_case_outcomes",
            })
            continue

        if set(a.cases) != set(b.cases):
            rejected_pairs.append({
                "bucket": bkey,
                "reason": "testcase_set_mismatch",
                "only_in_baseline": sorted(set(a.cases) - set(b.cases)),
                "only_in_treatment": sorted(set(b.cases) - set(a.cases)),
            })
            continue

        a_pass = sum(1 for v in a.cases.values() if v)
        b_pass = sum(1 for v in b.cases.values() if v)
        total = len(a.cases)
        delta = (b_pass - a_pass) / total
        per_task_deltas[a.identity.task_id].append(delta)
        if a.source_bundle_id:
            per_source_deltas[a.source_bundle_id].append(delta)

        a_ok = a.status == "passed"
        b_ok = b.status == "passed"
        t_trans = (
            "FAIL_TO_PASS" if (not a_ok and b_ok)
            else "PASS_TO_FAIL" if (a_ok and not b_ok)
            else "PASS_TO_PASS" if (a_ok and b_ok)
            else "FAIL_TO_FAIL"
        )
        trial_transitions[t_trans] += 1

        c_trans_local = Counter()
        for cname in sorted(a.cases):
            ca, cb = a.cases[cname], b.cases[cname]
            ct = (
                "FAIL_TO_PASS" if (not ca and cb)
                else "PASS_TO_FAIL" if (ca and not cb)
                else "PASS_TO_PASS" if (ca and cb)
                else "FAIL_TO_FAIL"
            )
            case_transitions[ct] += 1
            c_trans_local[ct] += 1

        matched_pairs.append({
            "task_id": a.identity.task_id,
            "pair_id": a.identity.pair_id,
            "experiment_id": a.identity.experiment_id,
            "baseline_trial_id": a.identity.trial_id,
            "treatment_trial_id": b.identity.trial_id,
            "baseline_status": a.status,
            "treatment_status": b.status,
            "baseline_cases": f"{a_pass}/{total}",
            "treatment_cases": f"{b_pass}/{total}",
            "case_delta": delta,
            "trial_transition": t_trans,
            "case_transitions": dict(c_trans_local),
        })

    per_task_mean = {tid: fmean(vals) for tid, vals in sorted(per_task_deltas.items())}
    per_source_mean = {sb: fmean(vals) for sb, vals in sorted(per_source_deltas.items())}
    return {
        "baseline_arm": baseline_arm,
        "treatment_arm": treatment_arm,
        "matched_pair_count": len(matched_pairs),
        "matched_task_count": len(per_task_mean),
        "matched_source_bundle_count": len(per_source_mean),
        "unmatched_pair_count": len(unmatched_pairs),
        "rejected_pair_count": len(rejected_pairs),
        "task_macro_case_delta": fmean(per_task_mean.values()) if per_task_mean else None,
        "source_macro_case_delta": fmean(per_source_mean.values()) if per_source_mean else None,
        "paired_improved_cases": case_transitions["FAIL_TO_PASS"],
        "paired_regressed_cases": case_transitions["PASS_TO_FAIL"],
        "paired_improved_trials": trial_transitions["FAIL_TO_PASS"],
        "paired_regressed_trials": trial_transitions["PASS_TO_FAIL"],
        "case_transitions": dict(case_transitions),
        "trial_transitions": dict(trial_transitions),
        "per_task_case_delta": per_task_mean,
        "matched_pairs": matched_pairs,
        "unmatched_pairs": unmatched_pairs,
        "rejected_pairs": rejected_pairs,
    }


def extract_pair_id(label: str, conditions: dict[str, str], kind: str = "") -> str:
    """Dynamically infer pair_id from trial label without hardcoding P01-P03 or ab."""
    if len(label) >= 2 and label[0].upper() == "P" and label[1:-1].isdigit() and label[-1].isalpha():
        return label[:-1]
    if kind in ("d0", "d1", "d2"):
        return kind.upper()
    if label.startswith("C") and label[1:].isdigit():
        return f"R{label[1:]}"
    if label.startswith("A") and label[1:].isdigit():
        return f"R{label[1:]}"
    return label
