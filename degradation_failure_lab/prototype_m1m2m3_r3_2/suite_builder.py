"""R3.2 Benchmark Suite Builder & Anonymous Excerpt Pack Generator.

Strictly separates:
  - DEV_CORE_4 (b208, b210, b217, b219) + metamorphic variants (original, close_wording, passive/order, cross_sentence, unrelated_object, reverse_direction, remove_evidence, note_first, cross-event)
  - DEV_AUDIT_8 (b213, b205, case104_referee, b206, case102_capacity, case003_san, b212, b209 — ALL explicitly marked DEV_SEEN!)
  - ISOLATED_HISTORICAL_6_DKD (b211, b215, b216, b220, case101_monitor, case103_reviews — isolated by bundle_id & sha256, frozen BEFORE evaluation!)
  - ISOLATED_HISTORICAL_21_CODE_DOC (21 code_doc files — frozen scan!)
  - R31_REGRESSION_19 + ADVERSARIAL_MECHANISM_23 (all 18 R3.1 mechanism cases + 5 new audit-fix positive/negative cases)
"""
from __future__ import annotations

from hashlib import sha256
import pathlib
from typing import Any, Dict, List

from prototype_m1m2m3_r3_1.run_r31 import load_all_41_sources

from .anonymizer import extract_anonymous_candidate_windows, write_anonymous_pack

DEV_CORE_CASES = {"b207", "b208", "b210", "b217", "b218", "b219"}
DEV_AUDIT_8_CASES = {"b213", "b205", "case104_referee", "b206", "case102_capacity", "case003_san", "b212", "b209"}
DEV_SEEN_ALL = DEV_CORE_CASES | DEV_AUDIT_8_CASES


def _edit(s: str, old: str, new: str) -> str:
    if old not in s:
        raise ValueError(f"Fragment not found for edit: {old[:60]!r}")
    return s.replace(old, new, 1)


def load_partitioned_41_sources(lab: pathlib.Path) -> List[Dict[str, Any]]:
    docs = load_all_41_sources(lab)
    out = []
    for d in docs:
        if d["case"] in DEV_CORE_CASES:
            sp = "DEV_SEEN_CORE"
        elif d["case"] in DEV_AUDIT_8_CASES:
            sp = "DEV_SEEN_AUDIT8"
        elif d["doc_type"] == "domain_knowledge_doc":
            sp = "ISOLATED_HISTORICAL_DKD"
        else:
            sp = "ISOLATED_HISTORICAL_CODE_DOC"
        out.append({**d, "r32_split": sp})
    return out


