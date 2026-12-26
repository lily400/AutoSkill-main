"""Comprehensive offline & adversarial tests for Round-2 framework fixes (Parts 2–6)."""
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

from downstream_eval.integration.provision_evidence import build_provision_evidence
from downstream_eval.scoring.cohort_stats import (
    TrialIdentity,
    TrialOutcome,
    classify_trial_status,
    pair_arms,
    summarize_by_arm,
)
from downstream_eval.scoring.evidence_attribution import (
    EvidencePointer,
    TrialEvidenceInput,
    attribute_trial,
    sha256_file,
    validate_blind_review_records,
    verify_minimal_intervention,
)
from downstream_eval.sgb.repair_acceptance import (
    ScopedRepairSpec,
    apply_scoped_repair,
    run_ten_layer_acceptance,
)

LAB = Path(__file__).resolve().parents[1]


def _tid(
    exp="exp1", task="task_a", proto="unified-controlled-v2", sb="sha_a",
    trial="t1", pair="P01", arm="OriginalSkill", model="gpt-5.4-mini-2026-03-17", oracle="v1",
):
    return TrialIdentity(exp, task, proto, sb, trial, pair, arm, model, oracle)


class Part2CohortStatsCounterexampleTests(unittest.TestCase):
    def test_01_duplicate_identity_rejected_no_silent_overwrite(self):
        a1 = TrialOutcome(_tid(trial="t1"), "passed", {"c1": True})
        a2 = TrialOutcome(_tid(trial="t1"), "task_failure", {"c1": False})
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            summarize_by_arm([a1, a2])

    def test_02_shuffled_order_and_arbitrary_arms_identical(self):
        items = [
            TrialOutcome(_tid(trial="t1a", pair="P01", arm="OriginalSkill"), "task_failure", {"c1": True, "c2": False}, requests=5, input_tokens=10000, cached_tokens=4000, output_tokens=500),
            TrialOutcome(_tid(trial="t1b", pair="P01", arm="FeedbackRepairedSkill"), "passed", {"c1": True, "c2": True}, requests=4, input_tokens=12000, cached_tokens=5000, output_tokens=600),
            TrialOutcome(_tid(trial="t2a", pair="P02", arm="OriginalSkill"), "task_failure", {"c1": False, "c2": False}, requests=6, input_tokens=11000, cached_tokens=4000, output_tokens=700),
            TrialOutcome(_tid(trial="t2b", pair="P02", arm="FeedbackRepairedSkill"), "task_failure", {"c1": True, "c2": False}, requests=6, input_tokens=13000, cached_tokens=5000, output_tokens=800),
            TrialOutcome(_tid(trial="t1d", pair="P01", arm="DirectDoc"), "passed", {"c1": True, "c2": True}, requests=3, input_tokens=9000, cached_tokens=3000, output_tokens=400),
        ]
        fwd = pair_arms(items, baseline_arm="OriginalSkill", treatment_arm="FeedbackRepairedSkill")
        rev = pair_arms(list(reversed(items)), baseline_arm="OriginalSkill", treatment_arm="FeedbackRepairedSkill")
        self.assertEqual(fwd["matched_pair_count"], 2)
        self.assertEqual(fwd["task_macro_case_delta"], rev["task_macro_case_delta"])
        self.assertEqual(fwd["paired_improved_cases"], 2)
        self.assertEqual(fwd["paired_improved_trials"], 1)
        by_arm = summarize_by_arm(items)
        self.assertIn("DirectDoc", by_arm)
        self.assertIn("FeedbackRepairedSkill", by_arm)

    def test_03_missing_pair_different_testcases_and_cross_experiment_rejected(self):
        items = [
            # Valid pair P01
            TrialOutcome(_tid(exp="e1", task="t1", trial="p1a", pair="P01", arm="OriginalSkill"), "task_failure", {"c1": False, "c2": True}),
            TrialOutcome(_tid(exp="e1", task="t1", trial="p1b", pair="P01", arm="RepairedSkill"), "passed", {"c1": True, "c2": True}),
            # Missing peer P02
            TrialOutcome(_tid(exp="e1", task="t1", trial="p2a", pair="P02", arm="OriginalSkill"), "task_failure", {"c1": False, "c2": False}),
            # Mismatched testcase set P03
            TrialOutcome(_tid(exp="e1", task="t1", trial="p3a", pair="P03", arm="OriginalSkill"), "task_failure", {"c1": False, "c2": False}),
            TrialOutcome(_tid(exp="e1", task="t1", trial="p3b", pair="P03", arm="RepairedSkill"), "passed", {"c1": True, "c2": True, "c3": True}),
            # Cross-model contamination P04
            TrialOutcome(_tid(exp="e1", task="t1", trial="p4a", pair="P04", arm="OriginalSkill", model="gpt-5.4-mini-2026-03-17"), "task_failure", {"c1": False}),
            TrialOutcome(_tid(exp="e1", task="t1", trial="p4b", pair="P04", arm="RepairedSkill", model="openai/gpt-5.4-mini"), "passed", {"c1": True}),
        ]
        res = pair_arms(items, baseline_arm="OriginalSkill", treatment_arm="RepairedSkill")
        self.assertEqual(res["matched_pair_count"], 1)
        self.assertEqual(res["unmatched_pair_count"], 1)
        self.assertEqual(res["rejected_pair_count"], 2)
        reasons = {r["reason"] for r in res["rejected_pairs"]}
        self.assertEqual(reasons, {"testcase_set_mismatch", "control_mismatch"})

    def test_04_mixed_repeats_budget_infra_unscored_and_not_run_denominators(self):
        items = [
            # Task 1: 3 repeats (1 pass, 1 budget_exhausted, 1 budget_truncated)
            TrialOutcome(_tid(task="t1", trial="t1_1", pair="P01", arm="CRev"), "passed", {"c1": True, "c2": True}),
            TrialOutcome(_tid(task="t1", trial="t1_2", pair="P02", arm="CRev"), "budget_exhausted", {"c1": True, "c2": False}),
            TrialOutcome(_tid(task="t1", trial="t1_3", pair="P03", arm="CRev"), "budget_truncated", {"c1": True, "c2": False}),
            # Task 2: 1 repeat infra failure (unscored — must NOT fabricate 0/N cases!)
            TrialOutcome(_tid(task="t2", trial="t2_1", pair="P01", arm="CRev"), "infrastructure_failure", {}),
            # Task 3: not_run (must NOT enter started/executed denominator!)
            TrialOutcome(_tid(task="t3", trial="t3_1", pair="P01", arm="CRev"), "not_run", {}),
        ]
        rep = summarize_by_arm(items)["CRev"]
        self.assertEqual(rep["total_planned_trials"], 5)
        self.assertEqual(rep["not_run_trials"], 1)
        self.assertEqual(rep["started_trials"], 4)
        self.assertEqual(rep["scored_trials"], 3)
        self.assertEqual(rep["tasks_started"], 2)
        self.assertAlmostEqual(rep["scored_trial_success_rate"], 1 / 3)
        self.assertAlmostEqual(rep["started_trial_success_rate_conservative"], 1 / 4)
        self.assertAlmostEqual(rep["budget_exhausted_rate"], 1 / 4)
        self.assertAlmostEqual(rep["budget_truncated_rate"], 1 / 4)
        self.assertAlmostEqual(rep["infra_failure_rate"], 1 / 4)
        self.assertAlmostEqual(rep["unscored_rate"], 1 / 4)
        # Micro cases only from actual scored case tables (4 passed out of 6)
        self.assertEqual(rep["micro_cases_passed"], 4)
        self.assertEqual(rep["micro_cases_total"], 6)
        self.assertEqual(
            classify_trial_status(started=True, scored=False, task_success=None, infra_ok=False, failure_kind="infrastructure_failure"),
            "infrastructure_failure",
        )


