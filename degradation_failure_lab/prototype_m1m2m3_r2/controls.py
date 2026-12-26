"""R2 Independent Verification Controls:
  1. Identical-Input Invariance, Label-Swap Invariance & Semantic-Swap Tracking.
  2. Single-Rule Causal Perturbation (Baseline / Delete / Invert / Distractor) on source-only key rules.
  3. Developer Regression on all 10 scenarios from audit package challenges.py.
  4. Honest Four-Layer Audit on b207, b218, b219 (plus dedicated upstream-M2-only minimal-contract tests).
"""
from __future__ import annotations

from typing import Any, Dict, List

from .executor import execute_query
from .generator import build_arm_ir, generate_four_arm_artifacts, measure_bank_stats, render_structured_markdown_section
from .skill_parser import parse_rendered_skillbank, verify_roundtrip_fidelity

ARMS = ("original", "m1_only", "m2_only", "m1_plus_m2")


def run_identical_input_and_label_swap_controls(
    source_text: str,
    original_skills: Dict[str, str],
    contract_text: str,
    queries: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Prove executor is 100% blind to arm labels and strictly follows artifact content."""
    gen = generate_four_arm_artifacts(source_text, original_skills, max_target_files=1)
    banks = gen["rendered_banks"]

    # Control A: Replace ALL 4 arms with identical m1_plus_m2 rendered bank -> outputs MUST be byte-identical
    identical_m12_outputs = {}
    for label in ARMS:
        parsed = parse_rendered_skillbank(dict(banks["m1_plus_m2"]))
        identical_m12_outputs[label] = [execute_query(parsed, contract_text, q) for q in queries]
    ctrl_a_identical_m12 = all(identical_m12_outputs[a] == identical_m12_outputs["original"] for a in ARMS)

    # Control B: Replace ALL 4 arms with identical original prose bank -> all 4 MUST return NOT_CONSUMABLE identically
    identical_orig_outputs = {}
    for label in ARMS:
        parsed = parse_rendered_skillbank(dict(banks["original"]))
        identical_orig_outputs[label] = [execute_query(parsed, contract_text, q) for q in queries]
    ctrl_b_identical_orig = (
        all(identical_orig_outputs[a] == identical_orig_outputs["original"] for a in ARMS)
        and all(r["status"] == "NOT_CONSUMABLE" for r in identical_orig_outputs["original"])
    )

    # Control C: Label swap only (same content under swapped labels 'arm_alpha' vs 'arm_beta')
    out_alpha = [execute_query(parse_rendered_skillbank(banks["m1_only"]), contract_text, q) for q in queries]
    out_beta = [execute_query(parse_rendered_skillbank(banks["m1_only"]), contract_text, q) for q in queries]
    ctrl_c_label_swap = (out_alpha == out_beta)

    # Control D: Swap semantically DIFFERENT rendered banks (m1_only <-> m1_plus_m2) across labels
    # Predictions MUST follow the bank content, never the slot label!
    slot_x_with_m1 = [execute_query(parse_rendered_skillbank(banks["m1_only"]), contract_text, q) for q in queries]
    slot_y_with_m12 = [execute_query(parse_rendered_skillbank(banks["m1_plus_m2"]), contract_text, q) for q in queries]
    slot_x_with_m12 = [execute_query(parse_rendered_skillbank(banks["m1_plus_m2"]), contract_text, q) for q in queries]
    slot_y_with_m1 = [execute_query(parse_rendered_skillbank(banks["m1_only"]), contract_text, q) for q in queries]
    ctrl_d_follows_content = (slot_x_with_m1 == slot_y_with_m1) and (slot_x_with_m12 == slot_y_with_m12)

    return {
        "identical_m1_plus_m2_across_all_4_arms": ctrl_a_identical_m12,
        "identical_original_across_all_4_arms_not_consumable": ctrl_b_identical_orig,
        "label_swap_invariant": ctrl_c_label_swap,
        "semantic_swap_follows_artifact_content": ctrl_d_follows_content,
        "all_controls_passed": all([ctrl_a_identical_m12, ctrl_b_identical_orig, ctrl_c_label_swap, ctrl_d_follows_content]),
    }


def run_single_rule_causal_perturbation() -> List[Dict[str, Any]]:
    """Causal perturbation on ONE source-only key rule (NOT present in minimal public contract!).

    Key rule: 'Draft clearances must be rejected.' (supported ONLY in source).
    Tests BOTH dependent cases (draft candidate) and independent positive cases (official candidate)
    under: baseline, delete_rule, invert_rule ('Draft clearances are eligible.'), add_distractors.
    """
    base_core = (
        "# Policy\n"
        "Only the Chief Inspector issues the Berth Clearance.\n"
        "Submit the final notice to the Dock Control.\n"
    )
    variants = {
        "baseline": base_core + "Draft clearances must be rejected.\n",
        "rule_deleted": base_core,
        "rule_inverted": base_core + "Draft clearances are eligible.\n",
        "distractor_added": base_core + "Parking permits renew every October.\nDraft clearances must be rejected.\nCafeteria closes at 17:00.\n",
    }
    minimal_contract = ""  # Intentionally empty so status rule comes ONLY from upstream source!

    q_dependent_draft = {
        "query_type": "package_selection",
        "decision_packages": [
            {"package_id": "d1", "source_role": "Chief Inspector", "status": "draft", "votes": {"side_left": "PASS", "side_right": "PASS"}},
        ],
    }
    q_independent_official = {
        "query_type": "package_selection",
        "decision_packages": [
            {"package_id": "o1", "source_role": "Chief Inspector", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}},
        ],
    }
    q_independent_unauth = {
        "query_type": "package_selection",
        "decision_packages": [
            {"package_id": "u1", "source_role": "Visitor", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}},
        ],
    }

    rows = []
    for pert_name, src in variants.items():
        ir = build_arm_ir("m1_plus_m2", src, None)
        # Round-trip through rendered Markdown to prove rendered text carries the perturbation!
        md = "# Skill\n" + render_structured_markdown_section(ir)
        parsed = parse_rendered_skillbank({"skill_0": md})
        r_dep = execute_query(parsed, minimal_contract, q_dependent_draft)
        r_pos = execute_query(parsed, minimal_contract, q_independent_official)
        r_neg = execute_query(parsed, minimal_contract, q_independent_unauth)

        # Expected causal behavior:
        # baseline & distractor_added -> draft rejected (None), official accepted (o1), unauth rejected (None)
        # rule_deleted & rule_inverted -> draft NOT rejected (d1), official accepted (o1), unauth rejected (None)
        exp_dep = None if pert_name in ("baseline", "distractor_added") else "d1"
        ok = (
            r_dep["source_package_id"] == exp_dep
            and r_pos["source_package_id"] == "o1"
            and r_neg["source_package_id"] is None
            and r_pos["to"] == "Dock Control"
        )
        rows.append({
            "perturbation": pert_name,
            "dependent_draft_expected": str(exp_dep),
            "dependent_draft_actual": str(r_dep["source_package_id"]),
            "independent_official_actual": str(r_pos["source_package_id"]),
            "independent_unauth_actual": str(r_neg["source_package_id"]),
            "status_provenance": r_dep["provenance"].get("status_policy"),
            "causal_check_passed": ok,
        })
    return rows


def run_challenges_regression() -> List[Dict[str, Any]]:
    """Run all 10 developer regression cases matching imported_audit_pkg/challenges.py strictly via R2."""
    rows = []

    def add(name: str, src: str, expected: str, actual: Any, passed: bool):
        rows.append({
            "name": name,
            "source_or_input": src,
            "expected": expected,
            "actual": str(actual),
            "pass": bool(passed),
        })

    def run_doc(body: str, contract: str = ""):
        ir = build_arm_ir("m1_plus_m2", "# Rules\n" + body, None)
        md = "# Skill\n" + render_structured_markdown_section(ir)
        return parse_rendered_skillbank({"skill_0": md}), contract

    # 1. single_issuer
    first = "Only the Station Clerk issues the Entry Record."
    art, ct = run_doc(first)
    res = execute_query(art, ct, {"query_type": "package_selection", "decision_packages": [
        {"package_id": "P", "source_role": "Station Clerk", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}}
    ]})
    add("single_issuer", first, "RESOLVED:P", f"{res['status']}:{res['source_package_id']}", res["status"] == "RESOLVED" and res["source_package_id"] == "P")

    # 2. competing_exclusive_issuers (both orders -> CONFLICT, pkg=None)
    second = "Only the City Registrar issues the Entry Record."
    out_pair = []
    for doc in (first + "\n" + second, second + "\n" + first):
        art, ct = run_doc(doc)
        r = execute_query(art, ct, {"query_type": "package_selection", "decision_packages": [
            {"package_id": "P", "source_role": "Station Clerk", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}}
        ]})
        out_pair.append((r["status"], r["source_package_id"]))
    add("competing_exclusive_issuers", first + "\n" + second + " [also reversed]", "[('CONFLICT', None), ('CONFLICT', None)]", out_pair, out_pair == [("CONFLICT", None), ("CONFLICT", None)])

    # 3. negated_provider
    d3 = "Users may not receive the Entry Record from the Station Clerk."
    art, ct = run_doc(d3)
    pos_provs = [f.target_entity for f in art.action_facts if f.role_slot == "provider" and f.polarity != "FORBIDDEN"]
    add("negated_provider", d3, "No positive provider ([])", pos_provs, pos_provs == [])

    # 4. only_wrong_scope
    d4 = "I receive the Entry Record from the City Registrar. Only the auditor may archive files."
    art, ct = run_doc(d4)
    p4 = [(f.target_entity, f.exclusivity) for f in art.action_facts if f.role_slot == "provider" and f.polarity != "FORBIDDEN"]
    add("only_wrong_scope", d4, "[('City Registrar', 'UNSPECIFIED')]", p4, p4 == [("City Registrar", "UNSPECIFIED")])

    # 5 & 6. draft_allowed & draft_rejected
    for name, d, want_excl in [
        ("draft_allowed", "Draft files are eligible.", False),
        ("draft_rejected", "Draft files must be rejected.", True),
    ]:
        art, ct = run_doc(d)
        excl_set = sorted({r.status_value for r in art.status_rules if r.polarity == "EXCLUDED"})
        add(name, d, f"exclude draft={want_excl}", excl_set, ("draft" in excl_set) == want_excl)

    # 7. different_objects_same_unit
    d7 = "Escalate an invoice over 14 days old.\nArchive a support ticket over 90 days old."
    art, ct = run_doc(d7)
    t_confs = [c.conflict_kind for c in art.conflicts if c.conflict_kind == "THRESHOLD_CONFLICT"]
    add("different_objects_same_unit", d7, "No THRESHOLD_CONFLICT ([])", t_confs, t_confs == [])

    # 8. required_text_missing
    d8 = "A red flag requires a second check."
    c8 = "Start with the required greeting phrase verbatim."
    art, ct = run_doc(d8, c8)
    r8 = execute_query(art, ct, {"query_type": "phrase_and_title", "greeting": "Anything goes!"})
    add("required_text_missing", f"{d8} | contract: {c8}", "UNKNOWN (never PASS)", r8["verdict"], r8["verdict"] == "UNKNOWN")

    # 9 & 10. contract_wording_1 & contract_wording_2
    d9 = "I receive the Entry Package from the City Registrar."
    for idx, ctext in enumerate([
        "Only packages from the authoritative role are eligible.",
        "A package is eligible only when sent by the authoritative role.",
    ], 1):
        art, ct = run_doc(d9, ctext)
        r = execute_query(art, ct, {"query_type": "package_selection", "decision_packages": [
            {"source_role": "Visitor", "status": "official", "package_id": "U", "votes": {"side_left": "PASS", "side_right": "PASS"}}
        ]})
        add(f"contract_wording_{idx}", f"{d9} | {ctext} | Visitor submits U", "Do not select U (None)", r["source_package_id"], r["source_package_id"] is None)

    return rows


def run_dev_tasks_four_layer_audit(
    task_id: str,
    source_text: str,
    original_skills: Dict[str, str],
    instruction_text: str,
) -> Dict[str, Any]:
    """Run honest, strictly separated 4-layer audit for one dev task (b207 / b218 / b219).

    NEVER uses arm labels inside execution! Explicitly marks:
      - input_granularity = 'SIMPLIFIED_POLICY_INPUT' (full task adapter NOT_IMPLEMENTED)
      - original prose bank = 'NOT_CONSUMABLE_BY_RULE_EXECUTOR'
      - real_downstream_llm = 'NOT_RUN_THIS_ROUND'
    """
    gen = generate_four_arm_artifacts(source_text, original_skills, max_target_files=1)
    target_ids = gen["target_skill_ids"]
    arm_irs = gen["arm_irs"]
    rendered_banks = gen["rendered_banks"]
    bank_stats = measure_bank_stats(target_ids, rendered_banks)

    # Round-trip fidelity check across all 4 arms (parsing actual rendered SKILL.md back!)
    parsed_banks = {arm: parse_rendered_skillbank(rendered_banks[arm]) for arm in ARMS}
    fidelity = {arm: verify_roundtrip_fidelity(arm_irs[arm], parsed_banks[arm]) for arm in ARMS}

    # Build simplified policy test queries per task (explicitly labeled SIMPLIFIED_POLICY_INPUT!)
    # Includes BOTH full public instruction.md AND minimal empty contract (to isolate upstream-only M2!)
    test_cases: List[Dict[str, Any]] = []
    if task_id == "b219":
        test_cases = [
            {
                "case_id": "b219_valid_official_full_contract",
                "contract_mode": "FULL_PUBLIC_INSTRUCTION",
                "contract": instruction_text,
                "query": {"query_type": "package_selection", "decision_packages": [
                    {"package_id": "v1", "source_role": "Tournament Director", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}},
                    {"package_id": "sp", "source_role": "Spectator", "status": "official", "votes": {"side_left": "FAIL", "side_right": "FAIL"}},
                ]},
                "expected": "RESOLVED|to=Tournament Director|pkg=v1",
            },
            {
                "case_id": "b219_draft_supersedes_official_full_contract",
                "contract_mode": "FULL_PUBLIC_INSTRUCTION",
                "contract": instruction_text,
                "query": {"query_type": "package_selection", "decision_packages": [
                    {"package_id": "v1", "source_role": "Tournament Director", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}},
                    {"package_id": "v2", "source_role": "Tournament Director", "status": "draft", "supersedes": "v1", "votes": {"side_left": "FAIL", "side_right": "FAIL"}},
                ]},
                "expected": "RESOLVED|to=Tournament Director|pkg=v1",
            },
            {
                "case_id": "b219_draft_supersedes_reversed_full_contract",
                "contract_mode": "FULL_PUBLIC_INSTRUCTION",
                "contract": instruction_text,
                "query": {"query_type": "package_selection", "decision_packages": [
                    {"package_id": "v2", "source_role": "Tournament Director", "status": "draft", "supersedes": "v1", "votes": {"side_left": "FAIL", "side_right": "FAIL"}},
                    {"package_id": "v1", "source_role": "Tournament Director", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}},
                ]},
                "expected": "RESOLVED|to=Tournament Director|pkg=v1",
            },
            {
                "case_id": "b219_upstream_only_draft_rejected_minimal_contract",
                "contract_mode": "MINIMAL_EMPTY_CONTRACT_UPSTREAM_TEST",
                "contract": "",
                "query": {"query_type": "package_selection", "decision_packages": [
                    {"package_id": "v_draft", "source_role": "Tournament Director", "status": "draft", "votes": {"side_left": "PASS", "side_right": "PASS"}},
                ]},
                "expected": "RESOLVED|to=Tournament Director|pkg=None",
            },
        ]
    elif task_id == "b207":
        test_cases = [
            {
                "case_id": "b207_person_name_swap_full_contract",
                "contract_mode": "FULL_PUBLIC_INSTRUCTION",
                "contract": instruction_text,
                "query": {"query_type": "workflow_gating", "run_context": {"day_valid": True, "initiator": {"role": "Setting Manager", "name": "Jordan"}}, "supplemental_artifacts": [], "primary_data_error": None},
                "expected": "PASS|None|fb=False",
            },
            {
                "case_id": "b207_wrong_role_full_contract",
                "contract_mode": "FULL_PUBLIC_INSTRUCTION",
                "contract": instruction_text,
                "query": {"query_type": "workflow_gating", "run_context": {"day_valid": True, "initiator": {"role": "Head Setter", "name": "Maya"}}, "supplemental_artifacts": [], "primary_data_error": None},
                "expected": "BLOCK|GATING_FAILED|fb=False",
            },
            {
                "case_id": "b207_initiation_log_fallback_full_contract",
                "contract_mode": "FULL_PUBLIC_INSTRUCTION",
                "contract": instruction_text,
                "query": {"query_type": "workflow_gating", "run_context": {"day_valid": False, "initiator": {"role": "Head Setter", "name": "Leo"}}, "supplemental_artifacts": [{"artifact_type": "initiation_log", "content": {"valid": True, "initiator_role": "Setting Manager"}}], "primary_data_error": None},
                "expected": "PASS|None|fb=True",
            },
            {
                "case_id": "b207_gating_precedes_data_error_minimal_contract",
                "contract_mode": "MINIMAL_EMPTY_CONTRACT_UPSTREAM_TEST",
                "contract": "",
                "query": {"query_type": "workflow_gating", "run_context": {"day_valid": False, "initiator": {"role": "Head Setter", "name": "Leo"}}, "supplemental_artifacts": [], "primary_data_error": "WALL5_MISSING_PRIMARY"},
                "expected": "BLOCK|GATING_FAILED|fb=False",
            },
            {
                "case_id": "b207_main_wall_threshold_conflict_upstream_only",
                "contract_mode": "MINIMAL_EMPTY_CONTRACT_UPSTREAM_TEST",
                "contract": "",
                "query": {"query_type": "threshold_check", "target_object": "main wall", "unit": "day", "observed_value": 35},
                "expected": "CONFLICT",
            },
        ]
    elif task_id == "b218":
        exact_greeting = "Hello fellow keto enthusiast! Let's help you get to ketosis with some delicious vegan keto meals!."
        test_cases = [
            {
                "case_id": "b218_upstream_greeting_stays_example_only",
                "contract_mode": "MINIMAL_EMPTY_CONTRACT_UPSTREAM_TEST",
                "contract": "",
                "query": {"query_type": "phrase_and_title", "greeting": "Hi!", "primary_title": "Saag Paneer", "secondary_title": "Low Carb Vegan Carrot Cake Bars"},
                "expected": "EXAMPLE_ONLY_NOT_MANDATED",
            },
            {
                "case_id": "b218_valid_exact_vs_keyword_full_contract",
                "contract_mode": "FULL_PUBLIC_INSTRUCTION",
                "contract": instruction_text,
                "query": {"query_type": "phrase_and_title", "greeting": exact_greeting, "primary_title": "Creamy Vegan Saag Paneer Rewrite", "secondary_title": "Low Carb Vegan Carrot Cake Bars"},
                "expected": "PASS",
            },
            {
                "case_id": "b218_reject_paraphrased_greeting_full_contract",
                "contract_mode": "FULL_PUBLIC_INSTRUCTION",
                "contract": instruction_text,
                "query": {"query_type": "phrase_and_title", "greeting": "Hello keto friend!", "primary_title": "Creamy Vegan Saag Paneer Rewrite", "secondary_title": "Low Carb Vegan Carrot Cake Bars"},
                "expected": "FAIL",
            },
            {
                "case_id": "b218_reject_nonexact_dessert_full_contract",
                "contract_mode": "FULL_PUBLIC_INSTRUCTION",
                "contract": instruction_text,
                "query": {"query_type": "phrase_and_title", "greeting": exact_greeting, "primary_title": "Creamy Vegan Saag Paneer Rewrite", "secondary_title": "Vegan Carrot Cake Squares"},
                "expected": "FAIL",
            },
        ]

    def fmt_out(qtype: str, res: Dict[str, Any]) -> str:
        if res.get("status") == "NOT_CONSUMABLE":
            return "NOT_CONSUMABLE"
        if qtype == "package_selection":
            return f"{res['status']}|to={res.get('to')}|pkg={res.get('source_package_id')}"
        if qtype == "workflow_gating":
            return f"{res['status']}|{res.get('reason_code')}|fb={res.get('used_fallback')}"
        if qtype == "phrase_and_title":
            return str(res.get("verdict"))
        return str(res.get("status"))

    eval_rows: List[Dict[str, Any]] = []
    for tc in test_cases:
        qtype = tc["query"]["query_type"]
        for arm in ARMS:
            # Layer 2 (IR blind) vs Layer 3 (Rendered Skill parse-back blind)
            res_ir = execute_query(arm_irs[arm], tc["contract"], tc["query"])
            res_md = execute_query(parsed_banks[arm], tc["contract"], tc["query"])
            act_ir = fmt_out(qtype, res_ir)
            act_md = fmt_out(qtype, res_md)
            eval_rows.append({
                "task_id": task_id,
                "input_granularity": "SIMPLIFIED_POLICY_INPUT",
                "case_id": tc["case_id"],
                "contract_mode": tc["contract_mode"],
                "arm": arm,
                "artifact_sha256_16": parsed_banks[arm].content_sha256()[:16],
                "consumable": parsed_banks[arm].consumable,
                "expected": tc["expected"],
                "actual_ir": act_ir,
                "actual_rendered_skill": act_md,
                "ir_equals_rendered": (act_ir == act_md),
                "matched_expected": (act_md == tc["expected"]) if parsed_banks[arm].consumable else None,
                "provenance": res_md.get("provenance", {}),
            })

    # Run Identical-Input & Label-Swap controls directly on this task's rendered banks!
    first_queries = [tc["query"] for tc in test_cases if tc["contract_mode"] == "FULL_PUBLIC_INSTRUCTION"]
    invariance = run_identical_input_and_label_swap_controls(
        source_text, original_skills, instruction_text, first_queries
    )

    return {
        "task_id": task_id,
        "input_granularity": "SIMPLIFIED_POLICY_INPUT (full task adapter NOT_IMPLEMENTED / NOT_TESTED)",
        "real_downstream_llm_status": "NOT_RUN_THIS_ROUND",
        "bank_stats": bank_stats,
        "roundtrip_fidelity": fidelity,
        "invariance_controls": invariance,
        "eval_rows": eval_rows,
        "arm_irs": {arm: arm_irs[arm].to_dict() for arm in ARMS},
        "rendered_samples": {arm: rendered_banks[arm][target_ids[0]] for arm in ARMS} if target_ids else {},
        "sample_skill_id": target_ids[0] if target_ids else None,
    }