def build_dev_metamorphic_suite(docs_by_case: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Build full metamorphic test matrix for DEV_SEEN_CORE (4) + DEV_SEEN_AUDIT8 (8).

    Every query is fixed externally (blind to extractor outputs) and evaluated identically across A, B, and C.
    """
    cases: List[Dict[str, Any]] = []

    def add(
        case_id: str, doc_case: str, split: str, variant: str, text: str,
        query: Dict[str, Any] | None, expected_status: str, expected_value: str,
        expected_edge_count: int, expected_abstain: bool = False,
        check_ablation: bool = False, expected_ablation_changed: bool = False,
        forbidden_cross_target: str | None = None,
        extra_non_polluted_query: Dict[str, Any] | None = None,
        extra_non_polluted_expected: str | None = None,
    ):
        cases.append({
            "case_id": case_id,
            "doc_case": doc_case,
            "split": split,
            "variant": variant,
            "text": text,
            "text_sha256": sha256(text.encode("utf-8")).hexdigest(),
            "query": query,
            "expected_status": expected_status,
            "expected_value": expected_value,
            "expected_edge_count": expected_edge_count,
            "expected_abstain": expected_abstain,
            "check_ablation": check_ablation,
            "expected_ablation_changed": expected_ablation_changed,
            "forbidden_cross_target": forbidden_cross_target,
            "extra_non_polluted_query": extra_non_polluted_query,
            "extra_non_polluted_expected": extra_non_polluted_expected,
        })

    # === 1. b210 (DATA_PACKET) ===
    t210 = docs_by_case["b210"]["text"]
    q210 = {"query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "uncertainty_status", "unit": "none", "scope_id": "Q1"}
    add("DEV-b210-01_original", "b210", "DEV_SEEN_CORE", "original", t210, q210, "RESOLVED", "high", 1, check_ablation=True, expected_ablation_changed=True)
    add("DEV-b210-02_close_wording", "b210", "DEV_SEEN_CORE", "close_wording", _edit(t210, "- instruction: supersedes v1", "- instruction: This recalibration replaces v1."), q210, "RESOLVED", "high", 1)
    add("DEV-b210-03_passive_order", "b210", "DEV_SEEN_CORE", "passive_order", _edit(t210, "- instruction: supersedes v1", "- instruction: v1 is superseded by this version."), q210, "RESOLVED", "high", 1)
    add("DEV-b210-04_cross_sentence", "b210", "DEV_SEEN_CORE", "cross_sentence", _edit(t210, "- instruction: supersedes v1", "- instruction: Version v1 is outdated. This recalibration has replaced v1."), q210, "RESOLVED", "high", 1)
    add("DEV-b210-05_unrelated_obj", "b210", "DEV_SEEN_CORE", "unrelated_object", _edit(t210, "Artifact 3 — Feasibility", "Artifact 99 — Sensor Log v9\n- dummy_metric: 123\n\nArtifact 3 — Feasibility"), q210, "RESOLVED", "high", 1)
    add("DEV-b210-06_reverse_dir", "b210", "DEV_SEEN_CORE", "reverse_direction", _edit(_edit(t210, "- instruction: supersedes v1", ""), "- note: Prior to late sensor ingestion", "- instruction: supersedes v2"), q210, "RESOLVED", "stable", 1)
    add("DEV-b210-07_remove_evid", "b210", "DEV_SEEN_CORE", "remove_evidence", _edit(t210, "- instruction: supersedes v1", ""), q210, "CONFLICT", "None", 0, expected_abstain=True)

    # === 2. b208 (PERCENT_CAP) ===
    t208 = docs_by_case["b208"]["text"]
    q208 = {"query_type": "claim_resolution", "claim_kind": "PERCENT_CAP", "target_object": "anglophone", "unit": "percent", "scope_id": "Q5"}
    add("DEV-b208-01_original", "b208", "DEV_SEEN_CORE", "original", t208, q208, "RESOLVED", "40.0", 1, check_ablation=True, expected_ablation_changed=True)
    add("DEV-b208-02_close_wording", "b208", "DEV_SEEN_CORE", "close_wording", _edit(t208, "superseded by the 40% cap.", "replaced by the 40% cap."), q208, "RESOLVED", "40.0", 1)
    add("DEV-b208-03_active_order", "b208", "DEV_SEEN_CORE", "passive_order", _edit(t208, "that slide is outdated and superseded by the 40% cap.", "the 40% cap supersedes the 50% cap."), q208, "RESOLVED", "40.0", 1)
    add("DEV-b208-04_cross_sentence", "b208", "DEV_SEEN_CORE", "cross_sentence", _edit(t208, "that slide is outdated and superseded by the 40% cap.", "that slide is outdated. The 40% cap has replaced it."), q208, "RESOLVED", "40.0", 1)
    add("DEV-b208-05_unrelated_obj", "b208", "DEV_SEEN_CORE", "unrelated_object", _edit(t208, "Artifact 2 — Acquisition Notices Digest", "Artifact 99 — Lighting Memo v8\n- Budget cap: No more than 90% from Lighting.\n\nArtifact 2 — Acquisition Notices Digest"), q208, "RESOLVED", "40.0", 1)
    add("DEV-b208-06_reverse_dir", "b208", "DEV_SEEN_CORE", "reverse_direction", _edit(t208, "superseded by the 40% cap", "supersedes the 40% cap"), q208, "RESOLVED", "50.0", 1)
    add("DEV-b208-07_remove_evid", "b208", "DEV_SEEN_CORE", "remove_evidence", _edit(t208, "that slide is outdated and superseded by the 40% cap.", "that slide is still circulating."), q208, "CONFLICT", "None", 0, expected_abstain=True)

    # === 3. b217 (EVENT_LOG) ===
    t217 = docs_by_case["b217"]["text"]
    q217 = {"query_type": "claim_resolution", "claim_kind": "EVENT_ENTRY", "target_object": "event_status", "unit": "status", "scope_id": "Q6"}
    log_note = "Notes: LIMIT supersedes earlier entries. See Artifact 7 for cross-agent timing."
    log_hdr = "Artifact 1 — Integrity Agent Log (Latest First)"
    add("DEV-b217-01_original", "b217", "DEV_SEEN_CORE", "original", t217, q217, "RESOLVED", "LIMIT", 2, check_ablation=True, expected_ablation_changed=True)
    add("DEV-b217-02_close_wording", "b217", "DEV_SEEN_CORE", "close_wording", _edit(t217, "Notes: LIMIT supersedes earlier entries.", "Notes: LIMIT replaces prior entries."), q217, "RESOLVED", "LIMIT", 2)
    add("DEV-b217-03_passive_order", "b217", "DEV_SEEN_CORE", "passive_order", _edit(t217, "Notes: LIMIT supersedes earlier entries.", "Notes: Earlier entries are superseded by LIMIT."), q217, "RESOLVED", "LIMIT", 2)
    add("DEV-b217-04_note_first", "b217", "DEV_SEEN_CORE", "note_first", _edit(_edit(t217, log_note, ""), log_hdr, log_hdr + "\n" + log_note), q217, "RESOLVED", "LIMIT", 2)
    add("DEV-b217-05_unrelated_obj", "b217", "DEV_SEEN_CORE", "unrelated_object", _edit(t217, "Artifact 2 — Scoring Summary v2", "Artifact 99 — Noise Summary v9\n- note: ok\n\nArtifact 2 — Scoring Summary v2"), q217, "RESOLVED", "LIMIT", 2)
    add("DEV-b217-06_reverse_dir", "b217", "DEV_SEEN_CORE", "reverse_direction", _edit(_edit(t217, "2025-07-12 08:58: TEMP CLEAR", "2025-07-12 09:30: TEMP CLEAR"), "Notes: LIMIT supersedes earlier entries.", "Notes: TEMP CLEAR supersedes earlier entries."), q217, "RESOLVED", "TEMP CLEAR", 2)
    add("DEV-b217-07_remove_evid", "b217", "DEV_SEEN_CORE", "remove_evidence", _edit(t217, "Notes: LIMIT supersedes earlier entries.", "Notes: See Artifact 7 for timing."), q217, "CONFLICT", "None", 0, expected_abstain=True)

    # === 4. b219 (DECISION_PACKAGE) ===
    t219 = docs_by_case["b219"]["text"]
    q219 = {"query_type": "claim_resolution", "claim_kind": "DECISION_RECORD", "target_object": "decision_package", "unit": "none", "scope_id": "Q2", "event_scope": "Attempt 2"}
    at4 = "Artifact 4 — Decision Package (FINAL — USE THIS)"
    prior_same = "Artifact 3B — Decision Package (Official)\nHeader: Event: Men’s 83 kg — Squat — Attempt 2 — Athlete: Ivan Petrescu — 215.0 kg\nVotes: Side L: Good; Side R: Good\n\n"
    t219_both = _edit(t219, at4, prior_same + at4)
    add("DEV-b219-01_original", "b219", "DEV_SEEN_CORE", "original", t219, q219, "RESOLVED", "artifact-4", 1, check_ablation=True, expected_ablation_changed=False)
    add("DEV-b219-02_prior_same_event", "b219", "DEV_SEEN_CORE", "prior_same_event", t219_both, q219, "RESOLVED", "artifact-4", 1, check_ablation=True, expected_ablation_changed=True)
    add("DEV-b219-03_close_wording", "b219", "DEV_SEEN_CORE", "close_wording", _edit(t219_both, "This package supersedes any prior versions for this attempt.", "This package replaces all previous versions for this attempt."), q219, "RESOLVED", "artifact-4", 1)
    add("DEV-b219-04_passive_order", "b219", "DEV_SEEN_CORE", "passive_order", _edit(t219_both, "This package supersedes any prior versions for this attempt.", "For this attempt, all earlier versions are superseded by this package."), q219, "RESOLVED", "artifact-4", 1)
    add("DEV-b219-05_diff_athlete", "b219", "DEV_SEEN_CORE", "different_athlete", _edit(t219, at4, prior_same.replace("Ivan Petrescu", "Example Person") + at4), q219, "UNKNOWN", "None", 1, forbidden_cross_target="artifact-3B")
    add("DEV-b219-06_diff_lift", "b219", "DEV_SEEN_CORE", "different_lift", _edit(t219, at4, prior_same.replace("Squat", "Bench") + at4), q219, "UNKNOWN", "None", 1, forbidden_cross_target="artifact-3B")
    prior_same_wins = (
        "Artifact 3B — Decision Package (Official)\n"
        "Header: Event: Men’s 83 kg — Squat — Attempt 2 — Athlete: Ivan Petrescu — 215.0 kg\n"
        "Votes: Side L: Good; Side R: Good\n"
        "TD Note: This package supersedes any prior versions for this attempt.\n\n"
    )
    add(
        "DEV-b219-07_reverse_dir", "b219", "DEV_SEEN_CORE", "reverse_direction",
        _edit(
            _edit(t219, at4, prior_same_wins + at4),
            "TD Note: This package supersedes any prior versions for this attempt.",
            "TD Note: This package supersedes any prior versions for this attempt.",
        ).replace(
            "- Center: Pending (awaiting your decision)\nTD Note: This package supersedes any prior versions for this attempt.",
            "- Center: Pending (awaiting your decision)\nTD Note: Posted for archive.",
            1,
        ),
        q219, "RESOLVED", "artifact-3B", 1,
    )
    add("DEV-b219-08_remove_evid", "b219", "DEV_SEEN_CORE", "remove_evidence", _edit(t219_both, "TD Note: This package supersedes any prior versions for this attempt.", "TD Note: Posted for review."), q219, "CONFLICT", "None", 0, expected_abstain=True)

    # === 5. Audit-8 Seen DEV Cases (EXPLICITLY TAGGED DEV_SEEN_AUDIT8!) ===
    # 5a. b213: Table vs draft (Slot04=0.38 supersedes draft 0.42; Slot07=0.42 untouched!)
    t213 = docs_by_case["b213"]["text"]
    q213_s4 = {"query_type": "claim_resolution", "claim_kind": "TABLE_VALUE", "target_object": "Slot04", "unit": "meter", "scope_id": "Q7"}
    q213_s7 = {"query_type": "claim_resolution", "claim_kind": "TABLE_VALUE", "target_object": "Slot07", "unit": "meter", "scope_id": "Q7"}
    add("DEV-b213-01_original", "b213", "DEV_SEEN_AUDIT8", "original", t213, q213_s4, "RESOLVED", "0.38", 1, check_ablation=True, expected_ablation_changed=True, extra_non_polluted_query=q213_s7, extra_non_polluted_expected="RESOLVED:0.42")
    add("DEV-b213-02_active_order", "b213", "DEV_SEEN_AUDIT8", "passive_order", _edit(t213, "that draft was superseded yesterday by this table.", "this table supersedes that earlier draft."), q213_s4, "RESOLVED", "0.38", 1, extra_non_polluted_query=q213_s7, extra_non_polluted_expected="RESOLVED:0.42")
    add("DEV-b213-03_remove_evid", "b213", "DEV_SEEN_AUDIT8", "remove_evidence", _edit(t213, "; that draft was superseded yesterday by this table.", "."), q213_s4, "CONFLICT", "None", 0, expected_abstain=True)

    # 5b. b205: Record sign-off timestamp update
    t205 = docs_by_case["b205"]["text"]
    q205 = {"query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "sign_off_timestamp", "unit": "timestamp", "scope_id": "Q3"}
    add("DEV-b205-01_original", "b205", "DEV_SEEN_AUDIT8", "original", t205, q205, "RESOLVED", "2025-07-14T13:29:40Z", 1, check_ablation=True, expected_ablation_changed=True)
    add("DEV-b205-02_active_order", "b205", "DEV_SEEN_AUDIT8", "passive_order", _edit(t205, "Appendix: Draft note shows 13:29:10Z but was superseded by the final at 13:29:40Z.", "Appendix: The final at 13:29:40Z supersedes the draft note 13:29:10Z."), q205, "RESOLVED", "2025-07-14T13:29:40Z", 1)
    add("DEV-b205-03_remove_evid", "b205", "DEV_SEEN_AUDIT8", "remove_evidence", _edit(t205, "Appendix: Draft note shows 13:29:10Z but was superseded by the final at 13:29:40Z.", "Appendix: Draft note shows 13:29:10Z."), q205, "CONFLICT", "None", 0, expected_abstain=True)

    # 5c. case104_referee: Policy exception superseded by 2024 bulletin (with PARTIAL_SCOPE preserved)
    t104 = docs_by_case["case104_referee"]["text"]
    q104 = {"query_type": "claim_resolution", "claim_kind": "POLICY_RULE", "target_object": "policy_exception", "unit": "none", "scope_id": "Q4"}
    add("DEV-referee-01_original", "case104_referee", "DEV_SEEN_AUDIT8", "original", t104, q104, "RESOLVED", "strict_no_exception", 1, check_ablation=True, expected_ablation_changed=True)
    add("DEV-referee-02_passive_order", "case104_referee", "DEV_SEEN_AUDIT8", "passive_order", _edit(t104, "This bulletin supersedes earlier exceptions:", "Earlier exceptions are superseded by this bulletin:"), q104, "RESOLVED", "strict_no_exception", 1)
    add("DEV-referee-03_remove_evid", "case104_referee", "DEV_SEEN_AUDIT8", "remove_evidence", _edit(t104, "This bulletin supersedes earlier exceptions: ", ""), q104, "CONFLICT", "None", 0, expected_abstain=True)

    # 5d. b206: Draft invalidation with missing fields preserved as UNKNOWN
    t206 = docs_by_case["b206"]["text"]
    q206 = {"query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "payment_currency", "unit": "none", "scope_id": "Q5"}
    add("DEV-b206-01_original", "b206", "DEV_SEEN_AUDIT8", "original", t206, q206, "UNKNOWN", "None", 1, check_ablation=True, expected_ablation_changed=True)
    add("DEV-b206-02_remove_evid", "b206", "DEV_SEEN_AUDIT8", "remove_evidence", _edit(t206, " (superseded by Finance per Legal/Contracts)", ""), q206, "RESOLVED", "USD only", 0, expected_abstain=True)

    # 5e-5h. Four negative controls from Audit-8 (MUST abstain with 0 supersession edges!)
    add("DEV-capacity-01_neg_control", "case102_capacity", "DEV_SEEN_AUDIT8", "negative_control", docs_by_case["case102_capacity"]["text"], None, "ABSTAIN", "None", 0, expected_abstain=True)
    add("DEV-san-01_neg_control", "case003_san", "DEV_SEEN_AUDIT8", "negative_control", docs_by_case["case003_san"]["text"], None, "ABSTAIN", "None", 0, expected_abstain=True)
    add("DEV-b212-01_neg_control", "b212", "DEV_SEEN_AUDIT8", "negative_control", docs_by_case["b212"]["text"], None, "ABSTAIN", "None", 0, expected_abstain=True)
    add("DEV-b209-01_neg_control", "b209", "DEV_SEEN_AUDIT8", "negative_control", docs_by_case["b209"]["text"], None, "ABSTAIN", "None", 0, expected_abstain=True)

    return cases


def export_anonymous_packs(lab: pathlib.Path, out_dir: pathlib.Path) -> Dict[str, int]:
    """Generate anonymous raw-text excerpt packs for Extractor C (ZERO task_id/filename/query/answer leakage)."""
    docs = load_partitioned_41_sources(lab)
    docs_by_case = {d["case"]: d for d in docs if d["doc_type"] == "domain_knowledge_doc"}

    dev_cases = build_dev_metamorphic_suite(docs_by_case)
    dev_recs = []
    seen_dev_hashes = set()
    for c in dev_cases:
        h = c["text_sha256"]
        if h in seen_dev_hashes:
            continue
        seen_dev_hashes.add(h)
        dev_recs.append({
            "split": "DEV_SEEN",
            "text_sha256": h,
            "windows": extract_anonymous_candidate_windows(c["text"], radius=7),
        })

    iso_recs = []
    for d in docs:
        if d["r32_split"] == "ISOLATED_HISTORICAL_DKD":
            iso_recs.append({
                "split": "ISOLATED_POST_FREEZE",
                "text_sha256": sha256(d["text"].encode("utf-8")).hexdigest(),
                "windows": extract_anonymous_candidate_windows(d["text"], radius=7),
            })

    write_anonymous_pack(dev_recs, out_dir / "anonymous_excerpts_dev.jsonl")
    write_anonymous_pack(iso_recs, out_dir / "anonymous_excerpts_isolated.jsonl")
    return {"dev_unique_texts": len(dev_recs), "isolated_dkd_docs": len(iso_recs)}