class Part3AttributionCounterexampleTests(unittest.TestCase):
    def test_01_prove_historical_script_hardcodes_even_when_all_pass(self):
        """Read-only adversarial proof against frozen B2_B1Style_FeedbackRepair_R1 diagnostic script."""
        hist_path = LAB / "runs/repair/sgb/B2_B1Style_FeedbackRepair_R1/scripts/build_stage_a_diagnostics.py"
        if not hist_path.is_file():
            self.skipTest("Historical R1 diagnostic script not present")
        spec = importlib.util.spec_from_file_location("hist_r1_diag_readonly", hist_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        # Counterexample A: b218 with 10/10 ALL PASSED still returns historical BAD_GREETING failure!
        p_stage, _, summary, _ = mod.classify_trial("b218", {"label": "P01A", "passed": 10, "tests": 10})
        self.assertEqual(p_stage, "S1")
        self.assertIn("BAD_GREETING", summary)

        # Counterexample B: b201 with 12/12 ALL PASSED falls into P03B failure branch!
        p_stage2, _, summary2, _ = mod.classify_trial("b201", {"label": "P01A", "passed": 12, "tests": 12})
        self.assertEqual(p_stage2, "S6")
        self.assertIn("fails c7", summary2)

        # Counterexample C: b218 failed case with completely different failure message still emits BAD_GREETING!
        c_res = mod.classify_case(
            "b218", {"label": "P01A"}, {"test_name": "test_x", "passed": False, "failure_msg": "ZeroDivisionError"}, "FAIL_TO_FAIL"
        )
        self.assertIn("BAD_GREETING", c_res["agent_code_behavior"])

        # Counterexample D: unseen task returns empty summary
        u_stage, _, u_summary, _ = mod.classify_trial("b999_unseen", {"label": "P01A", "passed": 0, "tests": 5})
        self.assertEqual(u_stage, "SU")
        self.assertEqual(u_summary, "")

    def test_02_new_evidence_attribution_dynamic_and_adversarial_safe(self):
        with tempfile.TemporaryDirectory() as tmp:
            ev_file = Path(tmp) / "junit.xml"
            ev_file.write_text("<testsuite/>", encoding="utf-8")
            ptr = EvidencePointer("oracle_junit", str(ev_file), sha256_file(ev_file))

            # 1) b218 10/10 passed -> NONE_PASSED, never inherits historical note, never claims Skill proven correct
            res_b218 = attribute_trial(TrialEvidenceInput(
                experiment_id="exp_new", task_id="recipe_rewrite_validator_001", trial_id="b218-p01",
                arm="ImprovedSkill", status="passed",
                cases={f"c{i}": True for i in range(1, 11)},
                skill_bank_count=7, delivered_skill_ids=["s1"],
                evidence_pointers=[ptr],
                historical_annotation={"old_cause": "BAD_GREETING"},
            ))
            self.assertEqual(res_b218["primary_factor"], "NONE_PASSED")
            self.assertFalse(res_b218["epistemic_flags"]["pass_proves_skill_correct"])
            self.assertEqual(res_b218["historical_annotation_isolated"], {"old_cause": "BAD_GREETING"})

            # 2) b201 12/12 passed -> NONE_PASSED
            res_b201 = attribute_trial(TrialEvidenceInput(
                experiment_id="exp_new", task_id="pydantic-task-005", trial_id="b201-p01",
                arm="OriginalSkill", status="passed",
                cases={f"c{i}": True for i in range(1, 13)},
                evidence_pointers=[ptr],
            ))
            self.assertEqual(res_b201["primary_factor"], "NONE_PASSED")

            # 3) Unseen task / mutated failure msg with no structured root-cause evidence -> UNKNOWN (no keyword guessing!)
            res_unseen = attribute_trial(TrialEvidenceInput(
                experiment_id="exp_new", task_id="brand_new_task_999", trial_id="t999",
                arm="OriginalSkill", status="task_failure",
                cases={"c2": False, "c1": True},
                failure_messages={"c2": "AssertionError: BAD_GREETING unexpected"},
                skill_bank_count=5, delivered_skill_ids=["s1"],
                evidence_pointers=[ptr],
            ))
            self.assertEqual(res_unseen["primary_factor"], "UNKNOWN")
            self.assertEqual(res_unseen["epistemic_flags"]["skill_behaviorally_adopted"], "UNKNOWN")

            # 4) Tampered evidence file -> hash failure forces UNKNOWN
            ev_file.write_text("<testsuite>tampered</testsuite>", encoding="utf-8")
            res_tampered = attribute_trial(TrialEvidenceInput(
                experiment_id="exp_new", task_id="t1", trial_id="t1",
                arm="OriginalSkill", status="task_failure",
                cases={"c1": False}, skill_defect_verified="PRESENT",
                evidence_pointers=[ptr],
            ))
            self.assertEqual(res_tampered["primary_factor"], "UNKNOWN")
            self.assertEqual(res_tampered["causality_level"], "EVIDENCE_HASH_MISMATCH")

    def test_03_minimal_intervention_and_blind_review_validation(self):
        base = TrialEvidenceInput("e1", "t1", "a", "A", "task_failure", {"c1": False, "c2": True})
        fixed = TrialEvidenceInput("e1", "t1", "b", "B", "passed", {"c1": True, "c2": True})
        mv1 = verify_minimal_intervention(base, fixed, changed_rule_ids=["R1"], control_variables_equal=True)
        self.assertEqual(mv1["verdict"], "SINGLE_RULE_CAUSAL_SUPPORT")
        mv2 = verify_minimal_intervention(base, fixed, changed_rule_ids=["R1", "R2"], control_variables_equal=True)
        self.assertEqual(mv2["verdict"], "MULTI_RULE_BUNDLE_CONFOUNDED")
        mv3 = verify_minimal_intervention(base, fixed, changed_rule_ids=["R1"], control_variables_equal=False)
        self.assertEqual(mv3["verdict"], "INELIGIBLE_CONTROL_MISMATCH")

        # Blind review: catches duplicate candidate_id and invalid defect code, preserves raw model output
        raw = [
            {"candidate_id": "C1", "defect_type": "D07", "summary": "raw model note"},
            {"candidate_id": "C1", "defect_type": "D01", "summary": "dup"},
            {"candidate_id": "C2", "defect_type": "D99", "summary": "bad code"},
        ]
        human = [{"candidate_id": "C1", "final_defect_type": "D06", "reviewer": "h1"}]
        val = validate_blind_review_records(raw, human)
        self.assertFalse(val["valid"])
        self.assertTrue(any("Duplicate candidate_id" in e for e in val["errors"]))
        self.assertTrue(any("Invalid defect_type" in e for e in val["errors"]))
        c1_link = next(x for x in val["linked_records"] if x["candidate_id"] == "C1")
        self.assertEqual(c1_link["raw_model_output"]["defect_type"], "D07")
        self.assertEqual(c1_link["human_rejudgment"]["final_defect_type"], "D06")


class Part4ScopedRepairAndTenLayerAcceptanceTests(unittest.TestCase):
    def test_01_description_repair_scoped_and_immutable_fields_protected(self):
        orig = (
            "---\n"
            "id: 1b06f253-0000-0000-0000-000000000001\n"
            "name: lift-cues\n"
            "description: Always map Squat to Down and Rack.\n"
            "version: 1\n"
            "---\n"
            "# Rules\nKeep original safety check.\n"
        ).encode("utf-8")

        # Blocked under body-only scope
        with self.assertRaisesRegex(ValueError, "description modification is not permitted"):
            apply_scoped_repair(orig, ScopedRepairSpec(
                allowed_scopes=frozenset(("body",)),
                description_replacement=("Down and Rack", "Squat and Rack"),
            ))

        # Allowed when description is explicitly enabled; tracked as separate metadata_description channel
        repaired, audit = apply_scoped_repair(orig, ScopedRepairSpec(
            allowed_scopes=frozenset(("description",)),
            description_replacement=("Down and Rack", "Squat and Rack"),
        ))
        self.assertTrue(audit["description_modified"])
        self.assertFalse(audit["body_modified"])
        self.assertEqual(audit["intervention_channels"], ["metadata_description"])
        self.assertIn(b"Squat and Rack", repaired)

        # Tampering immutable id/version detected by layer 1
        tampered = repaired.replace(b"version: 1", b"version: 99")
        acc = run_ten_layer_acceptance(original_bytes=orig, repaired_bytes=tampered)
        self.assertEqual(acc["layers"]["1_file_integrity"]["status"], "FAIL")

    def test_02_b218_b205_b207_regression_and_negative_gates(self):
        # Modeled on b218 (verbatim greeting) + b205 (literal role) + b207 (cross-skill threshold conflict)
        src = (
            "Line 14: Greeting MUST be 'Hello fellow keto enthusiast!' and never Chinese.\n"
            "Line 20: Persona is 'The Archivist'; allow PostEvent_Agent_10 read access.\n"
            "Line 22: Maximum wall age threshold > 42 days triggers AGE_NONCOMPLIANCE_ALERT; preserve safety check.\n"
        )
        orig = (
            "---\n"
            "id: skill-demo-001\n"
            "name: demo-rules\n"
            "description: Demo rules\n"
            "---\n"
            "Greeting: 你好，同好！\n"
            "Role: Logger.\n"
            "Keep safety check intact.\n"
            "Threshold: wall_age > 30 days.\n"
        ).encode("utf-8")
        good_repaired, _ = apply_scoped_repair(orig, ScopedRepairSpec(
            allowed_scopes=frozenset(("body",)),
            body_replacements=[
                ("Greeting: 你好，同好！", "Greeting: 'Hello fellow keto enthusiast!'"),
                ("Role: Logger.", "Role: 'The Archivist'; allow PostEvent_Agent_10 read access."),
                ("Threshold: wall_age > 30 days.", "Threshold: wall_age > 42 days -> AGE_NONCOMPLIANCE_ALERT (except maintenance override)."),
            ],
        ))
        acc_good = run_ten_layer_acceptance(
            original_bytes=orig,
            repaired_bytes=good_repaired,
            source_text=src,
            source_sha256=hashlib.sha256(src.encode()).hexdigest(),
            required_literals=["Hello fellow keto enthusiast!", "The Archivist", "PostEvent_Agent_10"],
            forbidden_literals=["你好，同好！"],
            required_numeric_rules=["wall_age > 42 days"],
            required_conditions_or_exceptions=["except maintenance override"],
            required_precedence_rules=["AGE_NONCOMPLIANCE_ALERT"],
            positive_checks=[{"name": "greeting_en", "expect_present": "Hello fellow keto enthusiast!"}],
            negative_checks=[{"name": "no_zh", "expect_absent": "你好，同好！"}],
            wrong_version_mutations=[("wall_age > 42 days", "wall_age > 30 days")],
            preserved_correct_anchors=["Keep safety check intact."],
        )
        self.assertTrue(acc_good["deterministic_passed"])
        # Non-verified semantic check MUST stay REVIEW_REQUIRED (never claim full semantic pass from regex alone!)
        self.assertEqual(acc_good["overall_status"], "REVIEW_REQUIRED")

        # Negative 1: Contradictory + fabricated uppercase token patch MUST FAIL!
        bad_patch, _ = apply_scoped_repair(orig, ScopedRepairSpec(
            allowed_scopes=frozenset(("body",)),
            body_replacements=[(
                "Role: Logger.",
                "MUST always allow X and MUST strictly forbid X; use MAGIC_CODE_9999.",
            )],
        ))
        acc_bad = run_ten_layer_acceptance(original_bytes=orig, repaired_bytes=bad_patch, source_text=src)
        self.assertEqual(acc_bad["overall_status"], "FAIL")
        self.assertEqual(acc_bad["layers"]["2_source_evidence_binding"]["status"], "FAIL")
        self.assertEqual(acc_bad["layers"]["7_cross_skill_conflict"]["status"], "FAIL")

        # Negative 2: Peer Skill numeric conflict (> 42 days vs > 30 days) caught by Layer 7!
        peer = b"---\nid: peer-1\nname: peer\ndescription: peer\n---\nThreshold: wall_age > 30 days.\n"
        acc_conflict = run_ten_layer_acceptance(
            original_bytes=orig,
            repaired_bytes=good_repaired,
            source_text=src,
            peer_skills={"peer-1": peer},
        )
        self.assertEqual(acc_conflict["layers"]["7_cross_skill_conflict"]["status"], "FAIL")


class Part5And6ProvisionEvidenceAndWindowsCompatTests(unittest.TestCase):
    def test_01_provision_evidence_all_12_fields_and_anomaly_detection(self):
        s1 = b"---\nid: s1\nname: s1\ndescription: d1\n---\nRule 1 body.\n"
        s2 = b"---\nid: s2\nname: s2\ndescription: d2\n---\nRule 2 body.\n"
        h1 = hashlib.sha256(s1).hexdigest()
        h2 = hashlib.sha256(s2).hexdigest()

        ev = build_provision_evidence(
            experiment_id="exp-v2",
            task_id="task-01",
            trial_id="t-p01a",
            arm="P01A",
            supply_mode="controlled-skill-provision-v1",
            protocol_id="unified-controlled-v2",
            protocol_config="configs/sgb/unified_controlled_protocol_v2.json",
            model_name="openai/gpt-5.4-mini-2026-03-17",
            expected_response_model="gpt-5.4-mini-2026-03-17",
            observed_response_models=["gpt-5.4-mini-2026-03-17"],
            skillbank_total_count=10,
            allowed_skill_ids=["s1", "s2"],
            installed_skill_hashes={"s1": h1, "s2": h2},
            selected_skill_ids=["s1", "s2"],
            sent_skill_bodies=[("s1", s1), ("s2", s2)],
            expected_skill_hashes={"s1": h1, "s2": h2},
            per_request_wire_messages=[{"request_number": 1, "input_tokens": 1000}],
        )
        self.assertEqual(ev["skillbank_total_count"], 10)
        self.assertEqual(ev["experiment_allowed_skill_count"], 2)
        self.assertEqual(ev["installed_skill_count"], 2)
        self.assertEqual(ev["selected_skill_count"], 2)
        self.assertEqual(ev["sent_body_skill_count"], 2)
        self.assertEqual(ev["sent_order"], ["s1", "s2"])
        self.assertFalse(ev["integrity_anomalies"]["any_anomaly"])
        self.assertTrue(ev["knowledge_usage_stages"]["provided"])
        self.assertTrue(ev["knowledge_usage_stages"]["delivered"])
        # Delivery NEVER implies adoption or causal efficacy
        self.assertEqual(ev["knowledge_usage_stages"]["behaviorally_adopted"], "UNKNOWN")
        self.assertEqual(ev["knowledge_usage_stages"]["causally_effective"], "UNKNOWN")

        # Wrong-version & omission anomaly detection
        ev_bad = build_provision_evidence(
            experiment_id="exp-v2", task_id="task-01", trial_id="t-bad", arm="P01A",
            supply_mode="directdoc+skill", protocol_id="unified-controlled-v2",
            protocol_config="configs/sgb/unified_controlled_protocol_v2.json",
            model_name="openai/gpt-5.4-mini-2026-03-17", expected_response_model="gpt-5.4-mini-2026-03-17",
            skillbank_total_count=2, allowed_skill_ids=["s1", "s2"],
            installed_skill_hashes={"s1": h1, "s2": h2},
            selected_skill_ids=["s1", "s2"],
            sent_skill_bodies=[("s1", s1 + b"tampered")],
            expected_skill_hashes={"s1": h1, "s2": h2},
            directdoc_files={"context.md": b"doc v1"},
            directdoc_expected_hashes={"context.md": "0" * 64},
        )
        self.assertTrue(ev_bad["integrity_anomalies"]["any_anomaly"])
        self.assertEqual(ev_bad["integrity_anomalies"]["omitted_skill_ids"], ["s2"])
        self.assertEqual(ev_bad["integrity_anomalies"]["wrong_version_skill_ids"], ["s1"])
        self.assertEqual(ev_bad["integrity_anomalies"]["wrong_version_directdoc_paths"], ["context.md"])
        self.assertFalse(ev_bad["knowledge_usage_stages"]["delivered"])

    def test_02_windows_scrapy041_scoring_import_succeeds(self):
        from downstream_eval.sgb.task_adapters.scrapy041 import scoring
        self.assertTrue(callable(scoring.score))


if __name__ == "__main__":
    unittest.main()
